# Running the specialists

Read by `/agent-loop:lead` at step 5, unless the fast path applies. You choose the specialists, start them yourself and merge their reports. The contract is `${CLAUDE_PLUGIN_ROOT}/docs/DESIGN.md`, "Specialists". `pool` in the table is `tester` for verification (step 5) and `reviewer` for review (step 6).

## Choose

Do this once per round, for both pools, on the whole change.

1. **Table.** Read `${CLAUDE_PLUGIN_ROOT}/docs/selection.yml`, then the project's override, `.claude/agent-loop/selection.yml`, if it exists.
   - The override may `enable` opt-in specialists, list enabled ones as `blocking`, set `budget` (clamp it to `budget_max`), tune `retro`, and set `tags` rows. A row's `run` is replaced, but a tag's `floor` always stays; a new tag needs `when` and `run`.
   - It never changes `baseline`, `specialists`, `budget_max`, a `floor` or a built-in tag's `when`. Ignore anything else, and list each ignored entry as an override problem.
2. **Tags.** The plan's, plus every tag whose `files` signal the changed files show. Grep the files where the signal is about content, such as a regular expression, SQL built from strings or a subprocess call. Note which tags you added.
3. **Chosen.** The baseline's `test-runner` and `correctness-reviewer`; `check-runner` when the plan names verify skills; and every specialist a tag's `run` lists, with the tags that selected it. An `opt_in` specialist the override does not `enable` is not run (reason `opt-in`).
4. **Budget.** Each heavy specialist beyond the baseline uses one of the remaining `heavy_runs`. What remains is the table's or the task's budget, never over `budget_max`, less what earlier rounds used. Never start a heavy specialist when the remaining runs or minutes are 0 or less, or the runs left cannot cover it: it is not run (reason `budget`), and you ask the human (step 7). A `contract-tester` run whose checks need the heavy-job lock is charged against the budget like a heavy one; with no budget left, tell it to do only its schema-only checks.

Before you start them, tell the human in a few lines: the effective tags (and which you added), each chosen specialist and what selected it, what is not run and why, and any override problems. A delegated lead puts this in the record only.

## Start and wait

- Start each specialist as `agent-loop:<name>`, with the Agent tool's `run_in_background: false` where it takes one. Several started in one message still run in parallel.
- When they run in the background anyway, a completion notice brings each report. Until every report of a stage is in, start nothing that depends on it, claim no result, and do not go on to the next stage.
- A specialist that returns no report, or one without results (an interim note, "still running"), has not reported. Start it once more with the same brief. If it fails again, its checks are BLOCKED. Record a `coordinator-no-report` finding either way (`stage: test` or `review`, `caught_by: lead`).

## Run the verification

Order:
1. `test-runner` first, alone except for `check-runner`, which is light and may start with it.
2. Then `contract-tester` and `test-strategist`, once the test runner has reported: they use its per-level report, and neither may run alongside the full suite.
3. Then the heavy ones, one at a time, never two at once: `measurement-auditor` first, then the rest. No heavy job of yours or the implementer's runs meanwhile, and a `contract-tester` that uses the heavy-job lock counts as heavy.

Brief each with: the path of `${CLAUDE_PLUGIN_ROOT}/docs/specialists/verification-rules.md` (`test-levels.md` is beside it), the acceptance criteria with their target levels, `<base>` and the changed files (`git diff --numstat <base>` plus untracked files), the tags it was chosen for, the categories it owns (from the table), and the rules brief. Add:

| Specialist | Also give it |
|---|---|
| `test-runner` | the criteria's verifiers, the baseline failures (IDs and signatures), the baseline wall time |
| `measurement-auditor` | the test runner's report, the baseline wall time |
| `check-runner` | the chosen verify skills' `SKILL.md` paths |
| `test-strategist` | the test runner's report, each unit's tags, the opt-in specialists the project enabled |
| `contract-tester`, `integration-tester`, `service-tester` | the test runner's report |
| every heavy one, and `contract-tester` | the path of `heavy_lock.py`; beyond the baseline, the remaining `heavy_minutes` as a time limit |

Never ask a specialist to fix anything. After each budgeted run, subtract its wall time from the remaining minutes.

## Run the review

Start every chosen reviewer together, in parallel: all are light. The review is worth having only if it is independent, and you have by now read the test reports and formed a view. So brief each reviewer with exactly this list and nothing else:

- the path of `${CLAUDE_PLUGIN_ROOT}/docs/specialists/review-rules.md`;
- how to get the whole diff (`git diff <base>` plus the untracked files, listed) and the changed files;
- the acceptance criteria, with any adversarial input and must-not-match lists;
- the tags it was chosen for and the categories it owns (from the table);
- the rules brief, and the repository root in a delegated run.

Never include your opinion of the change, how or why it was written, another agent's report, or what an earlier round found. Start a new agent each round; never resume one that has seen the change before.

When a report names a reviewer under Escalate that you did not start, start it with the same brief and record it as chosen by `escalation`.

## Merge

- Findings that are the same defect (same location and cause) become one, with the highest severity and every specialist that reported it.
- Checks and findings are report-only when they come from an enabled opt-in specialist that the override does not list in `blocking`, or when the specialist marks `report_only: true`. A merged finding is report-only only if every source was.
- Drop nothing silently: a finding you reject goes under `rejected` with your reason (step 6).
- Record each pool's tags, chosen specialists (with what selected each, and its model), not-run ones, budget and use in the run record's `selection`.
