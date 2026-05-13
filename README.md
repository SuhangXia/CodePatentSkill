# CodePatentSkill

<p align="center">
  <img src="assets/codepatentskill-poster.png" alt="CodePatentSkill 海报" width="100%">
</p>

**面向科技公司的本地优先 Code-to-Patent 技术交底书 Agent Skill**  
把代码仓库、算法模块、README/设计文档、实验日志和历史交底书样本，安全地转化为中文发明技术交底书、附图包、风险报告和证据映射。

[English README](README.en.md)

> 默认离线、本地处理、可审计输出。适合 AI、医疗机器人、工业软件、算法平台、硬件设备、研发型企业和知识产权团队，把工程材料转化为可交给内部 IP 委员会或专利代理人的技术交底草稿。

## SEO 关键词

CodePatentSkill、技术交底书生成器、专利交底书、代码生成专利交底、Code to Patent Disclosure、Invention Disclosure Agent Skill、Patent Disclosure Automation、AI Agent Skill for IP、Local-first Patent Drafting、Confidential R&D Documentation、科技公司知识产权、算法发明点提取、专利附图生成、专利写作风格蒸馏。

## 这是什么

`CodePatentSkill` 是一个 Python CLI + Agent Skill。它读取本地仓库和本地文档，不执行被扫描代码，不默认联网，自动生成：

- 中文技术交底书 Markdown
- Word `.docx`
- 发明点清单
- 技术交底书附图包
- 图注和附图 manifest
- 源码/证据映射
- 保密风险报告
- 脱敏查新检索计划
- 历史交底书样本与代码算法的一一对应报告
- 写作风格与符号 notation 蒸馏画像

它不是法律服务，不是正式专利申请工具，也不能替代专利代理人或律师。它用于生成内部 invention disclosure drafts、risk reports 和 reviewer questions。

## 核心亮点

### 1. 本地优先，主打保密

- 默认 `offline`，不联网，不调用外部 LLM，不执行目标仓库代码。
- 扫描源码、文档、日志时只做静态读取和解析。
- 自动检测 API key、邮箱、绝对路径、数据集路径、客户名、内部项目名、未公开指标、论文投稿信息等敏感内容。
- 生成 `secret_risk_report.md` 和 `redaction_log.json`，审计日志不保存原始秘密。
- `hybrid` 只生成脱敏查新检索计划，不做真实搜索。
- `online` 接口需要 `--allow-external` 和 provider 凭据，否则在外部调用前停止。

### 2. 面向科技公司的技术交底书写作

普通代码摘要不等于技术交底书。本项目针对研发型企业的实际 IP 工作流，重点生成：

- 技术领域
- 背景技术
- 现有技术问题
- 发明目的
- 技术方案
- 有益效果
- 附图说明
- 具体实施方式
- 可替代实施例
- 建议保护点
- 发明人补充问题
- 保密与脱敏说明

对于导航、配准、标定、机器人、医学影像、DRR/MPR、点集配准、TCP 标定、金属球识别等工程算法，会自动加入坐标系定义、齐次变换矩阵、目标函数、误差评价公式和步骤化实施例。

### 3. 样本蒸馏：学习同事过去怎么写

很多公司已经有同事写过一批交底书，但风格、符号、图注、公式 notation 不统一。`CodePatentSkill` 提供本地样本蒸馏功能：

```powershell
CodePatentSkill learn-style `
  --repo C:\secure_workspace\code_repo `
  --patent-dir C:\secure_samples\patent_drafts `
  --patent-dir "C:\secure_samples\older_disclosures" `
  --output outputs/style_distillation
```

它会离线读取历史技术交底书和对应代码仓库，输出：

- `patent_code_alignment.md`：交底书与代码算法模块对齐表
- `style_alignment.json`：结构化匹配结果
- `style_profile.md`：写作风格画像
- `style_profile.json`：可被后续 Agent 工作流消费的样式配置

蒸馏内容包括：

- 常用标题和技术领域表达
- 坐标系命名习惯
- 矩阵和误差公式 notation
- S1/S2/S3 步骤写法
- 图1/图2/图3 附图说明习惯
- 建议保护点的表达边界
- 哪些算法模块通常对应哪些交底主题

