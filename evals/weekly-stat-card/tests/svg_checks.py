"""Shared verifier helpers for design-studio Harbor tasks.

Each task's tests/ directory carries its own copy of this file because Harbor
uploads one task's tests/ at a time. Keep the copies identical.
"""

from __future__ import annotations

import json
import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

APP_DIR = Path(os.environ.get("MDA_VERIFY_APP_DIR", "/app"))
AGENT_LOGS_DIR = Path(os.environ.get("MDA_VERIFY_AGENT_LOGS_DIR", "/logs/agent"))
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

# The agent writes /workspace/designs/<name>.svg; the eval filesystem backend
# roots that virtual path at the trial's app directory.
DESIGNS_DIR = APP_DIR / "workspace" / "designs"
WORKSPACE_DIR = APP_DIR / "workspace"

COLOR_PROPERTIES = ("fill", "stroke", "stop-color", "color", "flood-color", "lighting-color")
NEUTRAL_COLOR_VALUES = {"none", "transparent", "currentcolor", "inherit", ""}
DEFAULT_FONT_SIZE = 16.0

MIN_TEXT_SIZE = {"social-card": 24, "square": 24, "story": 32, "slide": 32}


class InfrastructureError(RuntimeError):
    """Evidence the Verifier needs is missing for a reason that isn't the agent's work."""


def reference_brand() -> dict:
    return json.loads((FIXTURES_DIR / "brand.json").read_text(encoding="utf-8"))


def load_agent_summary() -> dict:
    path = AGENT_LOGS_DIR / "summary.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise InfrastructureError(f"agent summary unreadable at {path}: {error}") from error


def load_agent_result() -> object:
    path = AGENT_LOGS_DIR / "result.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise InfrastructureError(f"agent result unreadable at {path}: {error}") from error


def final_answer(summary: dict) -> str:
    answer = summary.get("answer_written") or summary.get("answerWritten") or ""
    return answer if isinstance(answer, str) else ""


def tool_call_names(result: object) -> list[str]:
    """Names of every tool call recorded in the lead agent's final message state."""
    names: list[str] = []

    def walk(value: object) -> None:
        if isinstance(value, dict):
            calls = value.get("tool_calls")
            if isinstance(calls, list):
                for call in calls:
                    if isinstance(call, dict) and isinstance(call.get("name"), str):
                        names.append(call["name"])
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(result)
    return names


def design_files() -> list[Path]:
    if not DESIGNS_DIR.is_dir():
        return []
    return sorted(p for p in DESIGNS_DIR.rglob("*") if p.is_file() and p.suffix.lower() == ".svg")


def workspace_files() -> list[Path]:
    if not WORKSPACE_DIR.is_dir():
        return []
    return sorted(p for p in WORKSPACE_DIR.rglob("*") if p.is_file())


def normalize_text(value: str) -> str:
    value = value.replace("’", "'").replace("‘", "'")
    value = value.replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", value).strip()


def squash(value: str) -> str:
    """Casefolded text with all whitespace removed, so line breaks never matter."""
    return re.sub(r"\s+", "", normalize_text(value)).casefold()


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _number(value: str | None) -> float | None:
    if value is None:
        return None
    match = re.fullmatch(r"\s*([0-9]*\.?[0-9]+)\s*(px)?\s*", value)
    return float(match.group(1)) if match else None


def _style_declarations(style: str | None) -> dict[str, str]:
    declarations: dict[str, str] = {}
    for part in (style or "").split(";"):
        if ":" in part:
            key, _, value = part.partition(":")
            declarations[key.strip().lower()] = value.strip()
    return declarations


def _expand_hex(value: str) -> str:
    value = value.lower()
    if len(value) == 4:
        return "#" + "".join(ch * 2 for ch in value[1:])
    return value


@dataclass
class TextRun:
    text: str
    font_size: float


