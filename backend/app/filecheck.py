"""File type from the bytes themselves (magic bytes), never from the file name."""
import io

from PIL import Image

MAGIC = (
    (b"%PDF-", "pdf"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"\xff\xd8\xff", "jpeg"),
)
# Active content a discharge summary never needs.
_PDF_ACTIVE = (b"/JavaScript", b"/JS", b"/Launch", b"/EmbeddedFile", b"/OpenAction")


def sniff(data: bytes) -> str | None:
    """'pdf' | 'png' | 'jpeg' | 'text', or None if it is none of these."""
    for magic, kind in MAGIC:
        if data.startswith(magic):
            return kind
    if b"\x00" in data[:4096]:
        return None
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return "text"


def check_pdf(data: bytes) -> bool:
    return not any(tag in data for tag in _PDF_ACTIVE)


def check_image(data: bytes) -> bool:
    try:
        with Image.open(io.BytesIO(data)) as im:
            im.verify()
        return True
    except Exception:
        return False


def reencode_jpeg(data: bytes, max_side: int = 1600) -> bytes:
    """Decode and save again: drops anything hidden in the file and its metadata (e.g. GPS)."""
    with Image.open(io.BytesIO(data)) as im:
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=85)
        return out.getvalue()
