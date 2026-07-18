"""Tests for the standalone .dia parser (stdlib-only, no fixtures needed
beyond tmp_path)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "package"))

from dia_parser import DiaReport, find_dia_files, parse_dia, parse_dia_text  # noqa: E402

CLEAN = """\
* D-Flow FM version 1.2.100.140737 (Linux).
** INFO   : Reading network file
** INFO   : Opened boundary conditions
** DEBUG  : cell administration built
** INFO   : Computation finished at: 12:00:00, 01-06-2024
"""

FAILING = """\
* D-Flow FM version 1.2.100.140737 (Linux).
** INFO   : Reading network file
** WARNING: zeta boundary point 12 outside grid
** WARNING: zeta boundary point 13 outside grid
** ERROR  : update_s_explicit: water level below bed level at cell 4711
    continuation line with details that must not be counted
** FATAL  : simulation aborted
"""


class TestCounts:
    def test_clean_counts(self):
        report = parse_dia_text(CLEAN)
        assert (report.n_info, report.n_warnings, report.n_errors) == (3, 0, 0)
        assert report.n_debug == 1

    def test_failing_counts_fatal_as_error(self):
        report = parse_dia_text(FAILING)
        assert report.n_errors == 2  # ERROR + FATAL
        assert report.n_warnings == 2

    def test_untagged_continuation_lines_ignored(self):
        report = parse_dia_text(FAILING)
        assert all("continuation" not in e for e in report.errors)


class TestCompletionAndOk:
    def test_clean_is_finished_and_ok(self):
        report = parse_dia_text(CLEAN)
        assert report.finished and report.ok

    def test_failing_is_not_ok(self):
        report = parse_dia_text(FAILING)
        assert not report.finished and not report.ok

    def test_finished_but_with_errors_is_not_ok(self):
        text = CLEAN + "** ERROR  : late error\n"
        report = parse_dia_text(text)
        assert report.finished and not report.ok

    @pytest.mark.parametrize(
        "marker",
        ["Computation finished", "COMPUTATION FINISHED", "Simulation finished"],
    )
    def test_completion_markers(self, marker):
        assert parse_dia_text(f"** INFO : {marker}\n").finished

    def test_crash_without_error_line_is_not_ok(self):
        report = parse_dia_text("** INFO : Reading network file\n")
        assert not report.ok and report.n_errors == 0


class TestMessagesAndVersion:
    def test_error_messages_collected(self):
        report = parse_dia_text(FAILING)
        assert report.errors[0].startswith("update_s_explicit")
        assert report.warnings[0].startswith("zeta boundary point 12")

    def test_keep_truncates_messages_not_counts(self):
        text = "".join(f"** ERROR : e{i}\n" for i in range(20))
        report = parse_dia_text(text, keep=5)
        assert report.n_errors == 20
        assert len(report.errors) == 5

    def test_version_extracted(self):
        assert parse_dia_text(CLEAN).version == "1.2.100.140737"

    def test_version_absent_is_none(self):
        assert parse_dia_text("** INFO : hi\n").version is None

    def test_last_lines_nonempty(self):
        report = parse_dia_text(FAILING)
        assert report.last_lines[-1].startswith("** FATAL")


class TestFiles:
    def test_parse_dia_roundtrip(self, tmp_path):
        p = tmp_path / "FlowFM.dia"
        p.write_text(CLEAN)
        report = parse_dia(p)
        assert isinstance(report, DiaReport)
        assert report.path == p and report.ok

    def test_missing_file_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            parse_dia(tmp_path / "nope.dia")

    def test_find_dia_files_nested_sorted(self, tmp_path):
        (tmp_path / "output").mkdir()
        (tmp_path / "a.dia").write_text(CLEAN)
        (tmp_path / "output" / "b.dia").write_text(FAILING)
        found = find_dia_files(tmp_path)
        assert [f.name for f in found] == ["a.dia", "b.dia"]
