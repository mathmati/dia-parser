"""Parse D-Flow FM diagnostic (``.dia``) files into structured data.

Every D-Flow FM run writes a ``.dia`` log in which each message line is
tagged ``** INFO``, ``** WARNING``, ``** ERROR``, ``** FATAL`` (or
``** DEBUG``), and a healthy run ends with an INFO line reporting that the
computation finished. This module turns that log into data, so scripts and
workflows can answer "did my run finish cleanly, and if not, why?" without
grepping:

    >>> report = parse_dia("FlowFM.dia")
    >>> report.ok
    False
    >>> report.errors[0]
    'update_s_explicit: water level below bed level at ...'

Scope is deliberately small: tag counting, message collection, completion
detection, and solver-version extraction. It has no third-party
dependencies (standard library only).

Notes
-----
* ``ok`` means: the completion marker was seen AND no ERROR/FATAL lines
  were logged. A crash that never writes an error line still yields
  ``ok=False`` because the completion marker is missing.
* Multi-line messages: the ``.dia`` format writes continuation text as
  untagged lines; those are ignored by the counters, so counts reflect
  *messages*, not lines.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

__all__ = ["DiaReport", "parse_dia", "parse_dia_text", "find_dia_files"]

_TAG = re.compile(r"^\*\*\s*(DEBUG|INFO|WARNING|ERROR|FATAL)\s*:?\s*(.*)$")
_FINISHED = re.compile(
    r"(computation finished|simulation finished|end of program)", re.IGNORECASE
)
_VERSION = re.compile(r"D-Flow\s*FM\s+version\s+(\S+)", re.IGNORECASE)


@dataclass(frozen=True)
class DiaReport:
    """Structured summary of one ``.dia`` file."""

    path: Path | None
    n_debug: int
    n_info: int
    n_warnings: int
    n_errors: int
    finished: bool
    version: str | None = None
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    last_lines: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """True when the run finished and logged no ERROR/FATAL messages."""
        return self.finished and self.n_errors == 0


def parse_dia_text(
    text: str, path: Path | None = None, keep: int = 10
) -> DiaReport:
    """Parse ``.dia`` content given as a string.

    Parameters
    ----------
    text : str
        The file content.
    path : Path, optional
        Origin of the content, echoed into the report.
    keep : int
        Maximum number of error and warning message strings to retain
        (counters always count all of them).

    Returns
    -------
    DiaReport
    """
    n_debug = n_info = n_warnings = n_errors = 0
    errors: list[str] = []
    warnings: list[str] = []
    finished = False
    version: str | None = None
    lines = text.splitlines()
    for line in lines:
        if version is None:
            version_match = _VERSION.search(line)
            if version_match:
                version = version_match.group(1).rstrip(".,")
        match = _TAG.match(line.strip())
        if not match:
            continue
        tag, message = match.group(1), match.group(2).strip()
        if tag == "DEBUG":
            n_debug += 1
        elif tag == "INFO":
            n_info += 1
            if _FINISHED.search(message):
                finished = True
        elif tag == "WARNING":
            n_warnings += 1
            if len(warnings) < keep:
                warnings.append(message)
        else:  # ERROR or FATAL
            n_errors += 1
            if len(errors) < keep:
                errors.append(message)
    return DiaReport(
        path=path,
        n_debug=n_debug,
        n_info=n_info,
        n_warnings=n_warnings,
        n_errors=n_errors,
        finished=finished,
        version=version,
        errors=errors,
        warnings=warnings,
        last_lines=[ln for ln in lines[-5:] if ln.strip()],
    )


def parse_dia(path: Path | str, keep: int = 10) -> DiaReport:
    """Parse a ``.dia`` file from disk (see :func:`parse_dia_text`)."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f".dia file not found: {path}")
    return parse_dia_text(
        path.read_text(errors="replace"), path=path, keep=keep
    )


def find_dia_files(directory: Path | str) -> list[Path]:
    """All ``.dia`` files under ``directory``, sorted (output dirs included)."""
    return sorted(Path(directory).rglob("*.dia"))
