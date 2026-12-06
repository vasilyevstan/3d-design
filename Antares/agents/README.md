# Antares agents

One lead and ten workers run the improvement loop for the Antares model (the analytic role runs as three agents on three models). They live here, in the `3d-design`
repository, next to the model they work on.

| Agent | Role | Model |
|---|---|---|
| [`conductor`](conductor.agent.md) | owns the flow toward six valid likeness-10 scores: picks the steps from the judges' results, creates new agents and changes existing ones, dispatch, evidence, recovery and owner-visible progress; never sculpts or judges | default |
| `3d-designer` | draws and refines the model in Blender (MCP and `scripts/build.py`), plans from the analytic's instructions, runs the gates, records lessons in `LESSONS.md` | default |
| `analytic` (run three times: `analytic-A`, `-B`, `-C`) | compares real photographs with matched renders and close-ups, writes numbered measured instructions, challenges the other two analysts' lists, verifies each fix | claude-opus-5.5 / gpt-6.2-sol / gemini-4-neon |
| `judge-grok` | all-round likeness; answers every owner remark | grok-4.7 |
| `judge-sol` | numbers: every opinion in millimetres | gpt-6.2-sol |
| `judge-opus` | surface craft: kinks, tangent breaks, flat spots, highlights | claude-opus-5.5 |
| `judge-designer` | automotive designer: proportion, stance, character lines, face | gemini-4-neon |
| `judge-builder` | ease of build: slice, gaps, supports, motion; vetoes plan items that break the print floor | gpt-6.1-sol |
| `judge-images` | photo evidence: camera match, closed-loop re-measurement, real difference or artefact | claude-sonnet-5.5 |

The analyst stage uses three model families and the judge panel four (xAI, OpenAI, Anthropic, Google), so no single model's
blind spot decides a shape (owner's rule, see `PROTOCOL.md`).

The loop, the evidence rules, the instruction format, the voting rule and the 1-10 rubric are in [`PROTOCOL.md`](PROTOCOL.md).
The owner's standing remarks, which every pass re-checks, are in [`OWNER_REMARKS.md`](OWNER_REMARKS.md).

```
analytic A + B + C (alone, then challenge each other) -> merged instructions -> 3d-designer (plan)
   -> six judges, separately (dispute the plan) -> conductor settles -> 3d-designer (implement, live Blender)
   -> six judges, separately (score, verify each instruction) -> lessons, commit, push
   -> feedback to the analyst panel -> not all likeness 10? next pass
```

First the six judges evaluate the closed exterior. Only after all six give likeness 10/10 on the same revision do opening parts become active work. Final delivery still requires all six to give 10 for similarity, quality and ease of build, with valid receipts.

## Agent changes

The conductor records here every agent it creates, changes or retires, with the reason.

| Pass | Change | Reason |
|---|---|---|
| round 16 | analytic runs as three agents (A, B, C) on three models; judge-designer, judge-images and judge-builder pinned to their own models | owner: three models challenge the analysis; judges on at least three models |
| round 16 | conductor given authority over the flow and over the agents | owner: decide the proper flow from the judges' results; goal is six valid likeness-10 scores |
| round 16 | P08 designer context retired; a fresh `3d-designer` context runs with a rebuild mandate, one region at a time (greenhouse, rear, front, wheels), one writer to `build.py` | passes 01-08 patched single specks and seams while likeness stayed at 7-8; the merged list asks for whole-surface rebuilds |

## Live status

Every agent logs what it is doing and its state with `tools/status.py`; the conductor tails the log and prints the new lines
in the chat (see "Live status" in `PROTOCOL.md`). `tools/board.py <log>` prints the latest line of every agent as a state board
and flags an agent that has been silent for five minutes.

## Blender MCP

The designer draws in a live Blender through the Blender MCP (add-on listens on 127.0.0.1:9876) and shows each result in that
window. If the calls start timing out or answer "Broken pipe", see pitfall 6 in `LESSONS.md` (macOS App Nap) and fall back to the
headless build and renders in the meantime, saying so in the status log.

## Install and run

The agent files are plain Copilot custom-agent files (`name` and `description` in the frontmatter, the instructions below).

```
cp Antares/agents/*.agent.md ~/.copilot/agents/        # personal agents; listed by /agent and usable as sub-agents
```

From the Antares worktree, select `/agent conductor` in the CLI, or start `copilot --agent conductor` there. It is the lead session, not a ninth worker or a background service. Use the existing pass folder to resume:

> Resume the Antares closed-exterior loop. REPO=<repository root>, WORK=<existing pass folder outside the repository>,
> ANTARES_REFS=<reference folder>, STATUS_LOG=<WORK>/status.log. Pick up the first unfinished handoff and show the saved model in Blender after each geometry pass.

The photographs carry plates and photo codes, so they and the judging packets stay outside the repository; nothing here names the
maker or model of the car. `tools/` holds the camera fit, matched renders, pair sheets, grids, overlays and the receipt stamp and
check the agents use.
