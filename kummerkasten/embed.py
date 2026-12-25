"""Text to vectors with multilingual-e5-small on the CPU. German and English share one space."""

from functools import cache

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

MODEL = "intfloat/multilingual-e5-small"
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
DIMENSIONS = 384


@cache
def _load() -> tuple[Tokenizer, ort.InferenceSession]:
    tokenizer = Tokenizer.from_file(hf_hub_download(MODEL, "onnx/tokenizer.json", revision=REVISION))
    tokenizer.enable_truncation(512)
    tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
    session = ort.InferenceSession(
        hf_hub_download(MODEL, "onnx/model.onnx", revision=REVISION), providers=["CPUExecutionProvider"]
    )
    return tokenizer, session


def _embed(texts: list[str]) -> np.ndarray:
    tokenizer, session = _load()
    encoded = tokenizer.encode_batch(texts)
    mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
    inputs = {"input_ids": np.array([e.ids for e in encoded], dtype=np.int64), "attention_mask": mask}
    if any(i.name == "token_type_ids" for i in session.get_inputs()):
        inputs["token_type_ids"] = np.zeros_like(mask)
    hidden = session.run(None, inputs)[0]
    mean = (hidden * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
    return mean / np.linalg.norm(mean, axis=1, keepdims=True)


def embed_passages(texts: list[str], batch: int = 16) -> np.ndarray:
    # Similar lengths go together, so short passages are not padded to the longest one.
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    vectors = np.empty((len(texts), DIMENSIONS), dtype=np.float32)
    for start in range(0, len(order), batch):
        rows = order[start : start + batch]
        vectors[rows] = _embed([f"passage: {texts[i]}" for i in rows])
    return vectors


def embed_question(text: str) -> np.ndarray:
    return _embed([f"query: {text}"])[0]
