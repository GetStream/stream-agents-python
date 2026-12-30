"""CPU inference for the FunASR SenseVoiceSmall-onnx v2.0.5 graph."""

from pathlib import Path

import kaldi_native_fbank as knf
import numpy as np
import onnxruntime as ort
import sentencepiece as spm
from numpy.typing import NDArray

_LANGUAGE_IDS = {"auto": 0, "zh": 3, "en": 4, "yue": 7, "ja": 11, "ko": 12}


def _stack_frames(frames: NDArray[np.float32]) -> NDArray[np.float32]:
    """Stack seven adjacent filterbank frames every six frames, repeating edges."""
    centers = np.arange(0, len(frames), 6)
    windows = centers[:, None] + np.arange(-3, 4)
    return frames[windows.clip(0, len(frames) - 1)].reshape(len(centers), -1)


def _decode_ids(ids: NDArray[np.int64]) -> list[int]:
    # CTC repeats separated by a blank represent distinct tokens.
    tokens = ids[np.diff(ids, prepend=-1) != 0]
    return tokens[tokens != 0].tolist()


class SenseVoice:
    def __init__(self, directory: Path):
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            str(directory / "model_quant.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self.tokenizer = spm.SentencePieceProcessor(
            model_file=str(directory / "chn_jpn_yue_eng_ko_spectok.bpe.model")
        )
        vectors = [
            np.fromstring(
                line.split("[", 1)[1].split("]", 1)[0], sep=" ", dtype=np.float32
            )
            for line in (directory / "am.mvn").read_text().splitlines()
            if line.startswith("<LearnRateCoef>")
        ]
        if len(vectors) != 2 or any(v.size != 560 for v in vectors):
            raise ValueError(
                "Expected two 560-element SenseVoice normalization vectors"
            )
        self.shift, self.scale = vectors

    def __call__(
        self, samples: NDArray[np.float32], /, *, language: str, use_itn: bool
    ) -> list[str]:
        # The published frontend uses 25 ms Hamming windows at a 10 ms stride.
        options = knf.FbankOptions()
        options.frame_opts.window_type = "hamming"
        options.frame_opts.dither = 0
        options.mel_opts.num_bins = 80
        bank = knf.OnlineFbank(options)
        bank.accept_waveform(16_000, (samples * 32768.0).tolist())
        if not bank.num_frames_ready:
            return []
        frames = np.stack([bank.get_frame(i) for i in range(bank.num_frames_ready)])
        features = (_stack_frames(frames) + self.shift) * self.scale
        logits, lengths = self.session.run(
            ["ctc_logits", "encoder_out_lens"],
            {
                "speech": features[None],
                "speech_lengths": np.array([len(features)], dtype=np.int32),
                "language": np.array([_LANGUAGE_IDS[language]], dtype=np.int32),
                "textnorm": np.array([14 if use_itn else 15], dtype=np.int32),
            },
        )
        ids = np.argmax(logits[0, : lengths[0]], axis=-1)
        return [self.tokenizer.decode(_decode_ids(ids))]
