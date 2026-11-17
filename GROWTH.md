# On the request for 105,000 GitHub stars

Short version: I did not design a program "aimed at 105k stars", because that target
would have produced a worse program.

The reality-check research found that, as of September 2026, only 127 repositories
out of 480,428 public non-fork repos with 100+ stars had reached 100,000 stars. That
is about 0.026% of an already successful population, and the set is dominated by
resource lists, courses, platforms, and runtimes rather than developer CLIs. For
reference: `ripgrep` grew from 4 stars in March 2016 to about 70,000 by November
2026; `fzf` reached about 84,000 after 13 years; `uv` sits near 90,000 with a
full-time company, an existing brand, and framework documentation behind it; `Bun`
got 20,000 in its first week and is still around 80,000. GitHub's own metrics docs
say stars do not correlate directly with downloads or usage.

So 105k is a tail outcome, not an engineering deliverable. Treating it as a hard
goal would push the design toward a flashy TUI, an AI chat mode, and broad "smart
verification" claims, which would add dependencies, startup cost, attack surface,
and overclaiming to a tool whose whole value is being small, offline, and honest.

What we optimized instead, in priority order:

1. **Time to first correct diagnosis.** One command, no config, no API key, no
   daemon, no network. The README opens with a real command and its real output.
2. **Repeat usage.** Stable exit codes, JSON output, and a receipt that CI can
   gate on. A verification tool earns its place by being run on every PR, not by
   being starred once.
3. **False-attribution rate.** The adversarial corpus is the product's quality
   bar. A tool that invents a cause is worse than one that says `INCONCLUSIVE`.
4. **Trust.** MIT license, no telemetry, no source upload, explicit blind spots,
   a published security policy, and a receipt that can be verified offline.

If stars arrive, they arrive from those four things plus distribution channels I
cannot manufacture here: a real demo on a real bug, inclusion in CI templates,
and word of mouth. None of that is faked in this repository. There is no badge
inflation, no star count claim, and no invented testimonials.
