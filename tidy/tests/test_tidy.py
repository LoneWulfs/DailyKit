"""Tests for tidy: planning, applying, collisions, and undo."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tidy.config import Config
from tidy.journal import Journal
from tidy.organizer import apply, plan, undo


def _touch(folder: Path, name: str, content: str = "x") -> Path:
    path = folder / name
    path.write_text(content, encoding="utf-8")
    return path


def test_plan_categorizes_by_extension(tmp_path: Path) -> None:
    _touch(tmp_path, "photo.jpg")
    _touch(tmp_path, "report.pdf")
    _touch(tmp_path, "song.mp3")

    moves = plan(tmp_path, Config())
    by_name = {m.src.name: m.category for m in moves}

    assert by_name == {
        "photo.jpg": "Images",
        "report.pdf": "Documents",
        "song.mp3": "Audio",
    }


def test_unknown_extension_goes_to_other(tmp_path: Path) -> None:
    _touch(tmp_path, "mystery.xyz")
    moves = plan(tmp_path, Config())
    assert len(moves) == 1
    assert moves[0].category == "Other"


def test_other_category_can_be_disabled(tmp_path: Path) -> None:
    _touch(tmp_path, "mystery.xyz")
    moves = plan(tmp_path, Config(other_category=None))
    assert moves == []


def test_subfolders_and_hidden_files_are_left_alone(tmp_path: Path) -> None:
    (tmp_path / "subdir").mkdir()
    _touch(tmp_path, ".hidden.jpg")
    _touch(tmp_path, "visible.jpg")

    moves = plan(tmp_path, Config())
    assert [m.src.name for m in moves] == ["visible.jpg"]


def test_already_sorted_files_are_skipped(tmp_path: Path) -> None:
    config = Config()
    _touch(tmp_path, "a.jpg")
    # First pass moves it into Images/.
    apply(plan(tmp_path, config), None, tmp_path)
    # Second pass should find nothing to do.
    assert plan(tmp_path, config) == []


def test_name_collision_gets_suffixed(tmp_path: Path) -> None:
    config = Config()
    images = tmp_path / "Images"
    images.mkdir()
    _touch(images, "a.jpg", "existing")
    _touch(tmp_path, "a.jpg", "new")

    moves = plan(tmp_path, config)
    assert len(moves) == 1
    assert moves[0].dst.name == "a (1).jpg"

    apply(moves, None, tmp_path)
    assert (images / "a.jpg").read_text(encoding="utf-8") == "existing"
    assert (images / "a (1).jpg").read_text(encoding="utf-8") == "new"


def test_apply_then_undo_restores_everything(tmp_path: Path) -> None:
    config = Config()
    journal = Journal(path=tmp_path / "journal.json")
    _touch(tmp_path, "photo.jpg", "pic")
    _touch(tmp_path, "notes.txt", "notes")

    apply(plan(tmp_path, config), journal, tmp_path)
    assert not (tmp_path / "photo.jpg").exists()
    assert (tmp_path / "Images" / "photo.jpg").exists()

    run = journal.peek()
    assert run is not None
    undo(run)
    journal.pop()

    assert (tmp_path / "photo.jpg").read_text(encoding="utf-8") == "pic"
    assert (tmp_path / "notes.txt").read_text(encoding="utf-8") == "notes"
    # Emptied category folders are cleaned up.
    assert not (tmp_path / "Images").exists()


def test_journal_is_a_lifo_stack(tmp_path: Path) -> None:
    journal = Journal(path=tmp_path / "journal.json")
    journal.record("/a", [("/a/1", "/a/x/1")])
    journal.record("/b", [("/b/2", "/b/y/2")])

    assert journal.peek()["folder"] == "/b"
    assert journal.pop()["folder"] == "/b"
    assert journal.pop()["folder"] == "/a"
    assert journal.pop() is None


def test_plan_rejects_non_directory(tmp_path: Path) -> None:
    f = _touch(tmp_path, "file.txt")
    with pytest.raises(NotADirectoryError):
        plan(f, Config())
