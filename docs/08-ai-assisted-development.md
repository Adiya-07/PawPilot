# 8. AI-assisted development record (Claude)
**Tool:** Claude (Anthropic) in chat with code execution/file creation. **Workflow:** one detailed brief (requirements,
constraints, deadline) -> Claude generated the project files in the sandbox, ran the tests, inspected generated sprites
and a UI screenshot, and fixed failures -> packaged the ZIP.

| Stage | What Claude produced | Human responsibility |
|---|---|---|
| Design | Harness architecture, policy rules, escalation ladder | Review safety rules; decide protected-app list |
| Code | All modules, procedural sprites, batch scripts | Read the code; run on Windows |
| Tests | 62 automated tests | Run manual checklist M1-M9 |
| Docs | These SDLC documents | Fill in real manual-test results and dates |

**Defects found by running tests during generation (examples):** a shell-specific directory-creation bug (brace expansion
under `sh`) caught immediately; two test-code bugs in the UI smoke tests (a function bound as a method; animation override
timer) found by failing tests and fixed - the application code itself passed.
**Reflection to complete yourself:** what you asked, what you changed, what you rejected, what you verified on Windows.
Keep your actual prompts/transcript link as evidence. Do not claim the Windows-only features were tested unless you ran M1-M9.
