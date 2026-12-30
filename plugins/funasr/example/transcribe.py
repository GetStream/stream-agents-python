"""Transcribe a short PCM16 WAV file on the local CPU."""

import argparse
import asyncio
import wave
from pathlib import Path

from getstream.video.rtc.track_util import PcmData
from stream_agents.core.edge.types import Participant
from stream_agents.core.stt import Transcript
from stream_agents.plugins import funasr


async def transcribe(path: Path, model_dir: Path | None) -> None:
    participant = Participant({}, id="file", user_id="file")
    recognizer = funasr.STT(model_dir=model_dir)
    try:
        await recognizer.warmup()
        with wave.open(str(path), "rb") as audio:
            if audio.getsampwidth() != 2 or audio.getnchannels() != 1:
                raise ValueError("Use a mono PCM16 WAV file")
            pcm = PcmData.from_bytes(
                audio.readframes(audio.getnframes()), sample_rate=audio.getframerate()
            )
        await recognizer.process_audio(pcm, participant)
        await recognizer.flush()
    finally:
        await recognizer.close()
    async for item in recognizer.output:
        if isinstance(item, Transcript):
            print(item.text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path)
    parser.add_argument("--model-dir", type=Path)
    args = parser.parse_args()
    asyncio.run(transcribe(args.audio, args.model_dir))
