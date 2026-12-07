from __future__ import annotations

import hashlib
import os
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen


MODEL_REVISION = "636ae705ff62db7fcdb8af27b19abb8ffc168f34"
MODEL_URL = (
    "https://huggingface.co/litert-community/MediaPipe-ImageSegmenter-Hair/"
    f"resolve/{MODEL_REVISION}/hair_segmenter.tflite"
)
EXPECTED_SHA256 = "2628cf3ce5f695f604cbea2841e00befcaa3624bf80caf3664bef2656d59bf84"
MODEL_PATH = Path(__file__).parents[1] / "models" / "hair_segmenter.tflite"
MAX_MODEL_BYTES = 2 * 1024 * 1024


def main() -> None:
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    if MODEL_PATH.is_file() and _sha256(MODEL_PATH) == EXPECTED_SHA256:
        print(f"Hair segmentation model already verified at {MODEL_PATH}")
        return

    request = Request(MODEL_URL, headers={"User-Agent": "BeautyMatch-model-setup/1.0"})
    digest = hashlib.sha256()
    downloaded = 0
    temporary_path: Path | None = None
    try:
        with urlopen(request, timeout=60) as response:
            with tempfile.NamedTemporaryFile(
                dir=MODEL_PATH.parent,
                prefix="hair-segmenter-",
                suffix=".download",
                delete=False,
            ) as output:
                temporary_path = Path(output.name)
                while chunk := response.read(256 * 1024):
                    downloaded += len(chunk)
                    if downloaded > MAX_MODEL_BYTES:
                        raise RuntimeError("Hair model download exceeded the 2 MB safety limit.")
                    digest.update(chunk)
                    output.write(chunk)
        if digest.hexdigest() != EXPECTED_SHA256:
            raise RuntimeError("Downloaded hair model SHA-256 does not match the pinned asset.")
        if downloaded < 100_000:
            raise RuntimeError("Downloaded hair model is too small to be a valid TFLite asset.")
        os.replace(temporary_path, MODEL_PATH)
        print(
            f"Downloaded and verified the Apache-2.0 hair model "
            f"({downloaded:,} bytes) to {MODEL_PATH}"
        )
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as model:
        while chunk := model.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


if __name__ == "__main__":
    main()
