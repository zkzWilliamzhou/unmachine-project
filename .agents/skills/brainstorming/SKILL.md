---
name: brainstorming
description: Use before any new feature or project design. Forces the design to be classified, grilled, and written down as a falsifiable spec before any implementation begins.
---

# Brainstorming

Adapted from the public description of `obra/superpowers` `brainstorming`.

## Classify the work first

- **Spike**: feasibility question. Timebox it. Output is an answer, not a design.
- **Bounded**: change inside an existing codebase. Output is a small spec naming the
  seam that changes.
- **Architectural**: new project or large restructure. Output is a spec, a workflow,
  and an explicit list of things we are NOT building.

## Rules

1. Ask one question at a time. Offer a recommended answer with each question.
2. Do not start coding until the design is written down and the user (or the
   manager role) has accepted it.
3. Write down rejection criteria: what evidence would make us abandon this idea.
4. Look for prior art before claiming novelty. A novelty claim is a hypothesis,
   not a fact. If a close competitor exists, say so and pivot or narrow.
5. Keep the spec short enough that someone with no project context can follow it.
6. YAGNI. Every feature must earn its place against a named failure mode.

## Output

`PLAN.md` containing: problem, non-goals, falsifiable novelty statement, threat model,
minimum viable slice, acceptance tests, and rejected alternatives with reasons.
