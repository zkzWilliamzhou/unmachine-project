---
name: writing-guidelines
description: Use when reviewing README text, docs, CLI help or error messages. Enforces concrete, direct documentation with stable machine-readable contracts.
---

# Writing guidelines

Adapted from the published description of `vercel-labs/agent-skills`
`writing-guidelines`. Rules selected for a small offline CLI:

1. Titles are user-shaped and sentence case. Say what the reader can do.
2. Open with the outcome, not the background. Put TL;DR first.
3. Banned words: `easy`, `simple`, `quick`, `just`, `seamless`, `powerful`,
   `revolutionary`. They hide cost instead of describing it.
4. Active voice. Name the actor and the command.
5. Code blocks carry a language tag. Keep lines under 100 characters.
6. Every command example must be copy-paste runnable. No `<placeholder>`
   tokens that a shell would reject, unless the surrounding text says they
   are placeholders.
7. Error messages state what happened, why, and the exact flag to fix it.
8. Document limits before features on any page that makes a safety claim.
9. Machine output gets its own section with stable field names and exit codes.
10. No invented benchmarks, user counts, logos, or star counts.

Apply `stop-slop` after this file. The two skills check different things: this
one checks structure, `stop-slop` checks prose rhythm and honesty.
