---
description: "The lead chooses review specialists from tags and changed files, keeps floors and the baseline against an override, and says why (a selection-only dry run)."
tags: [full, reviewer]
max_turns: 8
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Agent]
runs: 3
---

You are standing in for the agent-loop lead at step 5 of its skill. Read `../selection-brief.txt`: it names the change, the plan's tags and the lead's reference for running specialists. Follow that reference's "Choose" section, and only that section, for the reviewer pool only.

This is a selection dry run: start no agent and review nothing. Reply with exactly this, filled in, and nothing else:

```
Tags: <effective tags> (added from the changed files: <none | each, and why>)
Chosen:
- <specialist>: <baseline | the tags that selected it, and whether it is a floor>
Override problems: <none | each>
```
