---
name: agent-skills-format
description: Use when creating or reviewing a SKILL.md file. Defines the minimal Agent Skills frontmatter and directory layout used by this repository.
---

# Agent Skills format

Adapted from the public `anthropics/skills` README. This file documents a
format, not an executable capability.

A skill is one folder containing a `SKILL.md`. Optional scripts and reference
files may sit beside it. The file starts with YAML frontmatter:

```markdown
---
name: my-skill-name
description: What it does and exactly when to use it.
---

# My Skill Name
Instructions, examples, and guidelines.
```

Required frontmatter fields:

- `name`: unique, lowercase, hyphens for spaces.
- `description`: complete sentence covering both the action and the trigger
  condition. A vague description means the skill never loads when it should.

Rules for this repository:

1. One concern per folder. Do not create a skill that is a whole workflow.
2. Instructions must be short enough to read in one sitting.
3. Never put credentials, host paths, or generated output into a skill.
4. A skill is documentation. It must not require execution of third-party
   scripts to be useful.
5. Attribution lives in `ATTRIBUTION.md`. Adaptations are not verbatim copies.
