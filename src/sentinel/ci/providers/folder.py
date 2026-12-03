"""A drop folder: any CI can copy JUnit XML, screenshots and logs here. Each subfolder is one run.

If there are no subfolders and the folder holds JUnit XML, the folder itself is one run. There is no date
filter: a drop folder is explicit, and sentinel remembers which runs it has already handled.
"""
import re
from datetime import datetime
from pathlib import Path

from sentinel.ci.bundle import ALLOWED, ext, bundle_from_files

MAX_FILE = 10_000_000


def _read(folder: Path) -> dict[str, bytes]:
    out = {}
    for p in sorted(folder.iterdir()):
        if p.is_file() and ext(p.name) in ALLOWED and p.stat().st_size <= MAX_FILE:
            out[p.name] = p.read_bytes()
    return out


class FolderProvider:
    def __init__(self, path, junit_pattern="*.xml"):
        self.path, self.pattern = Path(path), junit_pattern

    def failed_runs(self, since: datetime, limit: int):
        subs = sorted((d for d in self.path.iterdir() if d.is_dir()), key=lambda d: d.stat().st_mtime, reverse=True)
        runs = subs[:limit] if subs else [self.path]
        for d in runs:
            files = _read(d)
            if not any(ext(k) == ".xml" for k in files):
                continue
            slug = re.sub(r"[^A-Za-z0-9_-]+", "-", d.name).strip("-") or "drop"
            yield bundle_from_files(f"folder-{slug}", d.resolve().as_uri(), "CI drop folder", files,
                                    junit_pattern=self.pattern)
