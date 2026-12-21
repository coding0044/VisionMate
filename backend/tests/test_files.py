import numpy as np
import pytest
from fastapi import HTTPException, UploadFile

from app.utils import files
from app.utils.files import read_upload, safe_depth_map_path, safe_result_path, save_depth_visualization


@pytest.mark.anyio
async def test_upload_rejects_unsupported_extension() -> None:
    upload = UploadFile(filename="note.txt", file=__import__("io").BytesIO(b"data"))
    with pytest.raises(HTTPException) as error:
        await read_upload(upload, {".jpg"})
    assert error.value.status_code == 415


def test_results_endpoint_rejects_untrusted_filename() -> None:
    with pytest.raises(HTTPException) as error:
        safe_result_path("..\\secret.jpg")
    assert error.value.status_code == 404


def test_depth_visualization_is_a_safe_served_png(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(files, "OUTPUT_DIR", tmp_path)
    depth_map = np.linspace(0.5, 8.0, 100, dtype=np.float32).reshape(10, 10)

    filename = save_depth_visualization(depth_map)

    assert filename.endswith(".png")
    assert safe_depth_map_path(filename).is_file()
    with pytest.raises(HTTPException) as error:
        safe_depth_map_path("..\\secret.png")
    assert error.value.status_code == 404
