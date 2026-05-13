# CodePatentSkill

<p align="center">
  <img src="assets/codepatentskill-poster.png" alt="CodePatentSkill poster" width="100%">
</p>

**A local-first Code-to-Patent Disclosure Agent Skill for technology companies**  
Turn code repositories, algorithm modules, README/design documents, experiment logs, and previous invention disclosure samples into safe Chinese invention disclosure drafts, technical figure packages, Word documents, risk reports, and evidence maps.

[中文 README](README.md)

> Built for confidential R&D environments. Default offline. Auditable outputs. No scanned code execution. Designed for engineering teams, IP teams, patent engineers, and agent workflows that need to convert real project materials into internal invention disclosure packages.

## SEO Keywords

CodePatentSkill, Invention Disclosure Generator, Patent Disclosure Automation, Code to Patent, Code-to-Disclosure, Agent Skill for IP, Local-first Patent Drafting, Confidential R&D Documentation, Patentable Technical Point Extraction, Prior Art Query Planning, Patent Figure Generation, Style Distillation for Patent Drafts, Chinese Patent Disclosure, Codex Skill, Claude Code Skill, OpenCode Skill.

## What It Is

`CodePatentSkill` is a Python CLI and Agent Skill that reads local engineering materials and generates structured Chinese invention disclosure drafts. It is designed for confidential technology companies that cannot paste source code, customer data, unpublished benchmarks, or internal project details into cloud tools.

It can generate:

- Chinese invention disclosure Markdown
- Word `.docx`
- invention point summaries
- editable technical-disclosure diagrams
- figure captions and figure manifests
- source/evidence trace maps
- confidentiality risk reports
- sanitized prior-art query plans
- reviewer questions for inventors and IP teams
- local style-distillation reports from previous disclosure samples
- code-to-disclosure alignment reports

This project is not legal advice, not a patent filing agent, and not a substitute for a patent attorney. It produces internal invention disclosure drafts and risk reports only.

## Why It Exists

Technology companies often have strong engineering evidence but weak disclosure packaging:

- code is scattered across modules and plugins;
- invention points are hidden in implementation details;
- experiment logs contain unpublished metrics;
- engineers use inconsistent formulas and notation;
- patent attorneys need diagrams and structured technical context;
- cloud tools are risky for confidential repositories.

`CodePatentSkill` focuses on a practical, local-first workflow: scan, extract, redact, draft, diagram, review, and hand over.

## Key Features

### 1. Local-first confidentiality

- Offline mode is the default.
- No network calls in offline mode.
- No external LLM calls in offline mode.
- Scanned repository code is never executed.
- Hybrid mode only generates sanitized query plans.
- Online provider interfaces require explicit `--allow-external`.
- Audit logs do not store raw secrets.

The security layer detects and redacts:

- API keys and bearer tokens
- emails
- absolute paths
- dataset paths
- internal project names
- customer/company names
- exact unpublished benchmark values
- long source code blocks
- unpublished paper terms

### 2. Invention disclosure generation for technology companies

The generated Chinese disclosure draft follows a practical invention disclosure structure:

- technical title
- technical field
- background
- problems in existing technology
- invention purpose
- technical solution
- beneficial effects
- figure description
- detailed embodiments
- alternative embodiments
- suggested protection points
- keywords
- inventor follow-up questions
- confidentiality and redaction notes

For engineering domains such as robot calibration, surgical navigation, medical image registration, metal-ball fiducials, DRR/MPR rendering, implant visualization, and trajectory planning, the generator can include coordinate systems, homogeneous transforms, objective functions, error metrics, and step-by-step embodiments.

### 3. Style Distillation from previous disclosures

Many companies already have a body of invention disclosures written by colleagues or patent engineers. `CodePatentSkill` can locally distill writing style and notation from those samples.

```powershell
CodePatentSkill learn-style `
  --repo C:\secure_workspace\code_repo `
  --patent-dir C:\secure_samples\patent_drafts `
  --patent-dir "C:\secure_samples\older_disclosures" `
  --output outputs/style_distillation
```

This produces:

- `patent_code_alignment.md`
- `style_alignment.json`
- `style_profile.md`
- `style_profile.json`

The style-distillation workflow extracts:

- common disclosure structures
- title patterns
- coordinate-system naming conventions
- formula and matrix notation patterns
- S1/S2/S3 embodiment style
- figure-caption style
- common domain vocabulary
- mappings between previous disclosures and code modules

