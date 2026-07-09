from pathlib import Path


SUSPICIOUS_EXTENSIONS = {".exe", ".bat", ".cmd", ".sh", ".js"}
LARGE_FILE_THRESHOLD_BYTES = 10 * 1024 * 1024


def find_threat_reasons(original_name: str, mime_type: str, size: int) -> list[str]:
    reasons: list[str] = []
    extension = Path(original_name).suffix.lower()

    if extension in SUSPICIOUS_EXTENSIONS:
        reasons.append(f"suspicious extension {extension}")

    if size > LARGE_FILE_THRESHOLD_BYTES:
        reasons.append("file is larger than 10 MB")

    if extension == ".pdf" and mime_type not in {"application/pdf", "application/octet-stream"}:
        reasons.append("pdf extension does not match mime type")

    return reasons
