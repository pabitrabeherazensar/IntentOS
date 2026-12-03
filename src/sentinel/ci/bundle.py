"""What one failed CI run gives Sentinel: JUnit XML, screenshots and log text. Read in memory only.

Archives are never extracted to disk. Only a few file types are kept, sizes are capped, and a file's
archive path is never used as a path on this machine (only its base name, as a dictionary key).
"""
import io
import zipfile
from dataclasses import dataclass, field
from pathlib import PurePosixPath

IMAGES = {".png", ".jpg", ".jpeg"}
TEXT = {".log", ".txt"}
ALLOWED = IMAGES | TEXT | {".xml"}
MAX_LOG_CHARS = 200_000


class BundleError(ValueError):
    pass


@dataclass
class RunBundle:
    run_id: str
    link: str
    environment: str | None = None
    junit: list[bytes] = field(default_factory=list)
    files: dict[str, bytes] = field(default_factory=dict)  # screenshots by base name
    log_text: str = ""
    error: str = ""


def ext(name: str) -> str:
    return PurePosixPath(name.replace("\\", "/")).suffix.lower()


def base(name: str) -> str:
    return PurePosixPath(name.replace("\\", "/")).name


def read_zip(data: bytes, max_members=500, max_member_bytes=10_000_000, max_total=50_000_000) -> dict[str, bytes]:
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise BundleError("The CI artifact is not a valid zip file.") from e
    infos = [i for i in z.infolist() if not i.is_dir()]
    if len(infos) > max_members:
        raise BundleError(f"The CI artifact has too many files (limit {max_members}).")
    out, total = {}, 0
    for i in infos:
        if ext(i.filename) not in ALLOWED:
            continue
        if i.file_size > max_member_bytes:
            raise BundleError("A file in the CI artifact is too large.")
        with z.open(i) as f:
            blob = f.read(max_member_bytes + 1)
        if len(blob) > max_member_bytes:
            raise BundleError("A file in the CI artifact is too large.")
        total += len(blob)
        if total > max_total:
            raise BundleError("The CI artifact is too large.")
        out[base(i.filename)] = blob
    return out


def bundle_from_files(run_id, link, environment, files: dict[str, bytes], extra_log: str = "",
                      junit_pattern: str = "*.xml") -> RunBundle:
    """Split a name->bytes map into JUnit XML, screenshots and log text."""
    from fnmatch import fnmatch

    junit = [v for k, v in files.items() if ext(k) == ".xml" and fnmatch(k, junit_pattern)]
    shots = {k: v for k, v in files.items() if ext(k) in IMAGES}
    logs = [v.decode("utf-8", "replace") for k, v in files.items() if ext(k) in TEXT]
    text = "\n".join([t for t in [*logs, extra_log] if t])
    return RunBundle(run_id, link, environment, junit, shots, text[-MAX_LOG_CHARS:])
