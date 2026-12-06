# Aircraft experts

These are reusable agents and a skill for designing **3D-printable aircraft models** in Blender, so that they look like the real aircraft and not a toy.
They were built from the Boeing 747 work in [`../Boeing747/`](../Boeing747/), candidates c10–c21, and can be used for any future plane.

| Agent | Role | Model |
|---|---|---|
| [`aircraft-lead`](agents/aircraft-lead.agent.md) | main driver: reviews piece by piece, writes binding rulings with numbers, gates and fallbacks; gives the final accept | claude-opus-5.5 |
| [`aircraft-challenger`](agents/aircraft-challenger.agent.md) | printability, sliced G-code, fits, gate logic and negative controls, costs, docs against evidence | gpt-6.2-sol |
| [`aircraft-defender`](agents/aircraft-defender.agent.md) | likeness to the real airframe, deliberation, realism per print cost, what not to add | gpt-6.1-sol |
| [`aircraft-shape-critic`](agents/aircraft-shape-critic.agent.md) | shape and detail challenger: five-view overlays, profiles as curves, part proportions, toy cues, in mm | gemini-4-neon |
| [`aircraft-builder`](agents/aircraft-builder.agent.md) | implements the ruling in the Blender build scripts and runs the full pipeline with gates and controls | default |

The conductor is the main Copilot session, driven by the [`aircraft-model` skill](skill/aircraft-model/SKILL.md).
It writes the brief, dispatches the agents, keeps the flow moving and publishes.

Four model families (Anthropic, two OpenAI generations, Google) review every candidate, so no single model's blind spot decides a shape.

```
brief -> lead || challenger || defender || shape-critic   (independent reviews)
      -> lead ruling + plan -> challenger, defender, shape-critic challenge the plan
      -> lead final ruling -> builder (pipeline, gates, negative controls)
      -> lead + challenger + defender + shape-critic validate -> fixes -> publish
```

Read these with the agents:
- [`PROCESS.md`](PROCESS.md): the loop, evidence rules, finding format and verdicts.
- [`LESSONS.md`](LESSONS.md): what earlier aircraft taught.

## Install

Copy the agents and the skill into your Copilot home:

```bash
cp aircraft-experts/agents/*.agent.md ~/.copilot/agents/
mkdir -p ~/.copilot/skills/aircraft-model && cp aircraft-experts/skill/aircraft-model/SKILL.md ~/.copilot/skills/aircraft-model/
```

In a new session, ask for an aircraft model, for example "build a printable 1:400 DC-10 using the aircraft experts".
The skill loads the playbook, and the agents are then available as custom agents.
If a session cannot call a custom agent directly, the conductor runs a general-purpose agent with the agent file as its prompt and the model from the
file's frontmatter.
