"""Which directories may be read. The server checks the paths it is given; the walker checks where each file really is,
because a link inside an allowed directory can point anywhere."""

from __future__ import annotations

import os
from pathlib import Path

ROOTS_ENV = "ISM_REQUIREMENTS_AU_ROOTS"


def allowed_roots() -> list[Path]:
    """The configured directories, or an empty list when reading is unrestricted."""
    return [Path(p).expanduser().resolve() for p in os.environ.get(ROOTS_ENV, "").split(os.pathsep) if p.strip()]


def is_within(resolved: Path, roots: list[Path]) -> bool:
    return any(resolved == r or r in resolved.parents for r in roots)
