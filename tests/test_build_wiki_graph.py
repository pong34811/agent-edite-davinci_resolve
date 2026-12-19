"""Tests for scripts/build_wiki_graph.py (Obsidian MOC graph generator)."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_wiki_graph.py"

spec = importlib.util.spec_from_file_location("build_wiki_graph", SCRIPT)
assert spec is not None and spec.loader is not None
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_repo_graph_has_zero_isolated_and_single_component():
    total, edges, isolated, components = mod.compute_graph_stats(ROOT)
    assert total > 1000
    assert edges > total
    assert isolated == [], f"Isolated .md files found: {isolated[:10]}"
    assert components == 1, f"Expected 1 connected component, got {components}"


def test_generated_maps_match_disk():
    generated = mod.build_maps(ROOT)
    on_disk = {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / "wiki" / "maps").glob("*.md")}
    assert set(generated.keys()) == set(on_disk.keys())
    for slug, content in generated.items():
        assert on_disk[slug].replace("\r\n", "\n") == content.replace("\r\n", "\n"), f"Stale MOC: wiki/maps/{slug}.md"
