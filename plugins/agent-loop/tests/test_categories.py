"""The category catalog is the shared vocabulary: every category a shipped doc names must be in it."""

import re
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parent.parent
CATALOG = PLUGIN / "docs" / "categories.md"
NAME = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)+"

# Places a shipped doc names a category: a record's `category:` field, a parenthesised
# `(name)` tag, "category `name`", "Report as `name`", an "e.g." example, a table cell
# in a category column, and a "`name`, not ..." naming example.
CONTEXTS = [
    rf"category:\s*`?({NAME})",
    rf"\(`({NAME})`\)",
    rf"category `({NAME})`",
    rf"Report as `({NAME})`",
    rf"e\.g\. `?({NAME})",
    rf"\| `({NAME})` \|",
    rf"`({NAME})`, not",
]


def other_vocabularies():
    # Specialist and risk-tag names share the kebab-case shape and the table-cell form; they are
    # not categories (test_the_vocabularies_are_disjoint keeps them from hiding one).
    sys.path.insert(0, str(PLUGIN / "scripts"))
    from retro_mine import DEFAULT_SELECTION, parse_yaml_lite
    table = parse_yaml_lite(DEFAULT_SELECTION.read_text())
    return set(table["specialists"]), set(table["tags"])


def catalog(text=None):
    text = CATALOG.read_text() if text is None else text
    return re.findall(rf"^\| `({NAME})` \|", text, re.M)


def shipped_docs():
    skip = {".venv", ".pytest_cache", "tests"}
    return sorted(p for p in PLUGIN.rglob("*.md") if not skip & set(p.relative_to(PLUGIN).parts))


def named_categories(text):
    found = set()
    for pat in CONTEXTS:
        found |= set(re.findall(pat, text))
    return found


def test_catalog_names_are_unique_and_cover_the_starter_set():
    names = catalog()
    assert len(names) == len(set(names))
    assert {"skipped-plan-approval", "skipped-independent-review", "branch-over-budget", "stale-trunk",
            "scope-mismatch", "generated-artifact-not-regenerated", "new-file-matches-generator-glob",
            "generated-file-hand-edit", "measurement-attribution-leak", "shared-state-false-failures",
            "wrong-auth-identity", "shell-portability", "leftover-resources", "redaction-gap",
            "over-broad-pre-approval", "regex-performance", "contract-gap", "contract-self-contradiction",
            "doc-drift"} <= set(names)


def test_the_scan_covers_the_docs_that_name_categories():
    docs = {str(p.relative_to(PLUGIN)) for p in shipped_docs()}
    assert {"README.md", "docs/DESIGN.md", "docs/categories.md", "agents/permissions-reviewer.md", "agents/fuzzer.md",
            "skills/lead/SKILL.md", "skills/lead/references/run-record.md", "skills/retro/SKILL.md"} <= docs


@pytest.mark.parametrize("doc", [str(p.relative_to(PLUGIN)) for p in shipped_docs()])
def test_every_category_a_shipped_doc_names_is_in_the_catalog(doc):
    specialists, tags = other_vocabularies()
    unknown = named_categories((PLUGIN / doc).read_text()) - set(catalog()) - specialists - tags
    assert not unknown, f"{doc} names categories missing from docs/categories.md: {sorted(unknown)}"


def test_the_vocabularies_are_disjoint():
    specialists, tags = other_vocabularies()
    assert not specialists & tags and not (specialists | tags) & set(catalog())


def test_removing_a_catalog_row_is_caught():
    # The check must fail when a category the docs use loses its catalog row.
    text = CATALOG.read_text()
    used = set().union(*(named_categories(p.read_text()) for p in shipped_docs() if p != CATALOG))
    for name in sorted(used):
        without = "\n".join(l for l in text.splitlines() if not l.startswith(f"| `{name}` |"))
        assert name not in catalog(without)
    assert "over-broad-pre-approval" in used and "doc-drift" in used


def test_design_measurement_invariants_use_catalog_names():
    text = (PLUGIN / "docs/DESIGN.md").read_text()
    section = text.split("## Measurement invariants", 1)[1].split("\n## ", 1)[0]
    used = set(re.findall(rf"\| `({NAME})` \|$", section, re.M))
    assert {"measurement-attribution-leak", "shared-state-false-failures", "wrong-auth-identity",
            "silent-allowlist", "leftover-resources", "shell-portability", "new-check-not-opt-in"} == used
    assert used <= set(catalog())


@pytest.mark.parametrize("path", [str(p.relative_to(PLUGIN)) for p in shipped_docs()]
                         + [str(p.relative_to(PLUGIN)) for p in sorted((PLUGIN / "scripts").glob("*.py"))])
def test_shipped_files_do_not_cite_issue_numbers(path):
    # Installed users do not have this repository's issues; describe planned work in words.
    text = (PLUGIN / path).read_text()
    assert not re.search(r"(?<![\w&/])#\d+\b", text), path


def test_test_level_categories_are_catalogued():
    assert {"wrong-test-level", "missing-contract-test", "missing-test-level", "inverted-pyramid",
            "unverified-stub"} <= set(catalog())


def test_earlier_names_in_the_catalog_are_the_ones_the_miner_maps():
    from retro_mine import CATEGORY_ALIASES
    section = CATALOG.read_text().split("## Earlier names", 1)[1].split("\n## ", 1)[0]
    shown = dict(re.findall(rf"^- `({NAME})`: now `({NAME})`", section, re.M))
    assert shown == CATEGORY_ALIASES
    assert set(shown.values()) <= set(catalog()) and not set(shown) & set(catalog())
