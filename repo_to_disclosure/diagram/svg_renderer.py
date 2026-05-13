"""Small dependency-free SVG renderer for patent/paper style figures."""

from __future__ import annotations

from textwrap import wrap
from xml.sax.saxutils import escape

from repo_to_disclosure.diagram.models import FigureSpec


def _layout(spec: FigureSpec) -> tuple[int, int, dict[str, tuple[int, int]]]:
    horizontal = spec.figure_type in {"system_architecture", "data_flow"}
    box_w, box_h = 180, 64
    gap_x, gap_y = 44, 32
    positions: dict[str, tuple[int, int]] = {}
    for index, node in enumerate(spec.nodes):
        if horizontal:
            positions[node.id] = (30 + index * (box_w + gap_x), 70)
        else:
            positions[node.id] = (80, 50 + index * (box_h + gap_y))
    width = (len(spec.nodes) * (box_w + gap_x) + 40) if horizontal else 360
    height = 200 if horizontal else len(spec.nodes) * (box_h + gap_y) + 80
    return width, height, positions


def _label_lines(label: str) -> list[str]:
    if len(label) <= 13:
        return [label]
    return wrap(label, width=12, break_long_words=False)[:3] or [label[:12]]


def render_svg(spec: FigureSpec) -> str:
    width, height, positions = _layout(spec)
    box_w, box_h = 180, 64
    fill = "#f7f7f7" if spec.style == "paper" else "#ffffff"
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<defs><marker id=\"arrow\" markerWidth=\"8\" markerHeight=\"8\" refX=\"7\" refY=\"3\" orient=\"auto\"><path d=\"M0,0 L0,6 L7,3 z\" fill=\"#000\"/></marker></defs>",
        f'<text x="24" y="28" font-family="SimHei, Noto Sans CJK SC, Arial" font-size="18">{escape(spec.title_zh)}</text>',
    ]
    for edge in spec.edges:
        x1, y1 = positions[edge.source]
        x2, y2 = positions[edge.target]
        start_x = x1 + box_w
        start_y = y1 + box_h // 2
        end_x = x2
        end_y = y2 + box_h // 2
        if abs(x2 - x1) < box_w:
            start_x = x1 + box_w // 2
            start_y = y1 + box_h
            end_x = x2 + box_w // 2
            end_y = y2
        lines.append(
            f'<line x1="{start_x}" y1="{start_y}" x2="{end_x}" y2="{end_y}" stroke="#000" stroke-width="1.4" marker-end="url(#arrow)"/>'
        )
    for node in spec.nodes:
        x, y = positions[node.id]
        lines.append(f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" fill="{fill}" stroke="#000" stroke-width="1.4"/>')
        for offset, label_line in enumerate(_label_lines(node.label)):
            text_y = y + 28 + offset * 18
            lines.append(
                f'<text x="{x + box_w / 2}" y="{text_y}" text-anchor="middle" font-family="SimHei, Noto Sans CJK SC, Arial" font-size="14">{escape(label_line)}</text>'
            )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"

