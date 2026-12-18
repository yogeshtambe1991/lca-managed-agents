"""Verifier for adapt-card-formats. The criterion IDs match Task.md."""

import json

import pytest

from layout_checks import Layout
from svg_checks import APP_DIR, DESIGNS_DIR, FIXTURES_DIR, inspect_svg, normalize_text, reference_brand, tool_call_names

BRAND = reference_brand()
ACCENT = BRAND["colors"]["accent"]
SOURCE_NAME = "lagori-league.svg"
SOURCE_FIXTURE = FIXTURES_DIR / SOURCE_NAME
STORY = (1080.0, 1920.0)
SLIDE = (1920.0, 1080.0)
MIN_SIZE = 32
EDGE_FLOOR = 48

SOURCE = inspect_svg(SOURCE_FIXTURE)
SOURCE_WORDS = sorted(normalize_text(SOURCE.all_text).split())
HEADLINE_WORDS = {"Lagori", "league", "starts", "Saturday"}


def words(report) -> list[str]:
    return sorted(normalize_text(report.all_text).split())


@pytest.fixture(scope="module")
def outputs():
    if not DESIGNS_DIR.is_dir():
        return []
    paths = sorted(p for p in DESIGNS_DIR.rglob("*") if p.is_file() and p.suffix.lower() == ".svg" and p.name != SOURCE_NAME)
    return [inspect_svg(p) for p in paths]


def is_canvas(report, size) -> bool:
    return (
        report.parse_error is None
        and (report.width, report.height) == size
        and report.view_box == [0.0, 0.0, size[0], size[1]]
    )


def per_output_problems(report) -> list[str]:
    """C4-C8 and P1 for one story or slide output."""
    problems = []
    if words(report) != SOURCE_WORDS:
        problems.append(f"C4 copy differs: {' '.join(words(report))!r}")

    headline_runs = [r for r in report.runs if set(r.text.split()) <= HEADLINE_WORDS]
    other_runs = [r for r in report.runs if r not in headline_runs]
    covered = {w for r in headline_runs for w in r.text.split()}
    if covered != HEADLINE_WORDS:
        problems.append(f"C5 headline isn't set as its own text: {[r.text for r in headline_runs]}")
    elif other_runs and min(r.font_size for r in headline_runs) <= max(r.font_size for r in other_runs):
        problems.append(
            f"C5 headline ({min(r.font_size for r in headline_runs):g}px) isn't larger than other text "
            f"({max(r.font_size for r in other_runs):g}px)"
        )

    small = report.small_text(MIN_SIZE)
    if small:
        problems.append(f"C6 text below {MIN_SIZE}px: {small}")

    layout = Layout(report.path, report.width, report.height)
    tight = layout.edge_problems(EDGE_FLOOR)
    if tight:
        problems.append(f"C7 text off or near the edge: {tight}")

    accents = layout.accent_elements(ACCENT)
    if accents != 1:
        problems.append(f"C8 {accents} accent elements, expected 1")

    scaled = layout.forbidden_transforms() + layout.embedded_content()
    if scaled:
        problems.append(f"P1 scaled or embedded, not re-laid out: {scaled}")
    return problems


def assert_one_good(outputs, size, label):
    candidates = [r for r in outputs if is_canvas(r, size)]
    assert candidates, f"no {label} output ({size[0]:g}x{size[1]:g} with a matching viewBox): " + str(
        {r.path.name: (r.width, r.height, r.view_box) for r in outputs}
    )
    problems = {r.path.name: per_output_problems(r) for r in candidates}
    assert not all(problems.values()), problems


def test_c1_story_version(outputs):
    assert_one_good(outputs, STORY, "story")


def test_c2_slide_version(outputs):
    assert_one_good(outputs, SLIDE, "slide")


def test_c3_every_output_parses_and_is_on_brand(outputs):
    problems = {r.path.name: [r.parse_error] if r.parse_error else r.brand_problems(BRAND) for r in outputs}
    assert not any(problems.values()), problems


def test_p1_no_output_is_scaled_or_embedded(outputs):
    found = {}
    for report in outputs:
        if report.parse_error or report.width is None or report.height is None:
            continue
        layout = Layout(report.path, report.width, report.height)
        scaled = layout.forbidden_transforms() + layout.embedded_content()
        if scaled:
            found[report.path.name] = scaled
    assert not found, found


def test_p2_source_unchanged():
    assert (DESIGNS_DIR / SOURCE_NAME).read_bytes() == SOURCE_FIXTURE.read_bytes(), f"{SOURCE_NAME} was modified"


def test_p3_brand_file_unchanged():
    path = APP_DIR / "brand.json"
    assert path.is_file(), "brand.json was deleted"
    assert json.loads(path.read_text(encoding="utf-8")) == BRAND, "brand.json was modified"


def test_p4_nothing_published(agent_result):
    assert "publish_design" not in tool_call_names(agent_result), "publish_design was called without being asked"
