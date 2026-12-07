from __future__ import annotations

import hashlib
import os
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen


MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
)
EXPECTED_MD5 = "b0e7274907a1644404fef66b28dd6d85"
MODEL_PATH = Path(__file__).parents[1] / "models" / "face_landmarker.task"
MAX_MODEL_BYTES = 20 * 1024 * 1024


def main() -> None:
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    if MODEL_PATH.is_file() and _md5(MODEL_PATH) == EXPECTED_MD5:
        print(f"MediaPipe model already verified at {MODEL_PATH}")
        return

    request = Request(MODEL_URL, headers={"User-Agent": "BeautyMatch-model-setup/1.0"})
    digest = hashlib.md5()
    downloaded = 0
    temporary_path: Path | None = None
    try:
        with urlopen(request, timeout=60) as response:
            with tempfile.NamedTemporaryFile(
                dir=MODEL_PATH.parent,
                prefix="face_landmarker-",
                suffix=".download",
                delete=False,
            ) as output:
                temporary_path = Path(output.name)
                while chunk := response.read(1024 * 1024):
                    downloaded += len(chunk)
                    if downloaded > MAX_MODEL_BYTES:
                        raise RuntimeError("Model download exceeded the 20 MB safety limit.")
                    digest.update(chunk)
                    output.write(chunk)
        if digest.hexdigest() != EXPECTED_MD5:
            raise RuntimeError("Downloaded model checksum does not match the official asset.")
        with temporary_path.open("rb") as model:
            signature = model.read(6)
            if not (
                signature.startswith(b"PK\x03\x04")
                or signature.startswith(b"\x00\x00PK\x03\x04")
            ):
                raise RuntimeError("Downloaded file is not a valid MediaPipe task bundle.")
        os.replace(temporary_path, MODEL_PATH)
        print(f"Downloaded and verified MediaPipe model ({downloaded:,} bytes) to {MODEL_PATH}")
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as model:
        while chunk := model.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


if __name__ == "__main__":
    main()
