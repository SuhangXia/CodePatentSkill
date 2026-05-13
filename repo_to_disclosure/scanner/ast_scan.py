"""Python AST scanner for algorithm-oriented code summaries."""

from __future__ import annotations

import ast
from pathlib import Path

from repo_to_disclosure.io_utils import read_text_limited, to_posix_relative
from repo_to_disclosure.models import ClassSummary, FileSummary, FunctionSummary, PythonAstSummary


ALGORITHM_KEYWORDS = {
    "model",
    "encoder",
    "decoder",
    "entropy",
    "compression",
    "planner",
    "controller",
    "optimizer",
    "loss",
    "calibration",
    "policy",
    "fusion",
    "attention",
    "transformer",
    "gaussian",
    "rendering",
    "quantization",
}


def is_algorithmic_name(name: str) -> bool:
    lowered = name.lower()
    return any(keyword in lowered for keyword in ALGORITHM_KEYWORDS)


def _import_name(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom):
        module = node.module or ""
        return [f"{module}.{alias.name}".strip(".") for alias in node.names]
    return []


def scan_python_file(path: str | Path, repo_root: str | Path) -> PythonAstSummary:
    file_path = Path(path)
    rel = to_posix_relative(file_path, repo_root)
    try:
        text = read_text_limited(file_path)
        tree = ast.parse(text)
    except (OSError, SyntaxError, ValueError):
        return PythonAstSummary(path=rel)

    imports: list[str] = []
    classes: list[ClassSummary] = []
    functions: list[FunctionSummary] = []
    algorithm_units: list[str] = []

    for node in ast.walk(tree):
        imports.extend(_import_name(node))
        if isinstance(node, ast.ClassDef):
            methods = [child.name for child in node.body if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))]
            is_algo = is_algorithmic_name(node.name) or any(is_algorithmic_name(method) for method in methods)
            if is_algo:
                algorithm_units.append(node.name)
            classes.append(
                ClassSummary(
                    name=node.name,
                    lineno=node.lineno,
                    docstring=ast.get_docstring(node) or "",
                    methods=methods,
                    is_algorithmic=is_algo,
                )
            )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            is_algo = is_algorithmic_name(node.name)
            if is_algo:
                algorithm_units.append(node.name)
            functions.append(
                FunctionSummary(
                    name=node.name,
                    lineno=node.lineno,
                    docstring=ast.get_docstring(node) or "",
                    is_algorithmic=is_algo,
                )
            )

    return PythonAstSummary(
        path=rel,
        imports=sorted(set(imports)),
        classes=sorted(classes, key=lambda item: item.lineno),
        functions=sorted(functions, key=lambda item: item.lineno),
        module_docstring=ast.get_docstring(tree) or "",
        algorithm_units=sorted(set(algorithm_units)),
    )


def scan_python_files(file_summaries: list[FileSummary], repo_root: str | Path) -> list[PythonAstSummary]:
    root = Path(repo_root).resolve()
    results: list[PythonAstSummary] = []
    for summary in file_summaries:
        if summary.language != "python":
            continue
        results.append(scan_python_file(root / summary.path, root))
    return results
