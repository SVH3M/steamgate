# Steam Gate

A gatekeeper for Steam (or any app you choose). Launching a gated app locks it
until you complete a productive challenge — generated math, a logic puzzle, or
a real LeetCode problem verified against your account. XP, streaks and stats
persist locally in SQLite.

## Requirements

- Windows 10/11
- Python 3.9+ from https://python.org (check **"Add python.exe to PATH"**)
- One dependency: `pywebview` (installed by `install.bat`)

## Install

1. Copy the `SteamGate` folder somewhere permanent, e.g. `C:\SteamGate`.
2. Double-click `install.bat` — installs `pywebview`, adds the app to startup,
   and launches it.
3. Open Steam. It gets blocked, the gate window appears, solve to unlock.
4. In **Settings**, add your LeetCode username (public profile required) so
   LeetCode challenges auto-verify.

## How each piece works

**Challenge mix** — weighted random: Math 70% / LeetCode 20% / Logic 10% by
default, editable in Settings.

**Math & logic** — generated fresh every time (arithmetic, algebra, geometry,
calculus, linear algebra; sequences, rate and counting puzzles). Typed answers
only, fractions like `17/6` accepted. XP: math 20/40/70, logic 30/50/90 by
difficulty.

**LeetCode** — a random problem matching your difficulty/topic filters is
picked via LeetCode's public GraphQL API and opened in your browser. The app
polls your public profile's recent Accepted submissions and unlocks only when
it sees an Accepted submission of *that* problem *after* you opened it.
XP: 80/150/300 by difficulty.

*Documented limitation:* if LeetCode's API is unreachable or your profile is
private, the app falls back to a bundled problem list and manual verification
(paste your accepted-submission URL — honor system).

**One more problem** — after unlocking, an optional bonus problem is offered
for +40 XP. Never required.

**Sessions** — solving unlocks and launches the blocked app. The gate re-arms
after the app has been closed for 30 seconds (`exit_grace_seconds` in the DB
settings).

**Data** — stored at `%APPDATA%\SteamGate\gate.db`. Delete it to reset all
progress and settings.

## Previewing the UI

Open `web\index.html` in any browser — the full interface runs with a mock
backend (marked with a banner). Process blocking, Steam launching and LeetCode
verification only work in the installed app.

## Packaged .exe

`dist\SteamGate.exe` is a standalone build (no Python needed to run it) with
shortcuts on the Desktop and in the Startup folder. Closing the gate window
hides it instead of exiting, so the gate stays armed — the window reappears
when a gated app is intercepted. Rebuild after code changes with:

    python -m pip install pyinstaller pywebview
    python -m PyInstaller --noconfirm --noconsole --onefile --name SteamGate --icon steamgate.ico --add-data "web;web" main.py

## Pause / uninstall

- Pause: Task Manager → end the `SteamGate.exe` task (or `pythonw.exe` if
  running from source).
- Uninstall: `Win+R` → `shell:startup` → delete `SteamGate.lnk`, end the task,
  delete the folder and the Desktop shortcut. Optionally delete
  `%APPDATA%\SteamGate`.

## Honest caveat

This is friction, not security — you can always kill the process. That
deliberate act is the pause the tool is designed to create.

## Architecture (for extending)

    main.py          window + JS API bridge + watchdog thread
    db.py            SQLite: settings, solves, XP, streak/stat queries
    challenges.py    math + logic generators, XP table, answer checking
    leetcode_api.py  problem picker + Accepted-submission verification
    procwatch.py     process detect/kill/launch, startup shortcut
    web/index.html   entire UI (works standalone in a browser via mock API)

New challenge types: add a generator to `challenges.py`, a weight entry in
settings, and a panel in the UI if it needs custom input.
