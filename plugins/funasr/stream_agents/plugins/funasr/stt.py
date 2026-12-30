import asyncio
import re
import threading
import time
from pathlib import Path
from typing import Literal, Protocol

import numpy as np
import pooch
from getstream.video.rtc.track_util import AudioFormat, PcmData
from numpy.typing import NDArray
from stream_agents.core import stt
from stream_agents.core.edge.types import Participant
from stream_agents.core.warmup import Warmable, WarmupCache

from ._sensevoice import SenseVoice

_RATE = 16_000
_Language = Literal["auto", "zh", "yue", "en", "ja", "ko"]
_TAG = re.compile(r"<\|([^|]+)\|>")
_MODEL = "https://modelscope.cn/models/iic/SenseVoiceSmall-onnx/resolve/v2.0.5"
_VOCAB = "https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master"
# The ONNX release uses the tokenizer from the original checkpoint.
_FILES = {
    "model_quant.onnx": (
        _MODEL,
        "21dc965f689a78d1604717bf561e40d5a236087c85a95584567835750549e822",
    ),
    "am.mvn": (
        _MODEL,
        "29b3c740a2c0cfc6b308126d31d7f265fa2be74f3bb095cd2f143ea970896ae5",
    ),
    "chn_jpn_yue_eng_ko_spectok.bpe.model": (
        _VOCAB,
        "aa87f86064c3730d799ddf7af3c04659151102cba548bce325cf06ba4da4e6a8",
    ),
}


class _Client(Protocol):
    def __call__(
        self, samples: NDArray[np.float32], /, *, language: str, use_itn: bool
    ) -> list[str]: ...


class _Recognizer:
    def __init__(self, client: _Client):
        self.client = client
        self._lock = threading.Lock()

    def transcribe(self, samples: NDArray[np.float32], language: str) -> str:
        # WarmupCache can share the same feature extractor between concurrent calls.
        with self._lock:
            results = self.client(samples, language=language, use_itn=True)
            return results[0] if results else ""


def _load_model(directory: Path | None) -> _Recognizer:
    if directory is None:
        directory = pooch.os_cache("stream-agents") / "sensevoice-small-v2.0.5"
        for name, (base, digest) in _FILES.items():
            pooch.retrieve(
                f"{base}/{name}",
                known_hash=f"sha256:{digest}",
                path=directory,
                fname=name,
            )
    for name in _FILES:
        if not (directory / name).is_file():
            raise FileNotFoundError(f"Missing SenseVoice file: {directory / name}")
    return _Recognizer(SenseVoice(directory))


class STT(stt.STT, Warmable[_Recognizer | None]):
    """Transcribe short audio segments locally with SenseVoice Small on CPU.

    The first warmup downloads the quantized model. Supply a prepared model
    directory or a client to use an existing offline installation.
    """

    model = "SenseVoiceSmall"

    def __init__(
        self,
        *,
        language: _Language = "auto",
        model_dir: str | Path | None = None,
        client: _Client | None = None,
    ):
        if language not in ("auto", "zh", "yue", "en", "ja", "ko"):
            raise ValueError("language must be auto, zh, yue, en, ja or ko")
        if model_dir is not None and client is not None:
            raise ValueError("Provide either model_dir or client")
        super().__init__(provider_name="funasr")
        self._language = language
        self._directory = Path(model_dir) if model_dir is not None else None
        self._recognizer = _Recognizer(client) if client is not None else None
        self._participant: Participant | None = None
        self._audio = PcmData(sample_rate=_RATE, channels=1, format=AudioFormat.F32)
        self._lock = asyncio.Lock()

    async def warmup(self, cache: WarmupCache | None = None) -> None:
        # The SDK caches by provider class. Only the default weights are interchangeable.
        if self._recognizer is None:
            await super().warmup(cache if self._directory is None else None)

    async def on_warmup(self) -> _Recognizer | None:
        if self._recognizer is not None:
            return None
        return await asyncio.to_thread(_load_model, self._directory)

    def on_warmed_up(self, resource: _Recognizer | None) -> None:
        if self._recognizer is None:
            self._recognizer = resource

    async def process_audio(self, pcm_data: PcmData, participant: Participant) -> None:
        """Emit a final transcript per segment and keep different speakers separate."""
        async with self._lock:
            if self.closed or pcm_data.empty:
                return
            if self._recognizer is None:
                raise RuntimeError("Call warmup() before sending audio to SenseVoice")
            if self._participant is not None and self._participant.id != participant.id:
                await self._flush()
            pcm = pcm_data.resample(_RATE, target_channels=1).to_float32()
            for part in pcm.chunks(8 * _RATE):
                self._participant = participant
                self._audio.append(part)
                if self._audio.duration_ms >= 2000:
                    await self._flush()

    async def flush(self) -> None:
        """Transcribe the remainder of a short recording."""
        async with self._lock:
            await self._flush()

    async def _flush(self) -> None:
        if self._participant is None or self._recognizer is None:
            return
        audio, participant = self._audio, self._participant
        self._audio = PcmData(sample_rate=_RATE, channels=1, format=AudioFormat.F32)
        self._participant = None
        # The feature extractor needs a full 25 ms frame. Digital silence
        # can produce spurious words even on a longer frame.
        if audio.samples.size < _RATE // 40 or not np.any(audio.samples):
            return
        started = time.monotonic()
        raw = await asyncio.to_thread(
            self._recognizer.transcribe, audio.samples.reshape(-1), self._language
        )
        text = _TAG.sub("", raw).strip()
        if not text:
            return
        tags = _TAG.findall(raw)
        language = next((t for t in tags if t in ("zh", "yue", "ja", "ko", "en")), None)
        self._emit_transcript_event(
            text,
            participant,
            stt.TranscriptResponse(
                language=language
                or (None if self._language == "auto" else self._language),
                processing_time_ms=(time.monotonic() - started) * 1000,
                audio_duration_ms=audio.duration_ms,
                model_name=self.model,
            ),
        )

    async def clear(self) -> None:
        async with self._lock:
            self._audio.clear()
            self._participant = None
            await super().clear()

    async def close(self) -> None:
        async with self._lock:
            try:
                await self._flush()
            finally:
                await super().close()
