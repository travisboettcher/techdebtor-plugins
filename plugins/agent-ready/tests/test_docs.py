"""Keep the docs, the skill and the scanner consistent with each other."""

import json
import re
from pathlib import Path

import agent_ready_scan as ars

PLUGIN = Path(__file__).resolve().parent.parent
RUBRIC = (PLUGIN / "docs" / "RUBRIC.md").read_text()
SKILL = (PLUGIN / "skills" / "audit" / "SKILL.md").read_text()
README = (PLUGIN / "README.md").read_text()
CHANGELOG = (PLUGIN / "CHANGELOG.md").read_text()
MANIFEST = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())


def _frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m
    return m.group(1)


def _allowed_tools(text):
    fm = _frontmatter(text)
    block = fm.split("allowed-tools:", 1)[1]
    return [line.strip()[2:] for line in block.splitlines() if line.strip().startswith("- ")]


def test_every_check_and_tool_kind_is_documented():
    kinds = set(ars.CHECK_KEYWORDS)
    kinds |= {k for _t, k, _g in ars.FILE_TOOLS}
    kinds |= {k for _t, k, _r, _g in ars.CONTENT_MARKERS}
    missing = sorted(k for k in kinds if f"`{k}`" not in RUBRIC)
    assert not missing, missing


def test_every_ci_capability_is_in_the_rubric_table():
    for cap in ars.CAPABILITY_MARKERS:
        assert f"| `{cap}` |" in RUBRIC, cap


def test_scanner_top_level_keys_are_documented(tmp_path):
    keys = set(ars.scan(tmp_path))
    keys -= {"schema", "root"}
    for key in keys:
        assert f"`{key}`" in SKILL, f"SKILL.md does not list {key}"
        assert f"``{key}``" in ars.__doc__, f"scanner docstring does not list {key}"


def _layer_ids():
    layer_list = RUBRIC.split("- `layer` is one of ", 1)[1].split("\n", 1)[0]
    return re.findall(r"`([a-z_]+)`", layer_list)


def test_every_statement_of_the_layer_ids_agrees():
    ids = _layer_ids()
    assert len(ids) == len(set(ids)) == 22
    graders = PLUGIN / "evals" / "audit-json" / "graders"
    required = re.findall(r'"layer":\\s\*"([a-z_]+)"', (graders / "json-has-every-layer.md").read_text())
    assert sorted(required) == sorted(ids)
    allowed = (graders / "json-no-undocumented-layer.md").read_text().split("(?!(?:", 1)[1].split(")", 1)[0]
    assert sorted(allowed.split("|")) == sorted(ids)
    assert f"all {len(ids)} documented layer ids" in README


def test_localisation_table_places_every_layer():
    section = RUBRIC.split("### Fault localisation", 1)[1].split("\n## ", 1)[0]
    named = set(re.findall(r"`([a-z_]+)`", section))
    assert not set(_layer_ids()) - named


def test_stages_and_localisation_in_the_json_example():
    data = json.loads(RUBRIC.split("```json\n", 1)[1].split("\n```", 1)[0])
    assert data["schema"] == 1
    for entry in data["layers"]:
        assert entry["localisation"] in {"high", "mid", "low", "n/a"}
        assert entry["stages"]
        for s in entry["stages"]:
            assert s["stage"] in range(4) and s["evidence"]


def test_stage_grader_accepts_the_example_and_rejects_bad_values():
    grader = PLUGIN / "evals" / "audit-json" / "graders" / "json-stages-documented.md"
    pattern = re.compile(grader.read_text().split("---\n", 2)[2].strip("\n"))
    message = "Report.\n```json\n" + RUBRIC.split("```json\n", 1)[1].split("\n```", 1)[0] + "\n```"
    assert pattern.search(message)
    for good, bad in (('"stage": 1', '"stage": 4'), ('"stage": 1', '"stage": "merge"'),
                      ('"localisation": "high"', '"localisation": "medium"'), ('"localisation": "high",', "")):
        assert good in message
        assert not pattern.search(message.replace(good, bad)), bad


def test_load_tests_and_dast_are_never_run():
    for text in (SKILL, README):
        assert re.search(r"never runs? (a )?load tests? or (a )?DAST scans?", text, re.I)


def test_rubric_json_example_parses_and_uses_documented_enums():
    block = RUBRIC.split("```json\n", 1)[1].split("\n```", 1)[0]
    data = json.loads(block)
    layer_list = RUBRIC.split("- `layer` is one of ", 1)[1].split("\n", 1)[0]
    layers = set(re.findall(r"`([a-z_]+)`", layer_list))
    assert {entry["layer"] for entry in data["layers"]} <= layers
    assert {f["layer"] for f in data["fixes"]} <= layers
    assert {c["capability"] for c in data["ci_capabilities"]} <= set(ars.CAPABILITY_MARKERS)


def test_skill_pre_approvals_are_read_only_and_exact():
    tools = _allowed_tools(SKILL)
    assert tools[:3] == ["Read", "Glob", "Grep"]
    for tool in tools[3:]:
        assert tool.startswith("Bash(git ") and tool.endswith(")"), tool
        assert "*" not in tool, f"wildcard pre-approval: {tool}"
    assert not any("python" in t or "agent_ready_scan" in t or "gh " in t for t in tools)
    assert not any(t in ("Write", "Edit", "Bash", "WebFetch") for t in tools)


def test_commands_are_namespaced():
    for text in (SKILL, README, RUBRIC):
        assert not re.search(r"(?<![\w:-])/audit\b", text)
    assert "/agent-ready:audit" in README and "/agent-ready:audit" in SKILL


def test_skill_calls_the_bundled_scanner_isolated():
    assert 'python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/agent_ready_scan.py"' in SKILL
    assert (PLUGIN / "scripts" / "agent_ready_scan.py").exists()


def test_readme_limits_match_the_code():
    assert f"{ars.DEFAULT_MAX_FILES:,}" in README
    assert f"{ars.DEFAULT_MAX_BYTES // 1024} KB" in README


def test_version_is_in_the_changelog():
    assert CHANGELOG.split("\n## ", 1)[1].startswith(MANIFEST["version"])
    assert MANIFEST["name"] == "agent-ready"


def test_shipped_docs_cite_no_issue_numbers():
    for name, text in (("README.md", README), ("RUBRIC.md", RUBRIC), ("SKILL.md", SKILL)):
        assert not re.search(r"#\d", text), name


def test_skill_queries_the_audited_repo_not_the_cwd():
    assert 'git -C "<ROOT>" remote get-url origin' in SKILL
    assert 'git -C "<ROOT>" symbolic-ref --short refs/remotes/origin/HEAD' in SKILL


def test_skill_reads_only_cited_regular_files():
    assert "scan.skipped" in SKILL
    assert "Never Read a path listed in `scan.skipped`" in SKILL


def test_the_json_block_comes_last():
    # Tools take the machine-readable block from the end of the message, so nothing may follow it:
    # the offer to save the report comes before it.
    assert SKILL.index("offer to save it") < SKILL.index("the last thing in your message")
    assert "with nothing after it" in RUBRIC
