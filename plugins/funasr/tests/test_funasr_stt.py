import asyncio
import os
from pathlib import Path

import numpy as np
import pytest
from getstream.video.rtc.track_util import PcmData
from numpy.typing import NDArray
from stream_agents.core.edge.types import Participant
from stream_agents.core.stt import Transcript
from stream_agents.plugins import funasr
from stream_agents.plugins.funasr._sensevoice import _decode_ids, _stack_frames


class Recognizer:
    def __init__(self, response: str = "<|zh|><|NEUTRAL|><|Speech|><|withitn|>你好"):
        self.response = response
        self.frames: list[int] = []

    def __call__(
        self, samples: NDArray[np.float32], /, *, language: str, use_itn: bool
    ) -> list[str]:
        assert samples.dtype == np.float32
        assert samples.ndim == 1
        assert language == "auto"
        assert use_itn
        self.frames.append(samples.size)
        return [self.response]


def audio(ms: int, rate: int = 16_000) -> PcmData:
    return PcmData.from_numpy(
        np.ones(ms * rate // 1000, dtype=np.int16), sample_rate=rate
    )


async def test_chunks_emit_one_final_with_language_and_duration(
    participant: Participant,
):
    client = Recognizer()
    stt = funasr.STT(client=client)
    await stt.warmup()
    await stt.process_audio(audio(1000, 8000), participant)
    assert not client.frames
    await stt.process_audio(audio(1000), participant)
    await stt.close()
    items = [item async for item in stt.output]
    assert len(items) == 1
    transcript = items[0]
    assert isinstance(transcript, Transcript)
    assert transcript.text == "你好"
    assert transcript.final
    assert transcript.language == "zh"
    assert transcript.model_name == "SenseVoiceSmall"
    assert transcript.participant is participant
    assert transcript.audio_duration_ms == pytest.approx(2000, abs=1)
    assert client.frames == [32000]


async def test_speakers_and_short_tail_are_kept_separate(participant: Participant):
    client = Recognizer()
    stt = funasr.STT(client=client)
    other = Participant({}, id="second", user_id="second")
    await stt.process_audio(audio(250), participant)
    await stt.process_audio(audio(500), other)
    await stt.flush()
    await stt.close()
    assert client.frames == [4000, 8000]
    assert [
        item.participant.id async for item in stt.output if isinstance(item, Transcript)
    ] == [
        participant.id,
        other.id,
    ]


async def test_clear_discards_pending_audio_and_close_flushes_once(
    participant: Participant,
):
    client = Recognizer()
    stt = funasr.STT(client=client)
    await stt.process_audio(audio(700), participant)
    await stt.clear()
    await stt.process_audio(audio(400), participant)
    await stt.close()
    await stt.process_audio(audio(3000), participant)
    assert client.frames == [6400]


@pytest.mark.parametrize("raw", ["", "<|nospeech|><|NEUTRAL|><|BGM|><|woitn|> "])
async def test_no_empty_transcript(raw: str, participant: Participant):
    stt = funasr.STT(client=Recognizer(raw))
    await stt.process_audio(audio(0), participant)
    await stt.process_audio(audio(2300), participant)
    await stt.close()
    assert [item async for item in stt.output] == []


async def test_local_directory_never_falls_back_to_network(tmp_path: Path):
    stt = funasr.STT(model_dir=tmp_path)
    with pytest.raises(FileNotFoundError, match="model_quant.onnx"):
        await stt.warmup()
    await stt.close()


@pytest.mark.integration
async def test_sensevoice_cpu(mia_audio_16khz: PcmData, participant: Participant):
    stt = funasr.STT(model_dir=os.environ.get("SENSEVOICE_MODEL_DIR"))
    try:
        await stt.warmup()
        await stt.process_audio(mia_audio_16khz, participant)
        await stt.flush()
        item = await asyncio.wait_for(stt.output.get(), 10)
        assert isinstance(item, Transcript)
        assert item.final and item.language == "en"
        assert "forgotten treasures" in item.text.lower()
    finally:
        await stt.close()


@pytest.mark.parametrize("duration, silent", [(20, False), (2000, True)])
async def test_no_transcript_for_incomplete_frame_or_silence(
    participant: Participant, duration: int, silent: bool
):
    client = Recognizer()
    stt = funasr.STT(client=client)
    pcm = audio(duration)
    if silent:
        pcm = PcmData.from_numpy(
            np.zeros(duration * 16, dtype=np.int16), sample_rate=16_000
        )
    await stt.process_audio(pcm, participant)
    await stt.close()
    assert not client.frames
    assert [item async for item in stt.output] == []


def test_ctc_keeps_repeats_separated_by_blanks():
    assert _decode_ids(np.array([0, 3, 3, 0, 3, 8, 8, 0])) == [3, 3, 8]


def test_features_repeat_last_frame_without_dropping_short_tail():
    frames = np.arange(8, dtype=np.float32)[:, None]
    assert _stack_frames(frames).tolist() == [
        [0, 0, 0, 0, 1, 2, 3],
        [3, 4, 5, 6, 7, 7, 7],
    ]
