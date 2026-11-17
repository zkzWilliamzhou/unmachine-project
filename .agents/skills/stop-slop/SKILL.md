---
name: stop-slop
description: Use when writing README text, docs, comments, or CLI output strings. Removes machine-written tells and scores prose before it ships.
---

# Stop slop

Adapted from published descriptions of the `stop-slop` skill collections.

## Score every paragraph, 1 to 10, on five axes

| Axis | Question |
|---|---|
| Directness | Does it state the fact, or announce that it will? |
| Rhythm | Do sentence lengths vary, or does it read like a metronome? |
| Trust | Does it respect the reader's intelligence? |
| Authenticity | Would a person write this to a colleague? |
| Density | Can any words be cut? |

Below 35/50: rewrite. Do not soften this threshold to protect a draft.

## Cut on sight

- Throat-clearing openers: "In today's rapidly evolving landscape", "It's worth
  noting that", "Let's dive in".
- Vague declaratives: "This is not just a tool, it's a paradigm".
- Binary contrasts as filler: "It's not X, it's Y" when X is a strawman.
- Negative listings: "not slow, not complex, not opinionated".
- Dramatic fragmentation and the narrator-at-a-distance voice.
- Adverb piles, business jargon, emphasis crutches ("truly", "powerful",
  "seamlessly", "revolutionary").
- Em dashes used as punctuation. Use a comma, a colon, or a full stop.
- Meta-commentary about the writing process.

## Hard rules for this repo

1. Active voice. Name the actor.
2. No claim without a command or a source next to it.
3. CLI output strings are short, factual, and free of exclamation marks.
4. Error messages state what happened, what to do, and the exact flag to use.
5. README says what the tool cannot do before listing what it does well.
6. Never write "simple", "easy", "just", or "quickly" in user-facing docs.
7. No invented benchmarks, user counts, testimonials, or star counts.
