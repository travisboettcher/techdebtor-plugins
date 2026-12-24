"""The agents: names, least-privilege tools, pools and the shared report formats."""

import json
import re
from pathlib import Path

import pytest

from retro_mine import DEFAULT_SELECTION, parse_yaml_lite

PLUGIN = Path(__file__).resolve().parent.parent
AGENTS = PLUGIN / "agents"
TABLE = parse_yaml_lite(DEFAULT_SELECTION.read_text())
SPECIALISTS = TABLE["specialists"]
SWARM = (PLUGIN / "skills/lead/references/specialists.md").read_text()  # how the lead runs both pools
WRITERS = {"implementer", "test-writer"}
LEADS = {"lead-worker"}  # the lead in delegated mode (/agent-loop:dispatch starts it)


def agent(name):
    text = (AGENTS / f"{name}.md").read_text()
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m, name
    fm = {}
    for line in m.group(1).splitlines():
        key, _, val = line.partition(": ")
        fm[key] = val
    fm["tools"] = json.loads(fm["tools"])
    if fm["description"].startswith('"'):
        fm["description"] = json.loads(fm["description"])
    return fm, text[m.end():]


ALL = sorted(p.stem for p in AGENTS.glob("*.md"))


def test_every_agent_is_accounted_for():
    assert set(ALL) == set(SPECIALISTS) | WRITERS | LEADS


@pytest.mark.parametrize("name", ALL)
def test_agent_frontmatter(name):
    fm, body = agent(name)
    assert fm["name"] == name
    assert not name.startswith("verify-"), "the verify- prefix is a project's verify skills"
    # The lead plans and judges on the session's model; every agent it starts runs on Sonnet.
    assert fm["model"] == ("inherit" if name in LEADS else "sonnet")
    # Descriptions are loaded into every session: keep them short.
    assert len(fm["description"]) <= 220, (name, len(fm["description"]))


@pytest.mark.parametrize("name", ALL)
def test_least_privilege_tools(name):
    tools = set(agent(name)[0]["tools"])
    if name in WRITERS:
        assert tools == {"Read", "Glob", "Grep", "Write", "Edit", "Bash"}
    elif name in LEADS:
        # Agent to brief the loop's agents, Bash for git and tests, Write for the run record; no Edit.
        assert tools == {"Agent", "Read", "Glob", "Grep", "Write", "Bash"}
    else:
        # Specialists read and run; nothing but the implementer and test-writer writes the repo,
        # and no specialist starts agents: the lead starts them all, and gets every report itself.
        assert tools <= {"Read", "Glob", "Grep", "Bash"}, (name, tools)


def test_the_lead_starts_the_specialists_itself():
    # A coordinator between them could not wait for its specialists, so their reports got lost.
    assert "tester" not in ALL and "reviewer" not in ALL
    lead = (PLUGIN / "skills/lead/SKILL.md").read_text()
    assert "${CLAUDE_SKILL_DIR}/references/specialists.md" in lead
    for path in PLUGIN.rglob("*.md"):
        if path.name != "CHANGELOG.md":
            assert not re.search(r"agent-loop:(tester|reviewer)\b", path.read_text()), path
    named = set(re.findall(r"`agent-loop:([a-z-]+)`", SWARM))
    assert named <= set(SPECIALISTS)
    assert "in parallel" in SWARM and "same defect" in SWARM and "run_in_background: false" in SWARM
    assert "`coordinator-no-report`" in SWARM


def test_the_lead_runs_heavy_specialists_one_at_a_time_within_the_budget():
    assert "one at a time, never two at once" in SWARM
    for word in ("heavy_runs", "heavy_minutes", "budget_max", "opt-in", "budget", "report-only", "blocking", "0 or less"):
        assert word in SWARM, word
    light = {n for n, s in SPECIALISTS.items() if s["pool"] == "tester" and s["weight"] == "light"}
    assert light == {"check-runner", "contract-tester", "test-strategist"}
    assert all(f"`{n}`" in SWARM for n in light)
    assert "report-only only if every source was" in SWARM


def test_reviewers_are_briefed_without_opinions_or_reports():
    review = SWARM.split("## Run the review", 1)[1].split("\n## ", 1)[0]
    for word in ("exactly", "never", "your opinion", "report", "earlier round"):
        assert word in review, word
    assert "escalat" in review.lower()


def test_reports_have_a_length_limit():
    for path in SHARED.values():
        assert "at most 80 lines" in path.read_text(), path
    assert "never drop a finding" in SHARED["tester"].read_text().lower()
    assert "never drop a finding" in SHARED["reviewer"].read_text().lower()


