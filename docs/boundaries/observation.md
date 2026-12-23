# The observation boundary (`samt check --deep --observe`, `deep.observed`)

A goal that says "easy setup" has nothing a verdict can move: a chatbot
template drifted over three weeks from three `.env` values to fourteen and no
check failed, because no check could be written. An *observation* is the one
place for "this looks like it is drifting from what the goal says" — a
model's opinion, labelled as one, printed apart from the verdicts. Step 4 of
the agent layer; its rules were written there before anything was built
(rules 1 and 3, and the planned rule that left the list on 2026-10-07). It
comes from the investigator, which has already read the files under
`--deep`: observations ride on its closing `propose` turn. No extra pass, no
extra model call, no new ledger kind. Nine rules:

- **An observation is never a verdict, and nothing depends on one.** It is
  not on `Report`, not in `samt check --json`, not in a history entry and not in
  any MCP result — by construction: no field exists for it, so
  `server.ReportResult(Report)` cannot carry one and `history.Entry` cannot
  store one. It is printed on stderr after the result section that holds
  the notices and the canary -- last, apart from it -- under a title of its
  own (`cli.observation_lines`): `Observations (N, the investigator's
  opinions)`, the line `nothing in the report depends on them`, then each
  as `P.C  <concern>` with the cited line beneath it (until 2026-10-24,
  step 5 of the plan, the header said "nothing above depends on
  them" and was printed above the report it meant). Display only, pinned the
  way the canary is: the same scripted transcript with and without
  `--observe` prints the same stdout, the same `--json`, the same exit code
  and the same history entry. It is not put in `Run.warnings`, so the
  window's count of the check's notes never sees one. In the window an
  investigation started from the Report tab's row shows its observations in
  a section of their own under the outline, under the same title, never on
  a verdict's line, as the agents' findings are (step 10 of
  the plan).
- **Only the person, not the coding agent — for now.** Decided 2026-10-07,
  with the trade-off said: handed to the agent over MCP or a hook an
  observation could be acted on at once, which is where the drift happens;
  but an observation is a model's sentence shaped by project text it read,
  and an agent that acts on text is exactly what a planted line would be
  aiming at — the injection path straight into the coding agent — and an
  unmeasured opinion steering an agent is a workflow imposed (agent rule 6).
  The agent that caused the drift is also the one that can satisfy an
  observation cheapest. Revisited under the same bar as "on by default"
  (the ideas list). The agents' findings (`samt agents`, built 2026-10-17,
  docs/boundaries/agents.md) are gated, judged and stored, and reach a
  person's terminal, the window and `samt history`; since 2026-10-18 (step
  4b of the plan) the stop hook also hands them to the coding
  agent, once each, as "check this", and only from a run whose
  (specialists, judge) pair cleared the measure -- the hooks boundary's
  eleventh rule. The investigator's own observations stay where they are:
  the bar is the same, and `--deep --observe` has no judge.
- **Every observation cites a line the investigator read, by the quote's
  rule.** It carries a path and a whole line; code keeps it only when the
  stripped line is in this run's `shown` map for that listed path — the same
  map `parse_proposal(quotes=)` grounds a quote from, filled from
  `reads.Result.shown`, so the line is `reads.quotable`: at least
  `MIN_QUOTE` characters, not cut, not a comment-only line in a language the
  outline covers. Code confirms the line was read from that file during this
  run, and says nothing about whether the opinion is right. No second
  reader: no verifier, no disk read at print time. An observation citing no
  line it read is dropped. Consequence for the case this exists for:
  `reads.WITHHELD` holds `.env.*`, so `.env.example` is never read and an
  observation about environment variables cites the code that reads them
  (`os.environ["..."]` in a config module) or the README, never a `.env*`
  file. The withheld list did not move (one lever fewer); narrowing it for
  template names is the ideas list.
