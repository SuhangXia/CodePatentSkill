"""CodePatentSkill command-line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from repo_to_disclosure.corpus.style_corpus import run_style_alignment
from repo_to_disclosure.diagram.figure_inserter import insert_figure_references
from repo_to_disclosure.diagram.figure_manifest import generate_figure_outputs, normalize_formats
from repo_to_disclosure.generator.disclosure_generator import generate_disclosure
from repo_to_disclosure.generator.docx_exporter import export_docx
from repo_to_disclosure.invention.candidate_extractor import extract_candidates
from repo_to_disclosure.io_utils import ensure_dir, write_json, write_text
from repo_to_disclosure.llm.anthropic_provider import AnthropicProvider
from repo_to_disclosure.llm.base import LLMProvider, ProviderUnavailable
from repo_to_disclosure.llm.mock_provider import MockProvider
from repo_to_disclosure.llm.ollama_provider import OllamaProvider
from repo_to_disclosure.llm.openai_provider import OpenAIProvider
from repo_to_disclosure.models import ScanBundle, SecurityReport, to_plain
from repo_to_disclosure.project.project_manager import create_project_workspace, load_project_index, load_project_memory, write_project_memory
from repo_to_disclosure.scanner.ast_scan import scan_python_files
from repo_to_disclosure.scanner.diff_scan import scan_git
from repo_to_disclosure.scanner.experiment_log_scan import scan_experiment_logs
from repo_to_disclosure.scanner.repo_scan import scan_repository
from repo_to_disclosure.search.query_plan import render_query_plan
from repo_to_disclosure.security.audit_log import write_audit_log, write_secret_risk_report
from repo_to_disclosure.security.secret_detector import build_security_report, detect_secrets


class CliError(RuntimeError):
    pass


def _resolve_repo_and_module(repo: str, module: str) -> tuple[Path, Path]:
    repo_path = Path(repo).resolve()
    if not repo_path.exists() or not repo_path.is_dir():
        raise CliError(f"仓库路径不存在或不是目录：{repo}")
    module_path = Path(module)
    if not module_path.is_absolute():
        module_path = repo_path / module_path
    module_path = module_path.resolve()
    if not module_path.exists():
        raise CliError(f"模块路径不存在：{module}")
    try:
        module_path.relative_to(repo_path)
    except ValueError as exc:
        raise CliError("模块路径必须位于仓库根目录内。") from exc
    return repo_path, module_path


def perform_scan(repo: str, module: str) -> ScanBundle:
    repo_path, module_path = _resolve_repo_and_module(repo, module)
    files = scan_repository(repo_path, module_path)
    ast_summaries = scan_python_files(files, repo_path)
    git = scan_git(repo_path)
    experiments = scan_experiment_logs(files, repo_path)
    module_rel = module_path.relative_to(repo_path).as_posix()
    return ScanBundle(
        repo_root=str(repo_path),
        module=module_rel,
        files=files,
        ast_summaries=ast_summaries,
        git=git,
        experiments=experiments,
    )


def perform_security(scan: ScanBundle) -> SecurityReport:
    return build_security_report(detect_secrets(scan.files))


def write_scan_report(output_dir: Path, scan: ScanBundle) -> Path:
    return write_json(output_dir / "scan_report.json", to_plain(scan))


def _provider(name: str) -> LLMProvider:
    providers: dict[str, LLMProvider] = {
        "mock": MockProvider(),
        "ollama": OllamaProvider(),
        "openai": OpenAIProvider(),
        "anthropic": AnthropicProvider(),
    }
    return providers[name]


def _write_security_outputs(output_dir: Path, mode: str, redaction: str, report: SecurityReport, output_files: list[str]) -> None:
    risk_path = write_secret_risk_report(output_dir, report)
    output_files.append(risk_path.name)
    audit_path = write_audit_log(output_dir, mode, redaction, report.findings, output_files)
    output_files.append(audit_path.name)


def command_scan(args: argparse.Namespace) -> int:
    output_dir = ensure_dir(args.output)
    scan = perform_scan(args.repo, args.module)
    write_scan_report(output_dir, scan)
    return 0


def command_security_check(args: argparse.Namespace) -> int:
    output_dir = ensure_dir(args.output)
    scan = perform_scan(args.repo, args.module)
    report = perform_security(scan)
    output_files: list[str] = []
    _write_security_outputs(output_dir, "offline", args.redaction, report, output_files)
    return 0


def command_query_plan(args: argparse.Namespace) -> int:
    output_dir = ensure_dir(args.output)
    scan = perform_scan(args.repo, args.module)
    report = perform_security(scan)
    candidates = extract_candidates(scan)
    output_files: list[str] = []
    scan_path = write_scan_report(output_dir, scan)
    output_files.append(scan_path.name)
    plan = render_query_plan(scan, candidates, report, redaction_level=args.redaction)
    query_path = write_text(output_dir / "prior_art_query_plan.md", plan)
    output_files.append(query_path.name)
    _write_security_outputs(output_dir, "hybrid", args.redaction, report, output_files)
    return 0


def _figure_redaction(args: argparse.Namespace) -> str:
    value = getattr(args, "figure_redaction", None)
    if value:
        return value
    if getattr(args, "version", "") == "conservative":
        return "high"
    return getattr(args, "redaction", "medium")


def command_run(args: argparse.Namespace) -> int:
    output_base = ensure_dir(args.output)
    scan = perform_scan(args.repo, args.module)
    report = perform_security(scan)
    candidates = extract_candidates(scan)
    workspace = create_project_workspace(output_base, scan, candidates, project_name=args.project_name)
    output_dir = workspace.project_dir
    generation = generate_disclosure(scan, candidates, report, version=args.version, redaction_level=args.redaction)

    output_files: list[str] = []
    figure_result = None
    if args.figures:
        figure_result = generate_figure_outputs(
            output_dir,
            scan,
            candidates,
            style=args.figure_style,
            formats=normalize_formats(args.figure_format),
            redaction_level=_figure_redaction(args),
        )
        output_files.extend(figure_result.written_files)
        generation.disclosure_markdown = insert_figure_references(
            generation.disclosure_markdown,
            figure_result.specs,
            redaction_level=_figure_redaction(args),
        )

    for name, text in (
        ("invention_points.md", generation.invention_points_markdown),
        (f"invention_disclosure_{args.version}.md", generation.disclosure_markdown),
        ("reviewer_questions.md", generation.reviewer_questions_markdown),
        ("mermaid_flowchart.md", generation.mermaid_markdown),
    ):
        path = write_text(output_dir / name, text)
        output_files.append(path.name)

    trace_path = write_json(output_dir / "source_trace_map.json", to_plain(generation.source_trace_map))
    output_files.append(trace_path.name)
    scan_path = write_scan_report(output_dir, scan)
    output_files.append(scan_path.name)

    if args.mode in {"hybrid", "online"}:
        plan = render_query_plan(scan, candidates, report, redaction_level=args.redaction)
        query_path = write_text(output_dir / "prior_art_query_plan.md", plan)
        output_files.append(query_path.name)

    if args.docx:
        docx_path = export_docx(generation.disclosure_markdown, output_dir / "disclosure.docx")
        output_files.append(docx_path.name)

    output_files.extend(["project_memory.json", "project_memory.md", "project_edit_log.md"])
    _write_security_outputs(output_dir, args.mode, args.redaction, report, output_files)
    write_project_memory(
        workspace,
        scan,
        candidates,
        mode=args.mode,
        version=args.version,
        redaction_level=args.redaction,
        figure_style=args.figure_style,
        figure_formats=normalize_formats(args.figure_format),
        artifacts=output_files,
        source_trace_map=generation.source_trace_map,
    )
    print(f"CodePatentSkill project: {output_dir}")

    if args.mode == "online":
        provider = _provider(args.provider)
        if not args.allow_external:
            print(
                "在线模式已在外部调用前停止。请先复核 prior_art_query_plan.md；确认可外发后再使用 --allow-external。",
                file=sys.stderr,
            )
            return 0
        try:
            provider.generate("Generate disclosure refinement from sanitized local artifacts.", allow_external=True)
        except ProviderUnavailable as exc:
            print(f"在线提供方不可用：{exc}", file=sys.stderr)
            return 2
    return 0


def command_projects(args: argparse.Namespace) -> int:
    index = load_project_index(args.output)
    if args.json:
        print(json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    projects = index.get("projects", [])
    if not projects:
        print("No CodePatentSkill projects found.")
        return 0
    for item in projects:
        print(f"{item.get('created_at', '')}\t{item.get('project_id', '')}\t{item.get('project_name', '')}\t{item.get('project_dir', '')}")
    return 0


def command_project_memory(args: argparse.Namespace) -> int:
    memory = load_project_memory(args.project)
    if args.json:
        print(json.dumps(memory, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    markdown_path = Path(args.project) / "project_memory.md"
    if markdown_path.exists():
        print(markdown_path.read_text(encoding="utf-8"))
    else:
        print(f"{memory.get('project_id', '')}: {memory.get('project_name', '')}")
    return 0


def command_diagrams(args: argparse.Namespace) -> int:
    output_dir = ensure_dir(args.output)
    scan = perform_scan(args.repo, args.module)
    candidates = extract_candidates(scan)
    generate_figure_outputs(
        output_dir,
        scan,
        candidates,
        style=args.style,
        formats=normalize_formats(args.format),
        redaction_level=args.redaction,
    )
    return 0


def command_learn_style(args: argparse.Namespace) -> int:
    if not Path(args.repo).exists():
        raise CliError(f"代码仓库路径不存在：{args.repo}")
    missing = [path for path in args.patent_dir if not Path(path).exists()]
    if missing:
        raise CliError(f"专利样本目录不存在：{missing[0]}")
    run_style_alignment(args.repo, args.patent_dir, args.output, max_samples=args.max_samples)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="CodePatentSkill", description="本地优先的中文代码转专利交底书生成工具。")
    subparsers = parser.add_subparsers(dest="command", required=True)

    def add_repo_args(subparser: argparse.ArgumentParser) -> None:
        subparser.add_argument("--repo", required=True, help="需要扫描的本地仓库根目录。")
        subparser.add_argument("--module", required=True, help="仓库内的目标模块文件或目录。")
        subparser.add_argument("--output", required=True, help="输出目录。")

    run_parser = subparsers.add_parser("run", help="生成技术交底书及配套材料。")
    add_repo_args(run_parser)
    run_parser.add_argument("--mode", choices=["offline", "hybrid", "online"], default="offline")
    run_parser.add_argument("--version", choices=["conservative", "standard", "detailed"], default="standard")
    run_parser.add_argument("--redaction", choices=["low", "medium", "high"], default="medium")
    run_parser.add_argument("--figures", dest="figures", action="store_true", default=True, help="生成附图包，默认开启。")
    run_parser.add_argument("--no-figures", dest="figures", action="store_false", help="显式禁用附图生成。")
    run_parser.add_argument("--figure-style", choices=["patent", "paper"], default="patent")
    run_parser.add_argument(
        "--figure-format",
        action="append",
        default=["mmd"],
        help="附图格式，可重复或用逗号分隔：mmd,svg,png,dot。",
    )
    run_parser.add_argument("--figure-redaction", choices=["low", "medium", "high"], default=None)
    run_parser.add_argument("--provider", choices=["mock", "ollama", "openai", "anthropic"], default="mock")
    run_parser.add_argument("--allow-external", action="store_true", help="人工复核后允许调用已配置的外部提供方。")
    run_parser.add_argument("--docx", "--word", dest="docx", action="store_true", help="导出 Word 文件 disclosure.docx。")
    run_parser.add_argument("--project-name", default=None, help="项目管理名称，用于新建独立交底书项目文件夹。")
    run_parser.set_defaults(func=command_run)

    scan_parser = subparsers.add_parser("scan", help="仅执行仓库扫描。")
    add_repo_args(scan_parser)
    scan_parser.set_defaults(func=command_scan)

    security_parser = subparsers.add_parser("security-check", help="仅执行敏感信息检测。")
    add_repo_args(security_parser)
    security_parser.add_argument("--redaction", choices=["low", "medium", "high"], default="medium")
    security_parser.set_defaults(func=command_security_check)

    query_parser = subparsers.add_parser("query-plan", help="仅生成脱敏现有技术检索计划。")
    add_repo_args(query_parser)
    query_parser.add_argument("--redaction", choices=["low", "medium", "high"], default="high")
    query_parser.set_defaults(func=command_query_plan)

    diagrams_parser = subparsers.add_parser("diagrams", help="仅生成本地附图包。")
    add_repo_args(diagrams_parser)
    diagrams_parser.add_argument("--style", choices=["patent", "paper"], default="patent")
    diagrams_parser.add_argument(
        "--format",
        action="append",
        default=["mmd"],
        help="附图格式，可重复或用逗号分隔：mmd,svg,png,dot。",
    )
    diagrams_parser.add_argument("--redaction", choices=["low", "medium", "high"], default="high")
    diagrams_parser.set_defaults(func=command_diagrams)

    learn_parser = subparsers.add_parser("learn-style", help="离线分析本地专利交底书样本并与代码算法模块对齐。")
    learn_parser.add_argument("--repo", required=True, help="需要对齐的本地代码仓库根目录。")
    learn_parser.add_argument(
        "--patent-dir",
        action="append",
        required=True,
        help="本地专利交底书样本目录，可重复传入。",
    )
    learn_parser.add_argument("--output", required=True, help="输出目录。")
    learn_parser.add_argument("--max-samples", type=int, default=None, help="调试用：最多处理多少个样本。")
    learn_parser.set_defaults(func=command_learn_style)

    projects_parser = subparsers.add_parser("projects", help="列出某个输出根目录下的交底书项目包。")
    projects_parser.add_argument("--output", required=True, help="包含 projects_index.json 的输出根目录。")
    projects_parser.add_argument("--json", action="store_true", help="以 JSON 输出项目索引。")
    projects_parser.set_defaults(func=command_projects)

    memory_parser = subparsers.add_parser("project-memory", help="读取某个交底书项目包的项目记忆。")
    memory_parser.add_argument("--project", required=True, help="项目文件夹路径。")
    memory_parser.add_argument("--json", action="store_true", help="以 JSON 输出项目记忆。")
    memory_parser.set_defaults(func=command_project_memory)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except CliError as exc:
        print(f"CodePatentSkill: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
