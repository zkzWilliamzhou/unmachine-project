---
name: grill-me
description: Use when a plan, research claim, or agent deliverable is about to be accepted. Relentlessly interrogate it until every branch of the decision tree is resolved or explicitly marked unknown.
---

# Grill me

Adapted from the public description of `mattpocock/skills` `grill-me`.

Ask one question at a time, with a recommended answer. Do not move on until that
branch is resolved. For this project the mandatory branches are:

1. **Existence**: does this function already exist? Name the closest repo and URL.
2. **Evidence**: is that repo real? Verify it independently; reject uncited claims.
3. **Harm**: what concrete, expensive thing goes wrong without this tool?
4. **Honesty**: what can this tool NEVER prove? Write it on the first screen of the README.
5. **Falsifiability**: what input would make the tool give a wrong answer?
6. **Activation**: can a stranger get a result in under 30 seconds, offline?
7. **Safety**: can the tool delete data, execute untrusted input, or leak secrets?
8. **Metric**: are we optimizing a vanity number or a behavior someone repeats?

A deliverable fails the grill if any branch is answered with enthusiasm instead of
evidence. Send it back. Do not soften the verdict to keep the schedule.