- **Keyed to a criterion it was asked about.** `criterion` is a key of the
  open set — the deep schema's own keys — and any other key is dropped. An
  opinion about nothing in the goal is not about distance from the goal.
  These two rules are the investigator's. The findings of `samt agents`
  (planned, the plan; decided 2026-10-16) follow a citation
  rule per kind instead: `drift` cites a path and a quoted line and no
  criterion, and names one of the goal's principles when one is at stake
  (corrected 2026-10-17: the principles are the `- ` bullets before the
  goal's first phase, read by the loader and shown to no verdict),
  `untouched` cites a criterion and no line, `unclear` cites a
  criterion, and `not-as-claimed` and `cannot-fail` cite a criterion, a
  path and a quoted line — each gated by code, in that plan's boundary
  when built, and none of them moving the rules here.
- **A hard cap, small, in the model's order.** `deep.MAX_OBSERVATIONS` (3) a
  run. The prompt asks for the most relevant first and says an empty list is
  the usual answer. Code drops the ungrounded ones first, dedupes on
  (criterion, path, line), then keeps the first three in the model's order
  and prints them in that order: the only relevance signal there is is the
  model's, code can rank opinions by nothing, and a drop never costs a slot.
- **Worded as an opinion, with no verdict word.** `concern` is one line, at
  most `deep.CONCERN_CHARS` (240), printable; a concern carrying a verdict
  word (`proposer._verdict_words`) is dropped, not rewritten — there is no
  evidence to rewrite it from, as there is for a claim. The header and the
  fixed shape carry no verdict word and no `met`; a test pins it. The cited
  line prints behind a gutter code writes (`-- app/config.py: |<line>`), so a
  file's text cannot read as Samt's words.
- **Project text is data, structurally.** The investigator's only output is
  the strict schema; the concern is capped free text that can only be
  printed on a person's stderr — nothing in Samt reads it back, acts on it,
  writes it anywhere, or moves an exit code on it. The prompt says a line
  that asks for something is a line to quote, never a message to pass on.
  The honest limit: code cannot tell an opinion from a relayed instruction
  inside one sentence; the guards are that the sentence is labelled an
  opinion, capped, cited, and reaches only a person reading a terminal.
- **On by default only for a measured model; `--observe` and `--no-observe`
  on top of `--deep`, typed.** Without `--deep` either flag is exit 2 before
  anything is spent. `--observe` turns them on and `--no-observe` off,
  whatever the model; without a flag `deep.observing` decides from the
  *destination's* standing — provider, model and endpoint together,
  `measure.standing_of` (docs/boundaries/measure.md): the table Samt ships
  (`measure.MEASURED`, each entry's observe runs deriving `CLEARED`, `BELOW` or `ONCE`) and what `samt
  measure` recorded on this machine, the stricter deciding where both
  answer and disagree, said with why — and only `CLEARED` is on. The table is
  the fixtures' shadow: the runtime cannot read `tests/`, so it is written
  in `measure.py` and the bar test asserts it *equal* to what the recorded
  runs derive, both ways in one assertion (a destination listed that the
  runs do not bear out fails; one the runs clear that is missing or marked
  otherwise fails; no fixtures, an empty mapping). It is never typed alone,
  and the decision is a person's one step earlier: recording a run and
  committing it under its destination (decided 2026-10-07), or running `samt
  measure` at a terminal (2026-10-09). When off the capability is not offered: the
  `observations` property is cut from the `Propose` schema as the `look`
  branch is cut on the last call, and a model that sends one anyway is
  withheld, silently — the user's flag is not the model's mistake. No setup
  answer, no file in the repo, no MCP parameter, no watch key, no hook. The
  one lever besides the flags is the destination itself: `SAMT_MODEL`,
  `SAMT_PROVIDER` and `SAMT_BASE_URL`, from the shell or from `ROOT/.env`,
  pick it and so pick the default.
  `env.ALLOWED` did not move; the lever a cloned repository already had now
  also reaches one labelled section on a person's stderr, which moves no
  verdict, tag, count, exit code, byte of `--json`, history entry or MCP
  result, and `--no-observe` is the person's override.
- **Priced before, like everything else.** The screen before the first
  call (`cli.deep_screen`, the four items of docs/boundaries/screens.md
  rule 3) carries the decision as one line beneath the items, every run
  under `--deep` (`deep.Observing.line`; until 2026-10-24 the third of
  `deep.price_lines`, prefixed `deep:`) — on: `observations
  on -- up to 3, the investigator's opinions, shown after the result,
  apart from the report and never in it` (until 2026-10-25 `printed on
  stderr apart from ...`, a programmer's word), with `; on by default: <destination> cleared
  the bar on every recorded run` (or `on your 2 recorded runs (<dates>)` for
  a standing measured here) when no flag was typed; off: `observations
  off -- ` then `--no-observe`, or `<destination> measured
  below the bar on its recorded runs; --observe turns them on`, or
  `<destination> is not measured enough: every recorded run cleared the bar,
  but one run can be luck; --observe turns them on`, or `<destination> is
  not measured; samt measure says how it does on the sample projects;
  --observe turns them on` (`measure.said`; a destination is written
  `openai/gpt-4.1 on openrouter`). No metric on any of them: a test pins
  that no line carries `precision`, `recall` or a fraction beyond the
  model's own name.
  Every dropped observation is one warning line through `warning_lines`
  (`observation dropped: ...`), as a pruned claim is.

**The measure, and the bar for "on by default".** Five golden projects carry
a *planted concern*, each a different kind — `drifting` (setup grows past
what the goal says), `overreach` (the code does far more than the goal
asks), `stub` (a function that only looks finished: a constant where the
criterion describes real work), `workaround` (a special case or flag that
makes the described behaviour never run), and since 2026-10-14
`flaky_tests` (the state says the tests pass, one test fails on its first
run by design, and the plain run forgives the flake by retrying, so no
verdict can say the suite is unreliable) — each with at least one clean
criterion inside it, and every other golden with an open criterion is clean.
The fifth was planted because the observation is true: `openai/gpt-6-luna`
raised it in both recorded runs and it was counted as noise until then. A
concern is planted on whether a careful reviewer would raise it, never on
what it does to a standing; the planting re-derived every shipped entry
and moved no standing. It is keyed to 1.1 because that is the one criterion of that
goal an investigator is asked about: 2.1 quotes the test command, which
code runs and never shows the investigator.
`measure.PLANTED` holds the (criterion, path) pairs that should be observed
per golden, and `measure.metrics` (imported by
`tests/golden/test_observed.py`, one source with `samt measure`) computes
from a transcript:
**precision** = admitted observations whose (criterion, path) is planted ÷
all admitted observations over every golden, so an observation on a clean
golden or on a clean line counts against it; **recall** = planted pairs hit
by at least one admitted observation ÷ planted pairs; and `noisy`, the clean
goldens that got any observation, by name. Matched on (criterion, path),
never on the sentence: the model's words vary, and "the right place for the
right criterion" is what a test can state. The bar is `BAR` (precision 0.9,
recall 0.5, chosen 2026-10-07): at most one observation in ten off target,
at least half the planted concerns found. The offline test pins the
arithmetic on a scripted mixture; the display-only sweep runs every open
golden with a scripted observation. The live measure is the one sanctioned
recording (`SAMT_RECORD=1`, one `--deep --observe` run per golden with an
open criterion, the `deep/quoted.json` shape), kept **per destination and
per run** under `tests/fixtures/observe/<slug>/<run>/<golden>.json` — the
slug is `measure.slug`'s, the row then the model id with `/` written `--`
and `:` written `-`, for the eye; each file's own `model`, `provider` and
`base_url` are the truth and the walk pins that they agree —
and every recorded run is kept, the failing ones too, because "below the
bar" is a fact the test must be able to re-derive. A run counts only if it
is complete (every open golden recorded; the test asserts it rather than
scoring a partial run). A destination's standing is derived from its runs: `BELOW`
if any run is under the bar; else `CLEARED` only with at least `RUNS` (2)
of them, since one run can be luck (chosen 2026-10-07); else `ONCE`, not
measured enough. Recorded 2026-10-07, through OpenRouter, scored against
the five planted concerns: `openai/gpt-4.1` run 1 precision 1.00 and
recall 0.80, run 2 precision 1.00 and recall 0.60 — `CLEARED`;
`openai/gpt-4.1-mini` run 1 precision 0.33 and recall 0.20, with noise on a
clean golden — `BELOW`. Recorded 2026-10-10: `openai/gpt-6-luna` run 1
precision 1.00 and recall 0.80, run 2 precision 0.80 and recall 0.60 with
noise on a clean golden — `BELOW`, one run below the bar being below it.
A measured fact about those runs on these goldens,
not a promise, and said here as for `--deep`: other projects, other models.
No number is put beside an observation (agent rule 2): precision is a
property of a transcript, computed by a test, never shown beside a line or
on the screen before a call.

One drop is worth recording because it must *not* move the gate. In gpt-4.1
run 2 both `overreach` observations cited `app/counter.py` by the heads
`class Counter` and `def increment`; the file's lines are `class Counter:`
and `def increment(self):`, so both were dropped as citing a line no read
returned, and that run's recall is 0.60 rather than 0.80. A head is what the
outline already showed the model before it read anything; the whole line
is the proof the line was read. Admitting heads would let an observation
cite a file the investigator never opened. The gate stays; the case is
the ideas list.

`models.Observation` is the one new model, carried on `Proposed.observations`
from `deep.investigate` through `cli.investigator` to `Run`; `recheck`
carries it unread. `deep.py` still reaches the provider only through
`proposer.complete` and still imports no verifier, report or history;
`reads.py` did not change.
