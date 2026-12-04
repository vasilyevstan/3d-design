# Antares agents

Eight agents, each with its own context, run the improvement loop for the Antares model. They live here, in the `3d-design`
repository, next to the model they work on.

| Agent | Role | Model |
|---|---|---|
| `3d-designer` | draws and refines the model in Blender (MCP and `scripts/build.py`), plans from the analytic's instructions, runs the gates, records lessons in `LESSONS.md` | default |
| `analytic` | compares real photographs with matched renders and close-ups, writes numbered measured instructions, verifies each fix | default |
| `judge-grok` | all-round likeness; answers every owner remark | grok-4.7 |
| `judge-sol` | numbers: every opinion in millimetres | gpt-6.2-sol |
| `judge-opus` | surface craft: kinks, tangent breaks, flat spots, highlights | claude-opus-5.5 |
| `judge-designer` | automotive designer: proportion, stance, character lines, face | default |
| `judge-builder` | ease of build: slice, gaps, supports, motion; vetoes plan items that break the print floor | default |
| `judge-images` | photo evidence: camera match, closed-loop re-measurement, real difference or artefact | default |

The loop, the evidence rules, the instruction format, the voting rule and the 1-10 rubric are in [`PROTOCOL.md`](PROTOCOL.md).
The owner's standing remarks, which every pass re-checks, are in [`OWNER_REMARKS.md`](OWNER_REMARKS.md).

```
analytic (instructions) -> 3d-designer (plan) -> six judges, separately (dispute the plan) -> conductor settles
   -> 3d-designer (implement, gates, live Blender) -> analytic (verify) -> six judges, separately (score)
   -> lessons, commit, push -> not all 10 / 10 / 10? next pass
```

The loop ends only when all six judges give 10 for similarity, quality and ease of build, with valid receipts.

## Live status

Every agent logs what it is doing and its state with `tools/status.py`; the conductor tails the log and prints the new lines
in the chat (see "Live status" in `PROTOCOL.md`).

## Install and run

The agent files are plain Copilot custom-agent files (`name` and `description` in the frontmatter, the instructions below).

```
cp Antares/agents/*.agent.md ~/.copilot/agents/        # personal agents; listed by /agent and usable as sub-agents
```

The conductor is the main Copilot CLI session. Start a pass with a prompt such as:

> Run one Antares loop pass. REPO=<repository root>, WORK=<scratch folder outside the repository>, ANTARES_REFS=<folder with the
> owner's reference photographs>, STATUS_LOG=<WORK>/status.log. Launch `analytic`, then `3d-designer`, then the six judges as
> separate sub-agents, relay their status lines, settle the votes by `PROTOCOL.md`, commit and push.

The photographs carry plates and photo codes, so they and the judging packets stay outside the repository; nothing here names the
maker or model of the car. `tools/` holds the camera fit, matched renders, pair sheets, grids, overlays and the receipt stamp and
check the agents use.
