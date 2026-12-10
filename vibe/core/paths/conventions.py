from __future__ import annotations

from pathlib import Path

AGENTS_MD_FILENAME = "AGENTS.md"

# Instruction files loaded from the user config dir, the working directory, and
# its parents. Ordered by precedence: the first match wins per directory, so an
# ``AGENTS.override.md`` replaces the ``AGENTS.md`` sitting beside it.
INSTRUCTION_FILENAMES: tuple[str, ...] = (
    "AGENTS.override.md",
    "AGENTS.md",
    "AGENTS.MD",
    "CLAUDE.md",
    "CLAUDE.MD",
)


def find_instruction_file(directory: Path) -> Path | None:
    """Highest-precedence instruction file present in *directory*, if any."""
    for filename in INSTRUCTION_FILENAMES:
        candidate = directory / filename
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None
