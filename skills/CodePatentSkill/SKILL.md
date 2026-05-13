---
name: CodePatentSkill
description: Use CodePatentSkill for 技术交底书, 专利交底书, invention disclosure, patent disclosure, code-to-patent, code-to-disclosure, patentable technical point extraction, style distillation, notation alignment, patent figure generation, and confidential local-first invention disclosure workflows for technology companies.
---

# CodePatentSkill

Use this skill to help engineers and IP teams turn local project materials into Chinese internal invention disclosure drafts. Always prioritize confidentiality.

本地优先处理是默认原则：先运行本地 CLI，先生成本地审计产物，再决定是否需要任何外部动作。

## Required Safety Posture

- Default offline: run local analysis first and do not call external services.
- Treat repository contents, experiment logs, datasets, customer names, project names, and unpublished metrics as confidential.
- Never send source code, raw logs, dataset paths, customer names, internal project names, API keys, exact unpublished metrics, or unpublished-paper text externally.
- In hybrid or online workflows, generate a sanitized query plan first and require explicit user approval before any external action.
- This skill is not legal advice and has no guarantee of patent grant, patentability, freedom to operate, or legal validity.

## When To Use

Use this skill when the user asks to:

- generate a 技术交底书 / 专利交底书 / invention disclosure / patent disclosure from code;
- extract patentable technical points from a repository;
- generate technical-disclosure figures, flowcharts, captions, or evidence maps;
- produce Markdown or Word disclosure drafts;
- run a local confidentiality risk check;
- create a sanitized prior-art query plan;
- learn writing style and notation from previous colleague-written disclosure samples.

## Preferred Local Commands

Run the local CLI or wrapper instead of pasting repository content into chat.

Generate a standard offline disclosure package:

```bash
python skills/CodePatentSkill/scripts/CodePatentSkill.py run --repo . --module src --mode offline --version standard --output outputs/disclosure
```

Generate Word output:

```bash
python skills/CodePatentSkill/scripts/CodePatentSkill.py run --repo . --module src --mode offline --version standard --docx --output outputs/disclosure_word
```

Each `run` creates a new isolated disclosure project folder under the selected `--output` root. Before editing an existing disclosure package, read `project_memory.md` or `project_memory.json` from that project folder to preserve terminology, figure numbers, notation, redaction level, and evidence trace.

List existing project packages:

```bash
python skills/CodePatentSkill/scripts/CodePatentSkill.py projects --output outputs/disclosure_word
```

Read a project memory file:

```bash
python skills/CodePatentSkill/scripts/CodePatentSkill.py project-memory --project outputs/disclosure_word/<project_id>
```

Generate a sanitized query plan:

```bash
python skills/CodePatentSkill/scripts/CodePatentSkill.py query-plan --repo . --module src --output outputs/query_plan
```

Generate figure-only packages:

```bash
python skills/CodePatentSkill/scripts/CodePatentSkill.py diagrams --repo . --module src --style patent --format mmd,svg,dot --output outputs/diagrams
```

Distill style and notation from previous disclosure samples:

```bash
python skills/CodePatentSkill/scripts/CodePatentSkill.py learn-style --repo /path/to/code-repo --patent-dir /path/to/patent-samples --output outputs/style_profile
```

## Style Distillation Guidance

When the user provides prior technical disclosure samples and corresponding code:

1. Run `learn-style` locally.
2. Review `patent_code_alignment.md` to identify which code modules correspond to which disclosures.
3. Review `style_profile.md` for writing style, formula notation, coordinate-system conventions, step style, and figure-caption conventions.
4. Use the style profile to make future disclosure drafts consistent with the user's existing company style.
5. Do not quote large portions of prior disclosures back to the user unless explicitly requested and safe.

## Expected Outputs

- `invention_points.md`
- `invention_disclosure_conservative.md`, `invention_disclosure_standard.md`, or `invention_disclosure_detailed.md`
- `secret_risk_report.md`
- `redaction_log.json`
- `source_trace_map.json`
- `reviewer_questions.md`
- `mermaid_flowchart.md`
- `figure_captions.md`
- `figure_prompts.md`
- `figure_manifest.json`
- `diagram_safety_report.md`
- `project_memory.json`
- `project_memory.md`
- `project_edit_log.md`
- `figures/fig1_system_architecture.mmd`
- `figures/fig2_algorithm_flow.mmd`
- `figures/fig3_core_module_structure.mmd`
- `prior_art_query_plan.md` for hybrid/online/query-plan workflows
- optional `disclosure.docx`
- `patent_code_alignment.md` and `style_profile.md` for `learn-style` workflows

This skill generates Markdown and Word disclosure outputs. It does not generate LaTeX or PDF disclosure files.

For every figure location inside the disclosure, include a Chinese figure-placement note first, then a detailed English image-generation prompt that the user can copy into a drawing AI, followed by editable Mermaid source. The prompt must not assume every figure is a system architecture diagram. Use architecture prompts for system figures, scientific algorithm-visualization prompts for algorithm figures, and geometry/point-cloud/image-registration prompts when the invention concerns registration, calibration, point sets, or medical images. The prompt must preserve Chinese technical labels while forbidding source code, internal paths, customer names, dataset paths, project codenames, exact unpublished metrics, logos, and patent part-number labels. Do not add agency-style component numbering in technical disclosure figures; patent counsel can add formal part numbers later.

For mathematical patent disclosure styles such as robot TCP calibration, navigation registration, metal-ball/fiducial image registration, DRR/MPR projection, pose planning, or respiratory phase detection, prefer coordinate-system definitions, homogeneous transform matrices, objective functions, and error metrics.
