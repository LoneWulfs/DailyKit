# tidy

> Organize a messy folder by file type — **dry-run by default**, with **one-command undo**.

<p align="center">
  <img src="assets/demo.svg" width="760" alt="tidy previewing a Downloads folder before organizing it">
</p>

Your Downloads folder is a landfill. `tidy` sorts it into clean category folders
(`Images/`, `Documents/`, `Videos/`…) in one command. Unlike most organizers,
it never surprises you:

- **It shows you first.** `tidy preview` prints exactly what would move. Nothing
  is touched until you say so.
- **It's reversible.** Changed your mind? `tidy undo` puts every file back
  exactly where it was and cleans up the folders it created.
- **It's careful.** It never overwrites a file (name clashes get a ` (1)`
  suffix), never touches your subfolders, and never deletes anything.

No dependencies. No network. No config required. Pure Python standard library.

## Install

Requires Python 3.9+. Zero dependencies.

Install straight from GitHub — this gives you a global `tidy` command:

```bash
pip install "git+https://github.com/LoneWulfs/DailyKit.git#subdirectory=tidy"
```

Or from a local clone:

```bash
pip install ./tidy          # from the repo root
```

Or run it without installing at all:

```bash
python -m tidy <command>
```

## Usage

```bash
# 1. See what would happen (safe, moves nothing)
tidy preview ~/Downloads

# 2. Do it (asks for confirmation)
tidy run ~/Downloads

# ...or skip the prompt
tidy run -y ~/Downloads

# 3. Undo the last run, completely
tidy undo
```

### More ways to organize

```bash
# Group by date modified instead of file type -> 2026/December/, 2025/July/ ...
tidy run --by date ~/Downloads

# Also pull files out of nested subfolders (not just the top level)
tidy run -r ~/Downloads

# Combine them
tidy preview --by date -r ~/Downloads
```

`--by date` sorts into `YYYY/Month` folders using each file's modified time.
`-r` / `--recursive` reaches into subfolders too — always `preview` it first,
and remember `tidy undo` reverses the whole thing if it's not what you wanted.

### Example

```
$ tidy preview ~/Downloads
Preview - nothing will be moved:

  Documents/  (3)
    invoice.pdf
    lease.docx
    notes.txt

  Images/  (2)
    screenshot.png
    vacation.jpg

  Installers/  (1)
    setup.exe

  6 file(s) across 3 folder(s).
```

## How it decides

Files are sorted by extension into these categories by default:

| Category | Examples |
|----------|----------|
| Images | jpg, png, gif, svg, webp, heic… |
| Documents | pdf, docx, txt, md, xlsx, csv… |
| Videos | mp4, mov, mkv, webm… |
| Audio | mp3, wav, flac, m4a… |
| Archives | zip, rar, 7z, tar.gz… |
| Code | py, js, ts, html, json, sh… |
| Installers | exe, msi, dmg, deb, apk… |
| Other | everything else |

**What it never touches:** subfolders, hidden files (names starting with `.`),
and its own internal files.

## Configuration (optional)

Generate a starter config you can edit:

```bash
tidy init          # writes to the standard location for your OS
```

Or drop a JSON file there yourself to change the categories or behaviour:

- **Windows:** `%APPDATA%\tidy\config.json`
- **macOS / Linux:** `~/.config/tidy/config.json`

```json
{
  "categories": {
    "Pictures": ["jpg", "jpeg", "png"],
    "PDFs": ["pdf"]
  },
  "other_category": "Misc",
  "skip_hidden": true
}
```

Set `"other_category": null` to leave unrecognized files where they are.

## How undo works

Each `tidy run` records the exact moves it made to a small journal (next to your
config). `tidy undo` reverses the most recent run — it's a stack, so you can undo
run after run. The journal is the only state `tidy` keeps.

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

[MIT](../LICENSE)
