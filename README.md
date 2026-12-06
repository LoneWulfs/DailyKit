# DailyKit

> Small, safe tools that make everyday computer chores easier.

<p align="center">
  <img src="tidy/assets/demo.svg" width="760" alt="tidy — a safe, undoable folder organizer, shown previewing a Downloads folder">
</p>

DailyKit is a growing collection of focused utilities. Each one does **one
ordinary task really well** — no bloat, no accounts, no telemetry, no network
access unless a tool explicitly needs it. If you can describe the annoyance in a
sentence, there should be a DailyKit tool that fixes it in one command.

## Tools

| Tool | What it does | Status |
|------|--------------|--------|
| [`tidy`](./tidy) | Organize a messy folder (Downloads, Desktop…) by type or date. Dry-run by default, with one-command undo. | ✅ v0.2 |
| [`subscan`](./subscan) | Find recurring charges and forgotten subscriptions in your bank/card CSV — totally offline. | ✅ v0.1 |

*More on the way. Suggestions and contributions welcome — see below.*

## Install

Each tool installs on its own with `pip` and gives you a global command. No
dependencies, Python 3.9+. Install straight from GitHub:

```bash
pip install "git+https://github.com/LoneWulfs/DailyKit.git#subdirectory=tidy"
pip install "git+https://github.com/LoneWulfs/DailyKit.git#subdirectory=subscan"
```

Then run `tidy` or `subscan` from anywhere. (Prefer not to install? Each tool
also runs with `python -m tidy` / `python -m subscan` from a clone.)

## Principles

Every DailyKit tool follows the same rules:

1. **Safe by default.** Nothing destructive happens without a preview or a
   confirmation, and wherever possible, actions are reversible.
2. **Zero setup.** It works the moment you install it. Configuration is optional.
3. **No surprises.** No background processes, no data leaving your machine,
   no dependencies you didn't ask for.
4. **One job, done well.** Small scope, sharp execution.

## tidy — the first tool

**What it does:** your Downloads (or Desktop, or any folder) turns into a
landfill of mixed files. `tidy` sorts them into clean category folders —
`Images/`, `Documents/`, `Videos/`, `Audio/`, `Archives/`, `Code/`,
`Installers/` — in one command.

**Why it's different:** it never surprises you.

- **Shows you first** — `tidy preview` prints exactly what would move. Nothing is touched.
- **Fully reversible** — `tidy undo` puts every file back and removes the folders it made.
- **Careful** — never overwrites (name clashes get a ` (1)` suffix), never touches your subfolders, never deletes.

**How to use:**

```bash
cd tidy

python -m tidy preview ~/Downloads   # 1. see what would happen (safe)
python -m tidy run ~/Downloads       # 2. do it (asks to confirm)
python -m tidy undo                  # 3. changed your mind? undo it all
```

Also: `--by date` (sort into `2026/December/` folders), `-r` (reach into
subfolders), and `tidy init` (make a custom config).

Full docs: **[tidy/README.md](./tidy/README.md)**.

## Contributing

Ideas for the next tool? Found a bug? Open an issue. The bar for a new tool is
simple: it solves a real, everyday annoyance, and it respects the four
principles above.

## License

[MIT](./LICENSE) — free to use, modify, and share.