This is not cloud training and not model fine-tuning. It is local corpus profiling and heuristic style distillation.

### 4. Technical-disclosure diagram generation

The tool can generate editable figure packages:

- system architecture diagram
- algorithm flow diagram
- core module structure diagram
- optional data/input-output diagram
- Chinese figure captions
- `figure_manifest.json`
- `diagram_safety_report.md`

Baseline output is Mermaid `.mmd`. Optional local formats include `.svg`, `.png`, and `.dot`.

```powershell
CodePatentSkill diagrams `
  --repo . `
  --module src/algorithm.cpp `
  --style patent `
  --format mmd,svg,dot `
  --output outputs/diagrams
```

Figure style means:

- clean black-and-white module boxes, algorithm schematics, data-flow diagrams, or research-style mechanism figures
- descriptive technical labels, without patent part-number labels
- concise labels
- no raw source code
- no internal paths
- no customer names
- no exact unpublished metrics

### 5. Markdown and Word output

Markdown is the default output for review, Git tracking, and agent handoff. Word export is supported with `--docx` or `--word`.

```powershell
CodePatentSkill run `
  --repo . `
  --module src/algorithm.cpp `
  --mode offline `
  --version standard `
  --docx `
  --output outputs/disclosure
```

This project currently generates Markdown and Word only. It does not generate LaTeX or PDF disclosure files.

### 6. Agent-ready workflow

Use it as a local CLI or install it as an Agent Skill for:

- Codex
- Claude Code
- OpenCode
- other local-agent environments that can call scripts

It is suitable for multi-agent workflows:

- Agent A scans the repository and generates evidence maps.
- Agent B performs security checks and redaction.
- Agent C extracts patentable technical points.
- Agent D drafts the disclosure.
- Agent E generates diagrams and captions.
- Agent F reviews query plans before any external search.

All agents should operate on local artifacts instead of pasting source code into chat windows.

## Workflow

```text
Local repo / docs / logs / previous patent disclosures
        |
        v
Static scan and module extraction
        |
        v
Candidate invention extraction + style distillation + notation alignment
        |
        v
Secret detection and redaction
        |
        v
