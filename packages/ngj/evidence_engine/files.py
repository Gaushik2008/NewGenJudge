"""Evidence intake: sniff the real file type, hash, store by content address, extract text.

Uploaded bytes are untrusted. The stored name is the SHA-256, never anything the user typed.
"""
import hashlib
import io
import re
import shutil
import subprocess
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from ngj.shared.config import get_settings

MAX_BYTES = 15 * 1024 * 1024
MAX_PDF_PAGES = 300
KINDS = {"contract", "invoice", "receipt", "email", "screenshot", "message", "payment_record", "photograph",
         "delivery_acknowledgement", "agreement", "notice", "public_legal_document", "other"}


class RejectedUpload(ValueError):
    pass


def sniff(data: bytes) -> str:
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if b"\0" not in data:
        try:
            data.decode("utf-8")
            return "text/plain"
        except UnicodeDecodeError:
            pass
    raise RejectedUpload("Only PDF, PNG, JPEG and plain-text files are accepted")


def safe_name(name: str) -> str:
    name = Path(name.replace("\\", "/")).name
    return re.sub(r"[^A-Za-z0-9._ -]", "_", name)[:120] or "file"


def store(case_id: str, data: bytes) -> tuple[str, Path]:
    digest = hashlib.sha256(data).hexdigest()
    folder = Path(get_settings().storage_dir) / case_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / digest
    if not path.exists():
        path.write_bytes(data)
    return digest, path


def stored_path(case_id: str, digest: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}", case_id) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("bad storage key")
    return Path(get_settings().storage_dir) / case_id / digest


def delete_case_files(case_id: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{32}", case_id):
        raise ValueError("bad storage key")
    shutil.rmtree(Path(get_settings().storage_dir) / case_id, ignore_errors=True)


def scan(path: Path) -> str:
    """clean | infected | not_scanned. Uses ClamAV when it is installed; never claims a scan it did not run."""
    exe = shutil.which("clamdscan") or shutil.which("clamscan")
    if exe is None or not get_settings().malware_scan:
        return "not_scanned"
    try:
        result = subprocess.run([exe, "--no-summary", str(path)], capture_output=True, timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return "not_scanned"
    return {0: "clean", 1: "infected"}.get(result.returncode, "not_scanned")


_AMOUNT = re.compile(r"(?:Rs\.?|INR|₹)\s*([\d,]+(?:\.\d{1,2})?)", re.IGNORECASE)


def find_dates(text: str) -> list[dict]:
    """Dated mentions with the original text kept beside the normalised value (see temporal_engine)."""
    from ngj.temporal_engine.engine import parse_dates
    return [{"date": m.value, "raw": m.raw, "at": m.start, "snippet": m.snippet, "role": m.role,
             "problem": m.problem, "alternative": m.alternative} for m in parse_dates(text)]


def find_amounts(text: str) -> list[str]:
    out = []
    for m in _AMOUNT.finditer(text):
        try:
            out.append(str(Decimal(m.group(1).replace(",", ""))))
        except InvalidOperation:
            continue
    return out


def ocr(data: bytes) -> str:
    """Text read from an image by Tesseract, or '' when it is not installed or fails."""
    exe = shutil.which("tesseract")
    if exe is None:
        return ""
    try:
        result = subprocess.run([exe, "stdin", "stdout"], input=data, capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.decode("utf-8", "replace") if result.returncode == 0 else ""


def extract(data: bytes, media_type: str) -> tuple[str, dict]:
    """(text, facts about the file). Image text is not read: no OCR engine is wired in."""
    info: dict = {"indicators": []}
    text = ""
    if media_type == "text/plain":
        text = data.decode("utf-8")
    elif media_type == "application/pdf":
        try:
            reader = PdfReader(io.BytesIO(data))
            # Bound the work an uploaded PDF can demand: at most MAX_PDF_PAGES pages are read.
            pages = reader.pages[:MAX_PDF_PAGES]
            if len(reader.pages) > MAX_PDF_PAGES:
                info["indicators"].append(f"Only the first {MAX_PDF_PAGES} of {len(reader.pages)} pages were read.")
            text = "\n".join((p.extract_text() or "") for p in pages)
            meta = reader.metadata or {}
            info["pdf"] = {k.lstrip("/"): str(v)[:200] for k, v in meta.items()}
            info["pages"] = len(reader.pages)
            created, modified = meta.get("/CreationDate"), meta.get("/ModDate")
            if created and modified and str(created)[:16] != str(modified)[:16]:
                info["indicators"].append("PDF metadata shows it was modified after it was created. "
                                          "This is common and is not proof of tampering.")
            if not text.strip():
                info["indicators"].append("No text layer: this PDF is a scan and its contents were not read.")
        except (PyPdfError, ValueError, KeyError, OSError):
            info["indicators"].append("The PDF could not be parsed; its contents were not read.")
    else:
        text = ocr(data)
        info["ocr"] = bool(text.strip())
        info["indicators"].append(
            "Text was read from this image by OCR and may contain misreadings." if text.strip()
            else "No text could be read from this image; describe what it shows in the title.")
    info["dates"] = find_dates(text)[:200]
    info["amounts"] = find_amounts(text)[:200]
    return text[:500_000], info
