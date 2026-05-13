"""Render planned figures as editable Mermaid diagrams."""

from __future__ import annotations

from repo_to_disclosure.diagram.models import FigureSpec


def _display_ids(spec: FigureSpec) -> dict[str, str]:
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    mapping: dict[str, str] = {}
    for index, node in enumerate(spec.nodes):
        mapping[node.id] = alphabet[index] if index < len(alphabet) else f"Node{index + 1}"
    return mapping


def _escape_label(label: str) -> str:
    return label.replace('"', "'").replace("[", "（").replace("]", "）")


def render_mermaid(spec: FigureSpec, *, fenced: bool = True) -> str:
    direction = "LR" if spec.figure_type in {"system_architecture", "data_flow"} else "TD"
    lines = [f"flowchart {direction}"]
    ids = _display_ids(spec)
    for node in spec.nodes:
        lines.append(f'    {ids[node.id]}["{_escape_label(node.label)}"]')
    for edge in spec.edges:
        if edge.label:
            lines.append(f'    {ids[edge.source]} -->|"{_escape_label(edge.label)}"| {ids[edge.target]}')
        else:
            lines.append(f"    {ids[edge.source]} --> {ids[edge.target]}")
    body = "\n".join(lines) + "\n"
    if fenced:
        return "```mermaid\n" + body + "```\n"
    return body


def render_combined_mermaid(specs: list[FigureSpec]) -> str:
    sections: list[str] = []
    for spec in specs:
        sections.append(f"## {spec.title_zh}\n\n{render_mermaid(spec, fenced=True)}")
    return "\n".join(sections) + "\n"
