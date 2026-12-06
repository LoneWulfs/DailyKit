# DailyKit

> Small, safe tools that make everyday computer chores easier.

DailyKit is a growing collection of focused utilities. Each one does **one
ordinary task really well** — no bloat, no accounts, no telemetry, no network
access unless a tool explicitly needs it. If you can describe the annoyance in a
sentence, there should be a DailyKit tool that fixes it in one command.

## Tools

| Tool | What it does | Status |
|------|--------------|--------|
| [`tidy`](./tidy) | Organize a messy folder (Downloads, Desktop…) by file type. Dry-run by default, with one-command undo. | ✅ v0.1 |

*More on the way. Suggestions and contributions welcome — see below.*

## Principles

Every DailyKit tool follows the same rules:

1. **Safe by default.** Nothing destructive happens without a preview or a
   confirmation, and wherever possible, actions are reversible.
2. **Zero setup.** It works the moment you install it. Configuration is optional.
3. **No surprises.** No background processes, no data leaving your machine,
   no dependencies you didn't ask for.
4. **One job, done well.** Small scope, sharp execution.

## Quick start

Each tool lives in its own folder with its own README. For the first one:

```bash
cd tidy
python -m tidy preview ~/Downloads
```

## Contributing

Ideas for the next tool? Found a bug? Open an issue. The bar for a new tool is
simple: it solves a real, everyday annoyance, and it respects the four
principles above.

## License

[MIT](./LICENSE) — free to use, modify, and share.
