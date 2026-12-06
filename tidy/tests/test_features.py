"""Tests for v0.2 features: by-date mode, recursive, and `tidy init`."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tidy.cli import main
from tidy.config import Config
from tidy.journal import Journal
from tidy.organizer import apply, plan, undo


def _touch(folder: Path, name: str, content: str = "x") -> Path:
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _set_mtime(path: Path, year: int, month: int, day: int) -> None:
    ts = datetime(year, month, day, 12, 0, 0).timestamp()
    os.utime(path, (ts, ts))


# --- by-date mode --------------------------------------------------------

def test_by_date_uses_modified_time(tmp_path: Path) -> None:
    f = _touch(tmp_path, "a.jpg")
    _set_mtime(f, 2021, 3, 15)
    moves = plan(tmp_path, Config(), by="date")
    assert len(moves) == 1
    assert moves[0].category == "2021/March"
    assert moves[0].dst == tmp_path / "2021" / "March" / "a.jpg"


def test_unknown_mode_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        plan(tmp_path, Config(), by="colour")


def test_by_date_undo_removes_nested_empty_dirs(tmp_path: Path) -> None:
    journal = Journal(path=tmp_path / "j.json")
    f = _touch(tmp_path, "a.jpg")
    _set_mtime(f, 2020, 1, 2)
    apply(plan(tmp_path, Config(), by="date"), journal, tmp_path)
    assert (tmp_path / "2020" / "January" / "a.jpg").exists()

    undo(journal.peek())
    assert (tmp_path / "a.jpg").exists()
    assert not (tmp_path / "2020").exists()  # both January and 2020 removed


# --- recursive -----------------------------------------------------------

def test_non_recursive_ignores_subfolders(tmp_path: Path) -> None:
    _touch(tmp_path / "sub", "deep.png")
    assert plan(tmp_path, Config()) == []


def test_recursive_pulls_files_from_subfolders(tmp_path: Path) -> None:
    _touch(tmp_path / "sub" / "nested", "deep.png")
    _touch(tmp_path, "top.png")
    moves = plan(tmp_path, Config(), recursive=True)
    assert sorted(m.src.name for m in moves) == ["deep.png", "top.png"]
    assert all(m.dst.parent == tmp_path / "Images" for m in moves)


def test_recursive_is_idempotent(tmp_path: Path) -> None:
    config = Config()
    _touch(tmp_path / "sub", "a.jpg")
    apply(plan(tmp_path, config, recursive=True), None, tmp_path)
    # Already sorted into Images/; a second recursive pass finds nothing.
    assert plan(tmp_path, config, recursive=True) == []


# --- tidy init -----------------------------------------------------------

def test_init_writes_config_and_respects_force(tmp_path: Path) -> None:
    cfg = tmp_path / "config.json"

    assert main(["init", "--path", str(cfg)]) == 0
    assert cfg.exists()
    data = json.loads(cfg.read_text(encoding="utf-8"))
    assert "categories" in data and "Images" in data["categories"]

    # Second run without --force refuses to clobber.
    assert main(["init", "--path", str(cfg)]) == 1
    # With --force it overwrites.
    assert main(["init", "--path", str(cfg), "--force"]) == 0
