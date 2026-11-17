# Installed skills: what actually happened

The task asked to install, from GitHub, the `anthropics/skills`, `mattpocock/skills`,
`vercel-labs/agent-skills`, `stop-slop`, `brainstorming` (superpowers), `superpowers`,
and `improve-codebase-architecture` skill collections.

Honest status:

| Requested collection | Marketplace | Runtime registration | What we did instead |
|---|---|---|---|
| anthropics/skills | Not available | Not possible | Read the public README + spec; used the `SKILL.md` frontmatter format |
| mattpocock/skills | Not available | Not possible | Read the public README; adopted `grill-me`, `tdd`, `improve-codebase-architecture`, `codebase-design` discipline |
| vercel-labs/agent-skills | Not available | Not possible | Read the published `writing-guidelines` rules |
| stop-slop | Not available | Not possible | Read published summaries of the scoring rubric and banned patterns |
| obra/superpowers | Not available | Not possible | Read published descriptions of `brainstorming`, `verification-before-completion`, `systematic-debugging` |

Three constraints, stated plainly:

1. The skill marketplace returned no candidate for any of those names, so none could be
   loaded as an executable skill.
2. The sandbox cannot reach GitHub directly (`git ls-remote` returned HTTP 403), and
   we will not execute untrusted third-party skill code even if it were reachable.
   Installing arbitrary GitHub repos as runnable agent code is a supply-chain risk,
   not a shortcut.
3. We therefore vendored **adapted written guidance** into `.agents/skills/` as plain
   `SKILL.md` files following the Agent Skills format (`name` + `description`
   frontmatter). These are documentation for humans and future agents working on this
   repo. They are not executable plugins, and no code from those repositories was
   copied or run.

Each file below is an adaptation written for this project, not a verbatim copy. Original
projects keep their own licenses; we claim no ownership of their text. Sources:

- https://github.com/anthropics/skills
- https://github.com/mattpocock/skills
- https://github.com/vercel-labs/agent-skills
- https://github.com/obra/superpowers
- https://github.com/hardikpandya/stop-slop and https://github.com/tomerose/stop-slop

Vendored files in `.agents/skills/`:

| File | Adapted from | Used for |
|---|---|---|
| `agent-skills-format/SKILL.md` | anthropics/skills | the frontmatter format itself |
| `brainstorming/SKILL.md` | obra/superpowers | design classification, falsifiable spec |
| `grill-me/SKILL.md` | mattpocock/skills | eight mandatory challenge branches |
| `tdd/SKILL.md` | mattpocock/skills | red/green vertical slices |
| `codebase-design/SKILL.md` | mattpocock/skills | deep module boundaries |
| `improve-codebase-architecture/SKILL.md` | mattpocock/skills | structure-only refactor with equivalence proof |
| `verification-before-completion/SKILL.md` | obra/superpowers | fresh evidence for every claim |
| `systematic-debugging/SKILL.md` | obra/superpowers | reproducible failure before a fix |
| `writing-guidelines/SKILL.md` | vercel-labs/agent-skills | docs, help text, error messages |
| `stop-slop/SKILL.md` | stop-slop | removing AI prose tells |

The disciplines that actually governed this build: grill the plan before writing code,
one vertical slice at a time with a red/green test, verify before claiming completion,
review architecture behind a small stable interface, and strip AI tells from prose.
Where they mattered, they produced artefacts you can check: `PLAN.md`, `REVIEW_LOG.md`,
`ARCHITECTURE.md`, and `golden/before/manifest.json`.
