"""Optional Graphviz DOT rendering for planned figures."""

from __future__ import annotations

from repo_to_disclosure.diagram.models import FigureSpec


def _display_ids(spec: FigureSpec) -> dict[str, str]:
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    mapping: dict[str, str] = {}
    for index, node in enumerate(spec.nodes):
        mapping[node.id] = alphabet[index] if index < len(alphabet) else f"Node{index + 1}"
    return mapping


def _dot_label(label: str) -> str:
    return label.replace("\\", "\\\\").replace('"', '\\"')


def render_dot(spec: FigureSpec) -> str:
    rankdir = "LR" if spec.figure_type in {"system_architecture", "data_flow"} else "TB"
    lines = [
        "digraph G {",
        f"  graph [rankdir={rankdir}, bgcolor=white];",
        "  node [shape=box, color=black, fontname=\"SimHei\", style=\"rounded\"];",
        "  edge [color=black];",
    ]
    ids = _display_ids(spec)
    for node in spec.nodes:
        lines.append(f'  {ids[node.id]} [label="{_dot_label(node.label)}"];')
    for edge in spec.edges:
        label = f' [label="{_dot_label(edge.label)}"]' if edge.label else ""
        lines.append(f"  {ids[edge.source]} -> {ids[edge.target]}{label};")
    lines.append("}")
    return "\n".join(lines) + "\n"
