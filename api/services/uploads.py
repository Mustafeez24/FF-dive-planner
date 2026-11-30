import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path, PurePath

from fastapi import UploadFile

from api.errors import ApiError

READ_CHUNK = 64 * 1024


def safe_file_name(name: str | None) -> str:
    base = PurePath((name or "").replace("\\", "/")).name.strip()
    return base[:120] or "bookings.csv"


async def read_csv_upload(upload: UploadFile, max_bytes: int) -> bytes:
    if not safe_file_name(upload.filename).lower().endswith(".csv"):
        raise ApiError(400, "Upload a .csv file.")
    data = bytearray()
    while chunk := await upload.read(READ_CHUNK):
        data.extend(chunk)
        if len(data) > max_bytes:
            raise ApiError(413, f"The file is larger than the {max_bytes // (1024 * 1024)} MB limit.")
    if not data.strip():
        raise ApiError(400, "The file is empty.")
    if b"\x00" in data:
        raise ApiError(400, "The file is not a text CSV file.")
    try:
        data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ApiError(400, "The file is not UTF-8 text. Save it as CSV UTF-8 and upload it again.") from None
    return bytes(data)


@contextmanager
def temporary_csv(content: bytes) -> Iterator[Path]:
    """Writes content to a private temporary file and always deletes it afterwards."""
    fd, name = tempfile.mkstemp(prefix="ff-upload-", suffix=".csv")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(content)
        yield Path(name)
    finally:
        try:
            os.unlink(name)
        except FileNotFoundError:
            pass