def test_review_specialists_are_all_light():
    assert {s["weight"] for s in SPECIALISTS.values() if s["pool"] == "reviewer"} == {"light"}


SHARED = {"tester": PLUGIN / "docs/specialists/verification-rules.md",
          "reviewer": PLUGIN / "docs/specialists/review-rules.md"}


@pytest.mark.parametrize("name", sorted(SPECIALISTS))
def test_specialists_point_to_their_pools_shared_rules(name):
    _, body = agent(name)
    pool = SPECIALISTS[name]["pool"]
    mine, other = SHARED[pool], SHARED["reviewer" if pool == "tester" else "tester"]
    assert str(mine.relative_to(PLUGIN)) in body and str(other.relative_to(PLUGIN)) not in body
    assert "## Rules\n" not in body and "## Report\n" not in body, "the shared file holds them"
    assert "The lead " in body and "coordinator" not in body


@pytest.mark.parametrize("pool", ["tester", "reviewer"])
def test_shared_rules_and_reports(pool):
    text = SHARED[pool].read_text()
    if pool == "tester":
        assert "## Verification report" in text and "PASS | FAIL | PRE-EXISTING | BLOCKED | UNVERIFIED" in text
        assert "Change nothing in the repository" in text and "Never install anything" in text
        assert "BLOCKED" in text and "`<base>`" in text and "bash -c" in text and "timeout" in text
    else:
        assert "## Review report" in text and "failure scenario:" in text and "location: <path>:<line>" in text
        assert "Read only" in text and "Escalate:" in text and "Focus section" in text
    assert "Specialist: <your name>" in text


@pytest.mark.parametrize("pool", ["tester", "reviewer"])
def test_the_lead_passes_the_shared_rules_on(pool):
    assert str(SHARED[pool].relative_to(PLUGIN)) in SWARM


def test_the_correctness_reviewer_sweeps_for_security_and_escalates():
    _, body = agent("correctness-reviewer")
    assert "Security sweep" in body and "`security-reviewer` under Escalate" in body


def test_the_moved_standing_checks_kept_their_text():
    # Regex timing moved from the tester to the fuzzer, the least-privilege check from the reviewer to the
    # permissions reviewer, the measurement checks to the measurement auditor, verify skills to the check runner.
    _, fuzzer = agent("fuzzer")
    assert "timeout 5" in fuzzer and '"ab.cd-" * 30000' in fuzzer and "`regex-performance`" in fuzzer
    _, perms = agent("permissions-reviewer")
    assert "`over-broad-pre-approval`" in perms and "--output=<file>" in perms and "*/scripts/x.py" in perms
    _, audit = agent("measurement-auditor")
    for cat in ("measurement-attribution-leak", "shared-state-false-failures", "wrong-auth-identity",
                "silent-allowlist", "new-check-not-opt-in"):
        assert f"`{cat}`" in audit, cat
    _, runner = agent("test-runner")
    assert "PRE-EXISTING" in runner and "check mode only" in runner


def test_specialist_categories_named_in_bodies_are_their_own_or_catalogued():
    catalog = set(re.findall(r"^\| `([a-z][a-z0-9]*(?:-[a-z0-9]+)+)` \|",
                             (PLUGIN / "docs/categories.md").read_text(), re.M))
    for name in SPECIALISTS:
        _, body = agent(name)
        named = set(re.findall(r"\(`([a-z]+(?:-[a-z]+)+)`", body)) - set(SPECIALISTS) - set(TABLE["tags"])
        assert named <= catalog, (name, named - catalog)


def test_the_lead_worker_follows_the_lead_skill_in_delegated_mode():
    _, body = agent("lead-worker")
    for path in ("<plugin_root>/skills/lead/SKILL.md", "<plugin_root>/skills/lead/references/delegated.md"):
        assert path in body and (PLUGIN / path.replace("<plugin_root>/", "")).is_file(), path
    for var in ("${CLAUDE_PLUGIN_ROOT}", "${CLAUDE_SKILL_DIR}", "$ARGUMENTS"):
        assert var in body, var
    assert "`PUSH_APPROVED`" in body and "never push to the default branch" in body
    assert "```agent-loop-checkpoint\ncheckpoint: BLOCKED\n" in body


