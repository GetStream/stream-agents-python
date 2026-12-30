# Local speech recognition with FunASR

Use [SenseVoice Small](https://github.com/QwenAudio/SenseVoice) to transcribe short
utterances on CPU with the official FunASR model and ONNX Runtime. Audio stays on the machine.
No API key, GPU or PyTorch installation is required.

## Try a recording

From the repository root with Python 3.12, run these commands with a short mono
PCM16 WAV file. The first run downloads about 242 MB of model files from
ModelScope, checks their SHA-256 digests and caches them for subsequent calls.

```sh
uv sync --frozen --package stream-agents --extra funasr
uv run --no-sync python plugins/funasr/example/transcribe.py recording.wav
```

## Use in an agent

```python
from stream_agents.plugins import funasr

# Pass this instance as the agent's stt argument.
recognizer = funasr.STT(language="auto")
```

Choose automatic detection or specify `zh`, `yue`, `en`, `ja` or `ko`. The provider
buffers incoming audio until it has at least two seconds or the speaker changes.
It sends final transcripts only. Words can be split across segment boundaries.
For standalone use, call `await recognizer.warmup()` first and
`await recognizer.flush()` at the end of a recording. Closing also flushes any
remaining audio. See the [example](example/transcribe.py).

## Run offline

Pass `model_dir="/path/to/sensevoice"` to `STT` or `--model-dir /path/to/sensevoice`
to the example. The directory must contain these three files. A missing file
raises an error without trying to download it.

- [SenseVoiceSmall-onnx v2.0.5](https://modelscope.cn/models/iic/SenseVoiceSmall-onnx/files?Revision=v2.0.5) supplies `model_quant.onnx` and `am.mvn`.
- [SenseVoiceSmall](https://modelscope.cn/models/iic/SenseVoiceSmall/files) supplies `chn_jpn_yue_eng_ko_spectok.bpe.model`.

Review the [model license](https://github.com/QwenAudio/SenseVoice/blob/main/MODEL_LICENSE.md)
before distributing the weights.
