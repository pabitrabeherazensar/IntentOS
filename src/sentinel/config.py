"""Per-project config. Read from disk on every call, never cached (SPEC-09)."""
from pathlib import Path

import yaml

DEFAULT_DIR = Path(__file__).resolve().parents[2] / "config" / "projects"


def load_project(project: str, config_dir: Path | None = None) -> dict:
    path = Path(config_dir or DEFAULT_DIR) / f"{project}.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))