def test_every_agent_that_may_run_heavy_jobs_names_the_lock():
    rules = (PLUGIN / "docs/specialists/verification-rules.md").read_text()
    assert "heavy_lock.py" in rules and "run_in_background" in rules
    heavy = {n for n, s in SPECIALISTS.items() if s["weight"] == "heavy"}
    for name in heavy:   # they follow the shared verification rules
        assert "docs/specialists/verification-rules.md" in agent(name)[1], name
    for name in ("implementer", "lead-worker"):
        assert "heavy_lock.py" in agent(name)[1], name
    assert "heavy_lock.py" in SWARM
    _, implementer = agent("implementer")
    assert "run_in_background" in implementer
    _, writer = agent("test-writer")
    assert "never the full suite, builds or heavy jobs" in writer


LEVELS_REF = PLUGIN / "docs/specialists/test-levels.md"


def test_level_aware_specialists_read_the_test_levels_reference():
    # One shared reference holds the classification and the per-level report; specialists point to it.
    text = LEVELS_REF.read_text()
    for word in ("`unit`", "`component`", "`contract`", "`integration`", "`service`", "`system`", "`unclassified`",
                 "Testcontainers", "GenericContainer", "`unverified-stub`", "system > service",
                 "other first-party services",
                 "autouse=True", "real dependencies", "convention", "docs/DESIGN.md", "`tmp_path`", "subprocess",
                 "import", "test runner's per-level report"):
        assert word in text, word
    for name in ("test-runner", "test-strategist", "contract-tester", "integration-tester", "service-tester",
                 "measurement-auditor"):
        assert "test-levels.md" in agent(name)[1], name


def test_the_level_specialists_jobs():
    _, runner = agent("test-runner")
    assert "per level" in runner and "unit and component" in runner
    _, strategist = agent("test-strategist")
    for word in ("lowest level", "`wrong-test-level`", "`missing-test-level`", "`missing-contract-test`",
                 "`inverted-pyramid`", "test runner's report", "never run tests"):
        assert word in strategist, word
    calls = {tag for tag, row in TABLE["tags"].items()
             if {"contract-tester", "integration-tester", "service-tester", "system-tester"} & set(row["run"])}
    calls -= {"user-facing", "test-stubs"}
    assert calls and all(f"`{tag}`" in strategist for tag in calls)  # the tags that call for a level
    _, contract = agent("contract-tester")
    assert "`missing-contract-test`" in contract and "BLOCKED" in contract and "heavy_lock.py" in contract
    assert "after the test runner" in contract
    _, writer = agent("test-writer")
    assert "`service`" in writer and "packaged" in writer
    _, api = agent("api-reviewer")
    assert "no contract test covers it (`missing-contract-test`)" in api and "`interface-mismatch`" in api
    _, integration = agent("integration-tester")
    assert "roll" in integration and "`shared-state-false-failures`" in integration and "BLOCKED" in integration
    _, service = agent("service-tester")
    for word in ("heavy_lock.py", "BLOCKED", "`unverified-stub`", "image", "remove", "network interface",
                 "docker login", "unique local tag", "images, containers, networks and volumes"):
        assert word in service, word
    assert "`unverified-stub`" in contract and "stub" in contract
    _, system = agent("system-tester")
    assert "contract tests" not in system  # the contract tester owns them now


def test_the_model_default_and_override_read_the_same_everywhere():
    for path in ("docs/DESIGN.md", "README.md"):
        text = (PLUGIN / path).read_text()
        assert "`model: sonnet`" in text and "`model: inherit`" in text, path
        assert "CLAUDE_CODE_SUBAGENT_MODEL_FORCE" in text, path
    lead = (PLUGIN / "skills/lead/SKILL.md").read_text()
    assert "`model` parameter" in lead
    for path in ("docs/DESIGN.md", "skills/lead/references/run-record.md"):
        assert re.search(r"^        model: sonnet\b", (PLUGIN / path).read_text(), re.M), path


def test_the_plan_cites_the_other_side_of_every_interface_value():
    lead = (PLUGIN / "skills/lead/SKILL.md").read_text()
    plan = lead.split("## 3. Plan", 1)[1].split("\n## ", 1)[0]
    build = lead.split("## 4. Build each unit", 1)[1].split("\n## ", 1)[0]
    design = (PLUGIN / "docs/DESIGN.md").read_text().split("**Plan record**", 1)[1].split("**Plan approval**", 1)[0]
    for text in (plan, design):
        for word in ("enum", "default", "status code", "date format", "cites the file", "assumption"):
            assert word in text, word
    assert "assumption" in build and "**Interface values" in agent("test-writer")[1]
    assert "Assumptions checked:" in agent("test-writer")[1]
    assert "interface_values" in (PLUGIN / "skills/lead/references/delegated.md").read_text()
