"""Local sentence-transformer embedding engine (PyTorch primary, ONNX Runtime fallback)."""

from __future__ import annotations

import hashlib
import os
from typing import Sequence

import numpy as np

DEFAULT_MODEL_NAME = os.getenv("SHARINGAN_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")


def _l2_normalize(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return vecs / norms


class EmbeddingEngine:
    """Loads sentence-transformers/all-MiniLM-L6-v2 and caches passage embeddings.

    Tries `sentence_transformers.SentenceTransformer` first; if PyTorch DLLs are
    unavailable or blocked by OS policy, falls back to the official ONNX weights
    of the exact same `sentence-transformers/all-MiniLM-L6-v2` model.
    """

    def __init__(self, model_name: str = DEFAULT_MODEL_NAME) -> None:
        self.model_name = model_name
        self._backend: str | None = None
        self._st_model = None
        self._ort_session = None
        self._tokenizer = None
        self._load_error: str | None = None
        self._cache: dict[str, np.ndarray] = {}

    def _ensure_loaded(self) -> None:
        if self._backend is not None:
            return
        if self._load_error is not None:
            raise RuntimeError(self._load_error)

        # 1. Primary: SentenceTransformer (PyTorch)
        try:
            from sentence_transformers import SentenceTransformer

            self._st_model = SentenceTransformer(self.model_name)
            self._backend = "sentence_transformers"
            return
        except Exception as st_exc:
            # 2. Fallback: Official ONNX export of the same HuggingFace model
            try:
                import onnxruntime as ort
                from huggingface_hub import hf_hub_download
                from tokenizers import Tokenizer

                model_path = hf_hub_download(repo_id=self.model_name, filename="onnx/model.onnx")
                tok_path = hf_hub_download(repo_id=self.model_name, filename="tokenizer.json")
                self._ort_session = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
                self._tokenizer = Tokenizer.from_file(tok_path)
                self._tokenizer.enable_truncation(max_length=256)
                self._tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
                self._backend = "onnxruntime"
                return
            except Exception as ort_exc:
                self._load_error = (
                    f"Failed to load embedding model '{self.model_name}'. "
                    f"First run requires internet access to download weights from HuggingFace. "
                    f"SentenceTransformers error: {st_exc}; ONNX fallback error: {ort_exc}"
                )
                raise RuntimeError(self._load_error) from ort_exc

    @property
    def is_loaded(self) -> bool:
        return self._backend is not None

    @property
    def backend_name(self) -> str:
        return self._backend or "unloaded"

    def _encode_batch(self, texts: list[str]) -> np.ndarray:
        if self._backend == "sentence_transformers":
            assert self._st_model is not None
            return self._st_model.encode(
                texts,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )

        assert self._ort_session is not None and self._tokenizer is not None
        encodings = self._tokenizer.encode_batch(texts)
        input_ids = np.array([e.ids for e in encodings], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encodings], dtype=np.int64)
        token_type_ids = np.zeros_like(input_ids, dtype=np.int64)

        input_names = {inp.name for inp in self._ort_session.get_inputs()}
        feeds = {"input_ids": input_ids, "attention_mask": attention_mask}
        if "token_type_ids" in input_names:
            feeds["token_type_ids"] = token_type_ids

        outputs = self._ort_session.run(None, feeds)
        token_embeddings = outputs[0]  # (batch, seq_len, hidden_dim)

        # Mean pooling with attention mask
        mask_expanded = np.expand_dims(attention_mask, axis=-1).astype(np.float32)
        summed = np.sum(token_embeddings * mask_expanded, axis=1)
        counts = np.clip(mask_expanded.sum(axis=1), a_min=1e-9, a_max=None)
        pooled = summed / counts
        return _l2_normalize(pooled).astype(np.float32)

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        """Encode a sequence of passages into L2-normalized embedding vectors."""
        if not texts:
            return np.zeros((0, 384), dtype=np.float32)

        self._ensure_loaded()

        missing_indices: list[int] = []
        missing_texts: list[str] = []
        results: list[np.ndarray | None] = [None] * len(texts)

        for idx, text in enumerate(texts):
            key = hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()
            cached = self._cache.get(key)
            if cached is not None:
                results[idx] = cached
            else:
                missing_indices.append(idx)
                missing_texts.append(text)

        if missing_texts:
            encoded = self._encode_batch(missing_texts)
            for idx, vec in zip(missing_indices, encoded):
                key = hashlib.sha256(texts[idx].encode("utf-8", errors="ignore")).hexdigest()
                self._cache[key] = vec
                results[idx] = vec

        return np.vstack([r for r in results if r is not None])

    def best_passage_matches(
        self,
        queries: Sequence[str],
        passages: Sequence[str],
    ) -> list[tuple[int, float]]:
        """For each query passage, return (best_passage_index, cosine_similarity)."""
        if not queries or not passages:
            return [(-1, 0.0) for _ in queries]

        q_vecs = self.encode(queries)
        p_vecs = self.encode(passages)
        # Both q_vecs and p_vecs are L2-normalized, so dot product == cosine similarity
        sim_matrix = q_vecs @ p_vecs.T

        best: list[tuple[int, float]] = []
        for row in sim_matrix:
            best_idx = int(np.argmax(row))
            best_score = float(np.clip(row[best_idx], -1.0, 1.0))
            best.append((best_idx, best_score))
        return best
