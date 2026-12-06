"""Configuration: category rules and user overrides.

tidy ships with sensible defaults and works with zero setup. Power users can
drop a JSON file at ~/.config/tidy/config.json (or %APPDATA%\\tidy\\config.json
on Windows) to customize categories, or skip configuration entirely.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

# Extension -> category. Keys are lowercase, without the leading dot.
DEFAULT_CATEGORIES: dict[str, list[str]] = {
    "Images": [
        "jpg", "jpeg", "png", "gif", "bmp", "svg", "webp",
        "heic", "heif", "tiff", "tif", "ico", "raw",
    ],
    "Documents": [
        "pdf", "doc", "docx", "txt", "rtf", "odt", "md", "tex",
        "xls", "xlsx", "ods", "csv", "ppt", "pptx", "odp", "epub",
    ],
    "Videos": [
        "mp4", "mov", "avi", "mkv", "webm", "flv", "wmv", "m4v", "mpeg", "mpg",
    ],
    "Audio": [
        "mp3", "wav", "flac", "aac", "ogg", "m4a", "wma", "opus", "aiff",
    ],
    "Archives": [
        "zip", "rar", "7z", "tar", "gz", "bz2", "xz", "tgz", "zst",
    ],
    "Code": [
        "py", "js", "ts", "tsx", "jsx", "java", "c", "cpp", "h", "hpp",
        "cs", "go", "rs", "rb", "php", "html", "css", "scss", "json",
        "yaml", "yml", "toml", "sh", "ps1", "sql", "ipynb",
    ],
    "Installers": [
        "exe", "msi", "dmg", "deb", "rpm", "appimage", "pkg", "apk",
    ],
}

# Files landing in none of the above go here. Set to None in config to leave
# unmatched files untouched.
DEFAULT_OTHER_CATEGORY = "Other"

# Files whose names start with these are never touched.
INTERNAL_PREFIXES = (".tidy",)


def _config_path() -> Path:
    """Return the platform-appropriate config file location."""
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return base / "tidy" / "config.json"
    base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "tidy" / "config.json"


def config_path() -> Path:
    """Public accessor for the default config file location."""
    return _config_path()


def default_config_dict() -> dict:
    """The default configuration as a plain dict, ready to serialize."""
    return {
        "categories": DEFAULT_CATEGORIES,
        "other_category": DEFAULT_OTHER_CATEGORY,
        "skip_hidden": True,
    }


class Config:
    """Resolved configuration used by the organizer."""

    def __init__(
        self,
        categories: dict[str, list[str]] | None = None,
        other_category: str | None = DEFAULT_OTHER_CATEGORY,
        skip_hidden: bool = True,
    ) -> None:
        self.categories = categories or DEFAULT_CATEGORIES
        self.other_category = other_category
        self.skip_hidden = skip_hidden
        # Build a fast extension -> category lookup.
        self._ext_map: dict[str, str] = {}
        for category, exts in self.categories.items():
            for ext in exts:
                self._ext_map[ext.lower().lstrip(".")] = category

    def category_for(self, filename: str) -> str | None:
        """Return the destination category for a filename, or None to skip."""
        ext = Path(filename).suffix.lower().lstrip(".")
        if ext and ext in self._ext_map:
            return self._ext_map[ext]
        return self.other_category

    @classmethod
    def load(cls, path: Path | None = None) -> "Config":
        """Load config from disk, falling back to defaults when absent."""
        path = path or _config_path()
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise ValueError(f"Could not read config at {path}: {exc}") from exc

        categories = data.get("categories") or DEFAULT_CATEGORIES
        other = data.get("other_category", DEFAULT_OTHER_CATEGORY)
        skip_hidden = data.get("skip_hidden", True)
        return cls(categories=categories, other_category=other, skip_hidden=skip_hidden)
