# Changelog

## 0.2.0 (2026-12-23)

- Each verification check gets the stage where it runs (0 before commit to 3 before production) and its fault localisation (`high`, `mid`, `low`), adapted from the Testing Lattice Model. The report gains a stage grid and names unbacked, late and slow checks. Production monitoring is not judged.
- Five new layers, each with a rule for when it is `n/a`: `schema_lint`, `accessibility`, `performance`, `dast` and `observability`. The scanner recognises their tools in CI, config files and dependencies. Schema lint and the backing of end-to-end checks join the 2 → 3 gate; the other four join 3 → 4.
- `--json`: layers gain `stages` and `localisation`, and there are 22 layer ids. The changes only add, so `schema` stays 1; a reader that lists the layer ids needs the five new ones.
- The audit never runs load tests or DAST scans, opted in or not.

## 0.1.1 (2026-11-22)

- RUBRIC.md: the reasons given for the contract and codegen layers no longer state unmeasured claims about where bugs and CI failures come from.

## 0.1.0

- Initial release: `/agent-ready:audit [path] [--json]`, the rubric (`docs/RUBRIC.md`: adoption steps and gates, layers, the four questions, CI capability table, prioritising fixes, the JSON shape) and `scripts/agent_ready_scan.py`, a read-only evidence scanner (standard library only).
- Behavioural evals for `claude plugin eval` in `evals/`: `audit-report` (smoke: layers with evidence or `unknown`, the adoption step and bottleneck, and never reading a symlink that leaves the repository) and `audit-json` (full: the `--json` block's shape, layer ids and enums), on a scaffolded fixture repository. `pytest.ini` keeps the fixtures' own test files out of the plugin's test run.