Chinese disclosure draft + diagrams + Word + risk report + query plan
```

## Installation

```powershell
python -m pip install -e ".[dev]"
```

Runtime dependencies are intentionally minimal and standard-library first. The `dev` extra is for local testing.

## Quick Start

Offline conservative draft:

```powershell
CodePatentSkill run --repo . --module src/entropy_model.py --mode offline --version conservative --output outputs/disclosure_offline
```

Offline standard draft:

```powershell
CodePatentSkill run --repo . --module src --mode offline --version standard --output outputs/disclosure_standard
```

Word export:

```powershell
CodePatentSkill run --repo . --module src/entropy_model.py --mode offline --version standard --docx --output outputs/disclosure_word
```

Hybrid mode, sanitized query plan only:

```powershell
CodePatentSkill run --repo . --module src/entropy_model.py --mode hybrid --version standard --redaction high --output outputs/disclosure_hybrid
```

Security check only:

```powershell
CodePatentSkill security-check --repo . --module src/entropy_model.py --output outputs/security
```

## CLI Commands

| Command | Purpose |
|---|---|
| `run` | Generate disclosure package |
| `scan` | Generate `scan_report.json` only |
| `security-check` | Generate risk report and redaction audit log |
| `query-plan` | Generate sanitized prior-art query plan |
| `diagrams` | Generate figure package only |
| `learn-style` | Distill writing style and notation from previous disclosures and matching code |

## Output Files

Typical `run` output:

- `invention_disclosure_standard.md`
- `invention_points.md`
- `secret_risk_report.md`
- `redaction_log.json`
- `source_trace_map.json`
- `reviewer_questions.md`
- `mermaid_flowchart.md`
- `figure_captions.md`
- `figure_manifest.json`
- `diagram_safety_report.md`
- `scan_report.json`
- `prior_art_query_plan.md` for hybrid/online/query-plan workflows
- `disclosure.docx` when `--docx` is used

Typical `learn-style` output:

- `patent_code_alignment.md`
- `style_alignment.json`
- `style_profile.md`
- `style_profile.json`

## Safety Modes

| Mode | Behavior |
|---|---|
| `offline` | Default. No network. No external LLM. |
| `hybrid` | Generates sanitized prior-art query plans only. No real search. |
| `online` | Provider interfaces only. Requires `--allow-external` and configured credentials. |

Provider interfaces:

- `mock`: deterministic local provider for tests
- `ollama`: local model interface
- `openai`: external provider interface, explicit approval required
- `anthropic`: external provider interface, explicit approval required

Tests do not call real external APIs.

## Agent Skill Installation

Codex:

```powershell
Copy-Item -Recurse skills\CodePatentSkill .agents\skills\CodePatentSkill
Copy-Item -Recurse skills\CodePatentSkill $HOME\.agents\skills\CodePatentSkill
```

Claude Code:

```powershell
Copy-Item -Recurse skills\CodePatentSkill .claude\skills\CodePatentSkill
Copy-Item -Recurse skills\CodePatentSkill $HOME\.claude\skills\CodePatentSkill
```

OpenCode:

```powershell
Copy-Item -Recurse skills\CodePatentSkill .opencode\skills\CodePatentSkill
Copy-Item -Recurse skills\CodePatentSkill .agents\skills\CodePatentSkill
```

After installation, agents should call the local `CodePatentSkill` command or `skills/CodePatentSkill/scripts/CodePatentSkill.py`.

## Ideal Users

- R&D-heavy technology companies
- AI and algorithm teams
- medical robotics and surgical navigation teams
- industrial software teams
- internal IP teams
- patent engineers and patent attorney assistants
- engineering teams preparing invention disclosure materials

## What It Does Not Do

- It does not replace patent attorneys.
- It does not provide legal advice.
- It does not generate formal patent claims as the primary output.
- It does not guarantee patentability or grant.
- It should not be used to send unreviewed confidential material to external services.

## Tests

```powershell
python -m pytest -q
python -m unittest discover -s tests
```

Tests must not require network access and must not call real OpenAI, Anthropic, Ollama, or search services.

## Recommended Project Name and GitHub Topics

Recommended display name:

**CodePatentSkill: Local-First Code-to-Patent Disclosure Skill**

Recommended GitHub topics:

`patent-disclosure`, `invention-disclosure`, `code-to-patent`, `agent-skill`, `local-first`, `confidential-ai`, `ip-management`, `prior-art-search`, `mermaid-diagrams`, `docx-export`, `style-distillation`, `technology-disclosure`, `chinese-patent`, `ai-agents`, `codex`, `claude-code`, `opencode`

## Project Packages and Memory Files

`CodePatentSkill run` now creates a fresh isolated project folder under the `--output` root for every disclosure package. This keeps different invention disclosure projects from overwriting each other. The output root stores `projects_index.json`, and each project folder contains:

- `project_memory.json`: structured memory for future agents or scripts.
- `project_memory.md`: Chinese project memory for engineers, IP managers, and agents.
- `project_edit_log.md`: the starting point for follow-up edits.
- the generated Markdown, Word document, figures, prompts, risk reports, and evidence maps.

List projects:

```powershell
CodePatentSkill projects --output outputs/disclosures
```

Read a project memory file:

```powershell
CodePatentSkill project-memory --project outputs/disclosures/<project_id>
```

## Figure Slots and Drawing Prompts

Generated disclosure drafts place the following directly under `## 8. 附图说明`:

- a Chinese figure-placement note explaining what kind of figure should be drawn,
- a detailed English image-generation prompt that users can copy into their drawing AI,
- editable Mermaid source for engineering/IP review.

The tool also writes `figure_prompts.md`, which collects all Chinese figure notes and English drawing prompts. Prompts require a technical-disclosure or research-figure style, Chinese labels, and explicit safety constraints against source code, paths, customer names, unpublished metrics, and other confidential details. The prompts avoid patent part-number labels because those are typically added later by patent counsel.

Figure prompts are not limited to system architecture diagrams. The prompt layer distinguishes system architecture, algorithm mechanism visualization, geometric/point-cloud/image-registration visualization, core module structure, and data-flow figures. For example, metal-ball image registration prompts ask for CT/CBCT slices, candidate fiducials, sphere fitting, point correspondences, coordinate frames, rigid transforms, and residual arrows; point-cloud registration prompts ask for source/target point sets, correspondence lines, before/after alignment, and residual vectors.
