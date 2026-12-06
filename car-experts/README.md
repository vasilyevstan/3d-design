# Car experts

Reusable agents and a process for designing **3D-printable car models** in Blender that look like the real car and not a
toy. They copy the panel that built the 747 ([`../aircraft-experts/`](../aircraft-experts/)) and were set up for
[`../Antares/`](../Antares/) in round 18, after a round of analysts, judges, scores and calibration produced numbers
instead of a recognisable car (see `LESSONS.md`).

| Agent | Role | Model |
|---|---|---|
| [`car-lead`](agents/car-lead.agent.md) | main driver: reviews piece by piece against the photographs, writes binding rulings with numbers, gates and fallbacks; gives the final accept | claude-opus-5.5 |
| [`car-challenger`](agents/car-challenger.agent.md) | printability (P2S), gate logic and negative controls, photo registration, docs against evidence | gpt-6.2-sol |
| [`car-defender`](agents/car-defender.agent.md) | likeness and regression guard: protects what already reads right, ranks fixes by visible likeness per effort, what not to add | gpt-6.1-sol |
| [`car-shape-critic`](agents/car-shape-critic.agent.md) | shape sceptic: matched-photo pairs, two-sided outlines, profiles as curves, proportions, toy cues, in mm | claude-sonnet-5.5 |

The builder is the main Copilot session. It runs the panel, implements the lead's final ruling in the model's build
script, runs the gates, publishes and shows each candidate in the live Blender. The four reviewers are four separate
contexts from two model lineages (Claude, GPT); independence is per context.

```
brief -> lead || challenger || defender || shape-critic   (independent reviews)
      -> lead ruling -> challenger, defender, shape-critic challenge the plan
      -> lead final ruling -> builder builds (gates, negative controls, review packet)
      -> validation (VERDICT + three differences each; it opens the next candidate) -> publish -> owner
```

Read with the agents:
- [`PROCESS.md`](PROCESS.md): the binding rules P1-P10: panel, loop, evidence, gates, inherited fails, veto, publish.
- [`LESSONS.md`](LESSONS.md): what the car taught.

## Install

```bash
cp car-experts/agents/*.agent.md ~/.copilot/agents/
```

If a session cannot call a custom agent directly, the builder starts a general-purpose agent with the agent file as its
prompt and the model from the file's frontmatter.
