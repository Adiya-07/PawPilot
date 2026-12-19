# 1. Planning
**Problem.** Students lose focus to social media and games. Reminder apps are easy to ignore; hard blockers are
frustrating and risky (lost work). **Idea.** A characterful desktop agent (sarcastic golden retriever) that observes,
decides and acts proportionally, with hard safety limits.

**Scope (in).** Animated pet, focus timer, app/site allow/block lists, foreground monitoring, graceful closing,
distraction counter, emergency stop, offline + optional-LLM personality, settings UI, JSON storage.
**Out.** Cloud accounts, mobile, per-site browser extensions, forced termination, analytics upload.

**Process.** Iterative/agile in short slices: (1) harness + agent core with tests, (2) assets, (3) UI, (4) packaging + docs.
**Risks.** Closing user work (mitigated by policy engine), Windows-only APIs untestable in CI (mitigated by backend
abstraction + fakes + manual checklist), paid-API dependence (mitigated by offline fallback), 3-hour deadline (small core first).
**Tools.** Python 3.10+, PySide6, pywin32, psutil, unittest, Claude for AI-assisted development.
**Deliverables.** Source, tests, SDLC docs, `PawPilot.zip`.