这不是云端训练，也不是把样本上传到外部模型；它是本地 corpus profiling 和 heuristic style distillation。

### 4. 技术交底书附图生成

支持生成可编辑、可审计、适合交底书的附图源文件：

- 系统架构图
- 算法流程图
- 核心模块结构图
- 可选数据流图
- 中文图注
- `figure_manifest.json`
- `diagram_safety_report.md`

默认生成 Mermaid `.mmd`，可选生成 `.svg`、`.png`、`.dot`。

```powershell
CodePatentSkill diagrams `
  --repo . `
  --module src/algorithm.cpp `
  --style patent `
  --format mmd,svg,dot `
  --output outputs/diagrams
```

技术交底书附图特点：

- 清晰黑白模块框、算法示意图、数据流图或科研式机理图
- 使用描述性技术标签，不主动添加代理机构制图编号
- 不包含源码
- 不包含内部路径
- 不包含客户名和未公开指标
- 可交给工程师、IP 经理或代理人继续修改

### 5. Markdown + Word 输出

默认输出 Markdown，适合 Git、审阅和 Agent 继续加工。需要 Word 时：

```powershell
CodePatentSkill run `
  --repo . `
  --module src/algorithm.cpp `
  --mode offline `
  --version standard `
  --docx `
  --output outputs/disclosure
```

本项目当前只生成 Markdown 和 Word，不生成 LaTeX 或 PDF。

### 6. 适配 Agent 工作流

可以作为本地 CLI 使用，也可以安装为 Agent Skill：

- Codex
- Claude Code
- OpenCode
- 其他可调用本地脚本的 Agent 工具

适合多 Agent 协作：

- Agent A：仓库扫描和敏感信息检测
- Agent B：发明点抽取和证据映射
- Agent C：交底书生成和公式补全
- Agent D：附图生成和安全审查
- Agent E：查新检索计划脱敏

所有 Agent 都应先使用本地输出文件，而不是把源码粘贴进聊天窗口。

## 工作流

```text
本地代码仓库 / README / 设计文档 / 实验日志 / 历史交底书
        |
        v
静态扫描与模块识别
        |
        v
发明点抽取 + 样本风格蒸馏 + notation 统一
        |
        v
敏感信息检测与脱敏
        |
        v