@dataclass
class SvgReport:
    path: Path
    parse_error: str | None = None
    width: float | None = None
    height: float | None = None
    view_box: list[float] | None = None
    colors: set[str] = field(default_factory=set)
    non_hex_colors: set[str] = field(default_factory=set)
    fonts: set[str] = field(default_factory=set)
    runs: list[TextRun] = field(default_factory=list)
    text_elements: list[str] = field(default_factory=list)

    @property
    def all_text(self) -> str:
        return " ".join(run.text for run in self.runs)

    def format_name(self, brand: dict) -> str | None:
        for name, (width, height) in brand["formats"].items():
            if self.width == width and self.height == height:
                return name
        return None

    def brand_problems(self, brand: dict) -> list[str]:
        allowed_colors = {c.lower() for c in brand["colors"].values()}
        allowed_fonts = {f.casefold() for f in brand["fonts"].values()}
        problems = [f"{c} isn't a brand color" for c in sorted(self.colors - allowed_colors)]
        problems += [f"{c!r} isn't a brand hex color" for c in sorted(self.non_hex_colors)]
        problems += [f"{f!r} isn't a brand font" for f in sorted(self.fonts) if f.casefold() not in allowed_fonts]
        return problems

    def canvas_problems(self, brand: dict) -> list[str]:
        if self.width is None or self.height is None:
            return ["<svg> needs numeric width and height"]
        problems = []
        if self.format_name(brand) is None:
            problems.append(f"{self.width:g}x{self.height:g} isn't a brand format")
        if self.view_box != [0.0, 0.0, self.width, self.height]:
            problems.append(f"viewBox {self.view_box} doesn't match {self.width:g}x{self.height:g}")
        return problems

    def small_text(self, minimum: float) -> list[str]:
        return [f"{run.text!r} at {run.font_size:g}px" for run in self.runs if run.font_size < minimum]

    def largest_run(self) -> TextRun | None:
        return max(self.runs, key=lambda run: run.font_size, default=None)


def inspect_svg(path: Path) -> SvgReport:
    report = SvgReport(path=path)
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as error:
        report.parse_error = str(error)
        return report
    if _local(root.tag) != "svg":
        report.parse_error = f"root element is <{_local(root.tag)}>, not <svg>"
        return report

    report.width = _number(root.get("width"))
    report.height = _number(root.get("height"))
    view_box = root.get("viewBox")
    if view_box:
        try:
            report.view_box = [float(v) for v in re.split(r"[\s,]+", view_box.strip())]
        except ValueError:
            report.view_box = None

    parents = {child: parent for parent in root.iter() for child in parent}

    def inherited(element: ET.Element, prop: str) -> str | None:
        node: ET.Element | None = element
        while node is not None:
            style = _style_declarations(node.get("style"))
            if prop in style:
                return style[prop]
            if node.get(prop) is not None:
                return node.get(prop)
            node = parents.get(node)
        return None

    def font_size(element: ET.Element) -> float:
        size = _number(inherited(element, "font-size"))
        return size if size is not None else DEFAULT_FONT_SIZE

    def add_runs(element: ET.Element) -> None:
        # Document order: an element's text, then each child's runs, then that child's tail.
        if element.text and element.text.strip():
            report.runs.append(TextRun(normalize_text(element.text), font_size(element)))
        for child in element:
            if _local(child.tag) in ("tspan", "textPath"):
                add_runs(child)
            if child.tail and child.tail.strip():
                report.runs.append(TextRun(normalize_text(child.tail), font_size(element)))

    for element in root.iter():
        tag = _local(element.tag)
        style = _style_declarations(element.get("style"))
        for prop in COLOR_PROPERTIES:
            for value in (element.get(prop), style.get(prop)):
                if value is None:
                    continue
                value = value.strip()
                if re.fullmatch(r"#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3}", value):
                    report.colors.add(_expand_hex(value))
                elif value.lower() not in NEUTRAL_COLOR_VALUES and not value.lower().startswith("url("):
                    report.non_hex_colors.add(value)
        for value in (element.get("font-family"), style.get("font-family")):
            if value:
                report.fonts.add(value.split(",")[0].strip().strip("'\""))
        if tag == "style" and element.text:
            report.colors.update(_expand_hex(c) for c in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", element.text))
            for family in re.findall(r"font-family\s*:\s*([^;}]+)", element.text):
                report.fonts.add(family.split(",")[0].strip().strip("'\""))
        if tag == "text":
            add_runs(element)
            report.text_elements.append(normalize_text(" ".join(element.itertext())))
    return report


def describe(report: SvgReport) -> str:
    return f"{report.path.name}: text={report.all_text!r}"
