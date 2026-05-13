"""Mermaid flowchart generation."""

from __future__ import annotations

from repo_to_disclosure.diagram.diagram_planner import plan_figures
from repo_to_disclosure.diagram.mermaid_renderer import render_combined_mermaid
from repo_to_disclosure.models import Candidate, ScanBundle


def generate_mermaid_flowchart(scan: ScanBundle, candidates: list[Candidate]) -> str:
    return render_combined_mermaid(plan_figures(scan, candidates))

