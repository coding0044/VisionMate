import pytest
from fastapi import HTTPException, UploadFile

from app.utils.files import read_upload, safe_result_path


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
