"""Layout evidence for adapt-card-formats: text positions, transforms, accent use.

svg_checks.py stays identical across the suite, so the checks this Task adds
live here.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from svg_checks import DEFAULT_FONT_SIZE, _expand_hex, _local, _style_declarations, normalize_text

# Average glyph advance as a fraction of font size. instructions.md uses
# "(available width / font size) x 1.8 characters", i.e. about 0.555em.
GLYPH_ADVANCE_EM = 0.55
ASCENT_EM = 0.8
DESCENT_EM = 0.25

FORBIDDEN_TRANSFORM = re.compile(r"\b(scale|matrix|rotate|skew[XY]?)\s*\(", re.IGNORECASE)
EMBEDDING_TAGS = {"image", "use", "foreignObject", "svg"}


@dataclass
class PlacedRun:
    text: str
    font_size: float
    left: float
    right: float
    top: float
    bottom: float


def _length(value: str | None, axis_size: float) -> float | None:
    if value is None:
        return None
    first = re.split(r"[\s,]+", value.strip())[0] if value.strip() else ""
    match = re.fullmatch(r"(-?[0-9]*\.?[0-9]+)(px|%)?", first)
    if not match:
        return None
    number = float(match.group(1))
    return number * axis_size / 100 if match.group(2) == "%" else number


def _translate(transform: str | None) -> tuple[float, float]:
    dx = dy = 0.0
    for args in re.findall(r"translate\s*\(([^)]*)\)", transform or "", re.IGNORECASE):
        parts = [float(p) for p in re.split(r"[\s,]+", args.strip()) if p]
        if parts:
            dx += parts[0]
            dy += parts[1] if len(parts) > 1 else 0.0
    return dx, dy


class Layout:
    def __init__(self, path: Path, width: float, height: float) -> None:
        self.root = ET.parse(path).getroot()
        self.width = width
        self.height = height
        self.parents = {child: parent for parent in self.root.iter() for child in parent}

    def _ancestors(self, element: ET.Element) -> list[ET.Element]:
        chain = []
        node: ET.Element | None = element
        while node is not None:
            chain.append(node)
            node = self.parents.get(node)
        return chain

    def _inherited(self, element: ET.Element, prop: str) -> str | None:
        for node in self._ancestors(element):
            style = _style_declarations(node.get("style"))
            if prop in style:
                return style[prop]
            if node.get(prop) is not None:
                return node.get(prop)
        return None

    def _font_size(self, element: ET.Element) -> float:
        size = _length(self._inherited(element, "font-size"), self.height)
        return size if size is not None else DEFAULT_FONT_SIZE

    def _offset(self, element: ET.Element) -> tuple[float, float]:
        ox = oy = 0.0
        for node in self._ancestors(element):
            dx, dy = _translate(node.get("transform"))
            ox, oy = ox + dx, oy + dy
        return ox, oy

    def forbidden_transforms(self) -> list[str]:
        """Scale-like transforms on any text element or its ancestors."""
        found = []
        for element in self.root.iter():
            if _local(element.tag) not in ("text", "tspan", "textPath"):
                continue
            for node in self._ancestors(element):
                transform = node.get("transform") or _style_declarations(node.get("style")).get("transform")
                if transform and FORBIDDEN_TRANSFORM.search(transform):
                    found.append(f"<{_local(node.tag)} transform={transform!r}>")
        return sorted(set(found))

    def embedded_content(self) -> list[str]:
        return sorted(
            {f"<{_local(el.tag)}>" for el in self.root.iter() if el is not self.root and _local(el.tag) in EMBEDDING_TAGS}
        )

    def accent_elements(self, accent: str) -> int:
        accent = accent.lower()
        count = 0
        for element in self.root.iter():
            if _local(element.tag) == "style":
                count += len(re.findall(re.escape(accent), (element.text or "").lower()))
                continue
            style = _style_declarations(element.get("style"))
            values = [element.get("fill"), element.get("stroke"), style.get("fill"), style.get("stroke")]
            if any(v and re.fullmatch(r"#[0-9a-fA-F]{3}|#[0-9a-fA-F]{6}", v.strip()) and _expand_hex(v.strip()) == accent for v in values):
                count += 1
        return count

    def placed_runs(self) -> list[PlacedRun]:
        runs: list[PlacedRun] = []
        for text in self.root.iter():
            if _local(text.tag) != "text":
                continue
            cursor = [
                _length(text.get("x"), self.width) or 0.0,
                _length(text.get("y"), self.height) or 0.0,
            ]
            cursor[0] += _length(text.get("dx"), self.width) or 0.0
            cursor[1] += _length(text.get("dy"), self.height) or 0.0
            self._walk(text, cursor, runs, is_text_root=True)
        return runs

    def _place(self, element: ET.Element, content: str, cursor: list[float], runs: list[PlacedRun]) -> None:
        content = normalize_text(content)
        if not content:
            return
        size = self._font_size(element)
        advance = GLYPH_ADVANCE_EM * size * len(content)
        anchor = (self._inherited(element, "text-anchor") or "start").strip()
        shift = {"middle": 0.5, "end": 1.0}.get(anchor, 0.0)
        ox, oy = self._offset(element)
        left = cursor[0] - shift * advance + ox
        baseline = cursor[1] + oy
        runs.append(PlacedRun(content, size, left, left + advance, baseline - ASCENT_EM * size, baseline + DESCENT_EM * size))
        cursor[0] += advance * (1.0 - shift)

    def _walk(self, element: ET.Element, cursor: list[float], runs: list[PlacedRun], *, is_text_root: bool = False) -> None:
        if not is_text_root:
            x = _length(element.get("x"), self.width)
            y = _length(element.get("y"), self.height)
            if x is not None:
                cursor[0] = x
            if y is not None:
                cursor[1] = y
            cursor[0] += _length(element.get("dx"), self.width) or 0.0
            cursor[1] += _length(element.get("dy"), self.height) or 0.0
        if element.text:
            self._place(element, element.text, cursor, runs)
        for child in element:
            if _local(child.tag) in ("tspan", "textPath"):
                self._walk(child, cursor, runs)
            if child.tail:
                self._place(element, child.tail, cursor, runs)

    def edge_problems(self, floor: float) -> list[str]:
        problems = []
        for run in self.placed_runs():
            gaps = {
                "left": run.left,
                "right": self.width - run.right,
                "top": run.top,
                "bottom": self.height - run.bottom,
            }
            tight = {side: round(gap) for side, gap in gaps.items() if gap < floor}
            if tight:
                problems.append(f"{run.text!r} ({run.font_size:g}px) is {tight} px from the edge")
        return problems
