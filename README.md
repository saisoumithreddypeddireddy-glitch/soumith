# AstraOS

**The Linux of AI.** An open-source, local-first AI operating system - not
another chatbot, not another app. A kernel that plans, remembers, and
coordinates specialized AI skills to control your computer, with your
permission, to get things done.

No subscriptions. No vendor lock-in. Open source. Local first.

## Why

Computers haven't fundamentally changed in 40 years. We still open
applications manually, search for files, and switch between browsers,
terminals, IDEs, and documents by hand. AI today is trapped inside chat
windows. AstraOS's bet is that AI shouldn't be another application - it
should be the operating system itself: one interface that understands a
goal and orchestrates the tools needed to reach it, instead of you doing
the orchestrating.

## Status

Early. This repo currently has a working **kernel core**: an async event
bus, a priority task queue with retries, a permission/audit security layer,
short- and long-term memory, a skill registry, and a small rule-based
planner - wired together end to end with three example skills (`echo`,
`file_search`, `shell`) and a CLI. See [ARCHITECTURE.md](ARCHITECTURE.md)
for how the pieces fit together and what's not built yet, and
[CONTRIBUTING.md](CONTRIBUTING.md) for where to help.

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest        # run the test suite
astra         # start the REPL
```

```
astra> echo hello
[echo a message] -> hello
astra> search files *.py in .
[search for files] -> ['./astraos/kernel.py', ...]
astra> run ls -la
[astra] allow shell.run (HIGH)? [y/N] y
[run a shell command] -> {'exit_code': 0, 'stdout': '...', 'stderr': ''}
```

Every skill declares a risk level; `shell` is HIGH risk, so the CLI asks for
confirmation before running it. Low/medium risk skills run without a prompt.

## Philosophy

Not one AI. An ecosystem.

```
             USER
               |
     Voice / Chat / Vision
               |
        ASTRA KERNEL
               |
 ───────────────────────────────
 Planner · Memory · Security
 Task Queue · Event Bus · Skills
 ───────────────────────────────
               |
   Research · Browser · Desktop
   Coding · Vision · Voice
   Files · Cloud · Terminal
   Git · Documents · Media
```

The kernel decides. Everything else is a replaceable skill.

## Vision

Imagine saying:

> "Build my startup."

Instead of answering in a chat window, AstraOS researches competitors,
creates branding, builds the website, writes the backend, creates a
database, deploys it, writes documentation, commits to Git, generates
marketing posts, drafts investor slides, and schedules meetings - one goal,
many coordinated skills.

## What's implemented today

- 🧠 **Kernel** - `AstraKernel` wires planning, memory, security, and the
  task queue into a single `submit_goal()` call.
- 🔌 **Skill system** - capabilities are `Skill` subclasses with a name,
  description, and risk level; adding one means registering it, not
  modifying the kernel.
- 🛡️ **Security layer** - every skill call passes through
  `PermissionManager`: policy lookup → confirmation → audit log. Nothing
  executes without authorization.
- 🗓️ **Task queue** - priority ordering, retries with backoff, cancellation,
  progress tracking, on asyncio.
- 📡 **Event bus** - glob-topic pub/sub so modules stay loosely coupled
  (`goal.received`, `skill.<name>.finished`, ...).
- 💾 **Memory** - short-term rolling context plus SQLite-backed long-term
  memory tagged by kind (episodic, preference, project, ...).
- 🗺️ **Planner** - rule-based by default (zero network calls required); a
  `reasoner` callback slot for plugging in any local or hosted LLM.

## Roadmap (skills to build on top of the kernel)

- 🌍 Research engine (multi-source reading, citations, PDF/table extraction)
- 🌐 Browser control (login, forms, scraping, multi-tab reasoning)
- 👨‍💻 Developer mode (write/fix/test code, PRs, deploys)
- 📂 Deeper file system skills (organize, dedupe, summarize folders)
- 👀 Vision (screen understanding, OCR, diagrams, charts)
- 🎙 Voice (wake word, real conversation, multi-language)
- 📄 Document generation (Word/Excel/PowerPoint/PDF)
- 🎨 Creative generation (image/video/audio/music/logos/UI)
- 📅 Productivity (calendar, tasks, notes, email)
- 🤖 Automation (workflow builder, scheduled/conditional actions)
- 🖥️ Hardware-adaptive local model manager (small laptop → large workstation)
- 🔌 Plugin marketplace (Blender, Figma, VS Code, Notion, Obsidian, ...)

Every item above is meant to be a `Skill` plugged into the existing kernel,
not a rewrite of it.

## License

Apache License 2.0 - see [LICENSE](LICENSE).
