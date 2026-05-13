# Development Notes for CodePatentSkill

This repository contains a Python 3.10+ local-first CLI and Agent Skill for generating Chinese internal invention disclosure drafts.

## Engineering Rules

- Keep runtime dependencies minimal and standard-library first.
- Prefer targeted changes over broad rewrites.
- Treat scanned repositories and generated artifacts as confidential.
- Do not log raw secrets, raw API keys, full absolute paths, customer names, or exact unpublished benchmark values.
- Default patent-disclosure workflows to `offline` mode.
- `hybrid` mode may generate sanitized query plans only; it must not perform web search.
- `online` providers must require explicit `--allow-external` and configured credentials before any external call.
- Never add network calls to tests.
- Tests must use fake secrets only.
- Do not execute code from scanned repositories; parse and read files only.
- Disclosure exports are Markdown by default; Word export is supported with `--docx` / `--word`.
- `run` creates an isolated project folder under the chosen output root; preserve `project_memory.json`, `project_memory.md`, and `project_edit_log.md` when making follow-up edits.
- Figure sections should include Chinese placement notes, detailed English drawing prompts, and editable Mermaid sources without leaking secrets.

## Test Commands

```powershell
C:\Users\28396\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pip install -e ".[dev]"
C:\Users\28396\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest -q
C:\Users\28396\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m unittest discover -s tests
```

## Useful Smoke Commands

```powershell
CodePatentSkill --help
CodePatentSkill run --repo examples/sample_project --module src/entropy_model.py --mode offline --version conservative --output outputs/fix_audit_offline
CodePatentSkill run --repo examples/sample_project --module src/entropy_model.py --mode hybrid --version standard --redaction high --output outputs/fix_audit_hybrid
CodePatentSkill query-plan --repo examples/sample_project --module src/entropy_model.py --output outputs/fix_audit_query_plan
```