中文技术交底书 + 附图包 + Word + 风险报告 + 查新计划
```

## 安装

```powershell
python -m pip install -e ".[dev]"
```

项目运行时保持标准库优先；`dev` extra 仅用于测试。

## 快速开始

离线保守版：

```powershell
CodePatentSkill run --repo . --module src/entropy_model.py --mode offline --version conservative --output outputs/disclosure_offline
```

离线标准版：

```powershell
CodePatentSkill run --repo . --module src --mode offline --version standard --output outputs/disclosure_standard
```

导出 Word：

```powershell
CodePatentSkill run --repo . --module src/entropy_model.py --mode offline --version standard --docx --output outputs/disclosure_word
```

混合模式，只生成脱敏检索计划：

```powershell
CodePatentSkill run --repo . --module src/entropy_model.py --mode hybrid --version standard --redaction high --output outputs/disclosure_hybrid
```

仅安全检查：

```powershell
CodePatentSkill security-check --repo . --module src/entropy_model.py --output outputs/security
```

## CLI 命令

| 命令 | 用途 |
|---|---|
| `run` | 生成技术交底书和配套材料 |
| `scan` | 只扫描仓库并输出 `scan_report.json` |
| `security-check` | 只生成保密风险报告和脱敏审计日志 |
| `query-plan` | 只生成脱敏查新检索计划 |
| `diagrams` | 只生成附图包 |
| `learn-style` | 从历史交底书和对应代码中蒸馏写作风格与 notation |

## 输出文件

典型 `run` 输出：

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
- `prior_art_query_plan.md`，仅 hybrid/online/query-plan
- `disclosure.docx`，使用 `--docx` 时生成

典型 `learn-style` 输出：

- `patent_code_alignment.md`
- `style_alignment.json`
- `style_profile.md`
- `style_profile.json`

## 安全模式

| 模式 | 行为 |
|---|---|
| `offline` | 默认模式；不联网，不调用外部模型 |
| `hybrid` | 只生成脱敏查新检索计划，不执行真实搜索 |
| `online` | 仅保留 provider 接口；必须显式 `--allow-external`，否则停止在外部调用前 |

支持的 provider 接口：

- `mock`：本地 deterministic mock
- `ollama`：本地模型接口
- `openai`：在线接口占位，必须显式授权
- `anthropic`：在线接口占位，必须显式授权

测试不会调用任何真实外部 API。

## Agent Skill 安装

Codex：

```powershell
Copy-Item -Recurse skills\CodePatentSkill .agents\skills\CodePatentSkill
Copy-Item -Recurse skills\CodePatentSkill $HOME\.agents\skills\CodePatentSkill
```

Claude Code：

```powershell
Copy-Item -Recurse skills\CodePatentSkill .claude\skills\CodePatentSkill
Copy-Item -Recurse skills\CodePatentSkill $HOME\.claude\skills\CodePatentSkill
```

OpenCode：

```powershell
Copy-Item -Recurse skills\CodePatentSkill .opencode\skills\CodePatentSkill
Copy-Item -Recurse skills\CodePatentSkill .agents\skills\CodePatentSkill
```

安装后优先调用本地 `CodePatentSkill` 或 `skills/CodePatentSkill/scripts/CodePatentSkill.py`。

## 适合的团队

- 科技公司研发团队
- 医疗机器人和手术导航团队
- AI 算法和平台团队
- 工业软件团队
- 内部知识产权团队
- 专利工程师和代理人助理
- 需要把代码、实验、设计文档整理成内部交底材料的工程组织

## 不适合做什么

- 不替代律师或专利代理人。
- 不生成正式权利要求作为主输出。
- 不保证授权、不保证可专利性、不保证自由实施。
- 不应把未脱敏材料直接用于外部搜索或云端模型。

## 测试

```powershell
python -m pytest -q
python -m unittest discover -s tests
```

测试不得依赖网络，不得调用真实 OpenAI、Anthropic、Ollama 或搜索服务。

## 推荐项目名与检索词

推荐展示名：

**CodePatentSkill: Local-First Code-to-Patent Disclosure Skill**

推荐 GitHub topics：

`patent-disclosure`, `invention-disclosure`, `code-to-patent`, `agent-skill`, `local-first`, `confidential-ai`, `ip-management`, `prior-art-search`, `mermaid-diagrams`, `docx-export`, `style-distillation`, `technology-disclosure`, `chinese-patent`, `ai-agents`, `codex`, `claude-code`, `opencode`

## 项目包与记忆文件

`CodePatentSkill run` 现在会在 `--output` 指定的根目录下为每一次交底书生成新建一个独立项目文件夹，避免不同专利交底书的材料互相覆盖。根目录会维护 `projects_index.json`，每个项目文件夹会包含：

- `project_memory.json`：给后续 Agent 或脚本读取的结构化项目记忆。
- `project_memory.md`：给工程师、IP 经理和 Agent 阅读的中文项目记忆。
- `project_edit_log.md`：后续修改记录入口。
- 本次生成的 Markdown、Word、附图、prompt、风险报告和证据映射。

查看项目列表：

```powershell
CodePatentSkill projects --output outputs/disclosures
```

读取某个项目的记忆：

```powershell
CodePatentSkill project-memory --project outputs/disclosures/<project_id>
```

## 附图位置与绘图 Prompt

每个生成的交底书会在 `## 8. 附图说明` 中直接放入：

- 中文配图说明：告诉用户这里应该画一张什么图。
- English image-generation prompt：可复制到绘图 AI 的详细英文提示词。
- 可编辑 Mermaid 源图：便于工程师或代理人直接修改。

另外会生成 `figure_prompts.md`，集中保存全部附图的中文说明和英文绘图 prompt。prompt 不只生成系统架构图，也会按图类型生成算法机理示意图、几何/点云/影像配准可视化图、核心模块结构图和数据流图。例如标记球影像配准会提示绘制 CT/CBCT 切片、候选标记球、球面拟合、点集对应、坐标系、刚体变换和残差箭头；点云配准会提示绘制源/目标点云、对应线、变换前后叠合和残差向量。prompt 会强调技术交底书/科研绘图风格、中文标签、禁止源码/路径/客户名/未公开指标等安全约束，并避免自动添加代理机构后期才需要的部件编号。
