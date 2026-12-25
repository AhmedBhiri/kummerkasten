"""Second look at the search results: a small model reads question and passage together."""

from functools import cache

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
REVISION = "1427fd652930e4ba29e8149678df786c240d8825"


@cache
def _load() -> tuple[Tokenizer, ort.InferenceSession]:
    tokenizer = Tokenizer.from_file(hf_hub_download(MODEL, "tokenizer.json", revision=REVISION))
    tokenizer.enable_truncation(512)
    tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
    session = ort.InferenceSession(
        hf_hub_download(MODEL, "onnx/model.onnx", revision=REVISION), providers=["CPUExecutionProvider"]
    )
    return tokenizer, session


def rerank(question: str, documents: dict[str, str]) -> list[str]:
    """Keys of the documents, best match first."""
    if not documents:
        return []
    tokenizer, session = _load()
    encoded = tokenizer.encode_batch([(question, text) for text in documents.values()])
    inputs = {
        "input_ids": np.array([e.ids for e in encoded], dtype=np.int64),
        "attention_mask": np.array([e.attention_mask for e in encoded], dtype=np.int64),
    }
    if any(i.name == "token_type_ids" for i in session.get_inputs()):
        inputs["token_type_ids"] = np.zeros_like(inputs["input_ids"])
    scores = session.run(None, inputs)[0][:, 0]
    keys = list(documents)
    return [keys[i] for i in np.argsort(-scores, kind="stable")]
