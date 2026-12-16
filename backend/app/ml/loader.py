"""Hybrid model loader with SHA-256 artifact integrity verification (TRD §8.4, T05)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, cast

from app.ml.dummy_predictor import DummySentimentPredictor
from app.ml.predictor import SentimentPredictor

MODEL_FILENAME = "model.joblib"
METADATA_FILENAME = "metadata.json"
DEFAULT_HF_CACHE_DIR = Path("/tmp/kabarindong-models")


def compute_sha256(file_path: Path, chunk_size: int = 65_536) -> str:
    """Compute lowercase hexadecimal SHA-256 checksum of a file."""
    if not file_path.is_file():
        raise FileNotFoundError(f"Model artifact not found: {file_path}")
    digest = hashlib.sha256()
    with file_path.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def verify_sha256(file_path: Path, expected_sha256: str) -> str:
    """Verify file SHA-256 against expected checksum; fail fast on mismatch."""
    expected = expected_sha256.strip().lower()
    if not expected:
        raise ValueError("Expected SHA-256 checksum must not be empty.")
    actual = compute_sha256(file_path)
    if actual != expected:
        raise ValueError(
            f"SHA-256 mismatch for {file_path.name}: expected {expected}, got {actual}"
        )
    return actual


def verify_model_artifact(model_dir: Path) -> tuple[Path, dict[str, Any]]:
    """Validate that `model.joblib` and `metadata.json` exist and match SHA-256."""
    model_path = model_dir / MODEL_FILENAME
    meta_path = model_dir / METADATA_FILENAME

    if not meta_path.is_file():
        raise FileNotFoundError(f"Missing model metadata file: {meta_path}")
    if not model_path.is_file():
        raise FileNotFoundError(f"Missing model bundle file: {model_path}")

    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    expected_sha256 = str(metadata.get("sha256", "")).strip()
    if not expected_sha256:
        raise ValueError(f"metadata.json at {meta_path} does not define a 'sha256' field.")

    verify_sha256(model_path, expected_sha256)
    return model_path, metadata


def resolve_model_dir(
    *,
    model_source: str,
    model_local_dir: str,
    hf_model_repo: str | None = None,
    hf_token: str | None = None,
    cache_dir: Path = DEFAULT_HF_CACHE_DIR,
) -> Path:
    """Resolve local path to model directory, downloading from HF Hub when configured."""
    source = model_source.strip().lower()
    if source == "local":
        return Path(model_local_dir)

    if source == "hf_hub":
        if not hf_model_repo:
            raise ValueError("HF_MODEL_REPO is required when MODEL_SOURCE='hf_hub'.")
        try:
            from huggingface_hub import hf_hub_download  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "huggingface-hub is required when MODEL_SOURCE='hf_hub'."
            ) from exc

        target_dir = cache_dir / hf_model_repo.replace("/", "__")
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname in (METADATA_FILENAME, MODEL_FILENAME):
            hf_hub_download(
                repo_id=hf_model_repo,
                filename=fname,
                local_dir=str(target_dir),
                token=hf_token or None,
            )
        return target_dir

    raise ValueError(f"Unsupported MODEL_SOURCE: {model_source!r}. Expected 'local' or 'hf_hub'.")


def load_predictor(
    *,
    model_backend: str | None = None,
    model_source: str | None = None,
    model_local_dir: str | None = None,
    hf_model_repo: str | None = None,
    hf_token: str | None = None,
) -> SentimentPredictor:
    """Factory that loads the configured SentimentPredictor implementation."""
    backend = (model_backend or os.getenv("MODEL_BACKEND") or "dummy").strip().lower()
    source = (model_source or os.getenv("MODEL_SOURCE") or "local").strip().lower()
    local_dir = model_local_dir or os.getenv("MODEL_LOCAL_DIR") or "./artifacts/svm"
    repo = hf_model_repo if hf_model_repo is not None else (os.getenv("HF_MODEL_REPO") or "")
    token = hf_token if hf_token is not None else (os.getenv("HF_TOKEN") or "")

    if backend == "dummy":
        return DummySentimentPredictor()

    if backend == "svm":
        resolved_dir = resolve_model_dir(
            model_source=source,
            model_local_dir=local_dir,
            hf_model_repo=repo or None,
            hf_token=token or None,
        )
        model_path, metadata = verify_model_artifact(resolved_dir)
        try:
            from app.ml.svm_predictor import SvmSentimentPredictor  # type: ignore[import-not-found]
        except ImportError as exc:
            raise NotImplementedError(
                "SvmSentimentPredictor is not implemented yet (scheduled for T19)."
            ) from exc
        predictor = SvmSentimentPredictor(model_path=model_path, metadata=metadata)
        return cast(SentimentPredictor, predictor)

    if backend == "indobert":
        raise NotImplementedError(
            "IndoBertPredictor is reserved for Upgrade 3 (MODEL_BACKEND='indobert')."
        )

    raise ValueError(
        f"Unsupported MODEL_BACKEND: {backend!r}. Expected 'dummy', 'svm', or 'indobert'."
    )
