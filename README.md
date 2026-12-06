# DailyKit

> Small, safe tools that make everyday computer chores easier.

DailyKit is a family of focused tools — mostly command-line, plus the odd web
app. Each one does **one ordinary task really well** — no bloat, no accounts, no telemetry, no network access
unless the tool explicitly needs it. **Every tool lives in its own repository**
so it can be installed, versioned, and starred on its own.

## The tools

### 🗂 [tidy](https://github.com/LoneWulfs/tidy)
Organize a messy folder (Downloads, Desktop…) by file **type** or **date** —
dry-run by default, with **one-command undo**.

<p align="center">
  <img src="https://raw.githubusercontent.com/LoneWulfs/tidy/main/assets/demo.svg" width="700" alt="tidy demo">
</p>

```bash
pip install "git+https://github.com/LoneWulfs/tidy.git"
```

### 💸 [subscan](https://github.com/LoneWulfs/subscan)
Find recurring charges and forgotten subscriptions in your bank/card CSV —
**entirely offline**. Nothing ever leaves your computer.

<p align="center">
  <img src="https://raw.githubusercontent.com/LoneWulfs/subscan/main/assets/demo.svg" width="700" alt="subscan demo">
</p>

```bash
pip install "git+https://github.com/LoneWulfs/subscan.git"
```

### 🏍 [RideFix](https://github.com/LoneWulfs/ridefix)
An **offline roadside troubleshooter** for common India bikes. Pick your bike and
a symptom → ranked likely causes, DIY checks, and when to see a mechanic. A web
app you **install to your phone** and use with no signal.

**▶ Open it:** https://lonewulfs.github.io/ridefix/ — then *Add to Home Screen*.

*More on the way.*

## Principles

Every DailyKit tool follows the same rules:

1. **Safe by default.** Nothing destructive without a preview or confirmation, and
   wherever possible, actions are reversible.
2. **Zero setup.** It works the moment you install it. Configuration is optional.
3. **No surprises.** No background processes, no data leaving your machine, no
   dependencies you didn't ask for.
4. **One job, done well.** Small scope, sharp execution.

## Contributing

Ideas for the next tool, or a bug in an existing one? Open an issue on the
relevant tool's repo. The bar for a new tool is simple: it solves a real,
everyday annoyance, and it respects the four principles above.

## License

Each tool is [MIT](https://opensource.org/license/mit) licensed, in its own repo.
