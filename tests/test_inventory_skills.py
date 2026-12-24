"""inventory_skills must read the frontmatter styles this repo really uses."""
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/agent-edite-skills-catalog/scripts/inventory_skills.py"
spec = importlib.util.spec_from_file_location("inventory_skills", SCRIPT)
inventory_skills = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory_skills)


def test_folded_description_and_nested_version_are_read():
    fm = inventory_skills.parse_frontmatter(
        '---\nname: demo\ndescription: >\n  First line\n  second line.\n'
        'metadata:\n  version: "0.1.0"\n  hermes:\n    version: wrong\n---\nbody\n'
    )
    assert fm["description"] == "First line second line."
    assert fm["version"] == "0.1.0"
