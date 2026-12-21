# Contributing to samt

## Setup and tests

You need Python 3.12 or later and [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run pytest
uv run pytest --runslow   # adds the parity test, which runs the suite twice over and takes minutes
```

Tests never call a live model. A test that needs a model's answer replays a real
response that was recorded once into `tests/fixtures/`. To record a new one,
run only the recording tests, with your own key, at your own cost:

```sh
SAMT_RECORD=1 uv run pytest tests/golden -k record -s
```

Then commit the recording with the test that reads it. If a change moves a
golden project's expected report on purpose, rewrite the expected files with
`SAMT_GOLDEN_UPDATE=1 uv run pytest tests/golden` and read the diff before you
commit it. Every bug fix comes with a test that fails without the fix.

## The one rule

A model proposes and code judges.

- A model may propose a claim, with evidence of a declared type.
- Only `src/samt/verifier.py` decides VERIFIED, UNVERIFIED or CONTRADICTED,
  and no model is anywhere in its path. It must not import `proposer.py` or
  anything else that calls a model.
- The evidence types are a closed list: `file_exists`, `contains`,
  `test_passes`, and `sealed_test`, which only code builds. Pydantic rejects
  any other evidence before verification starts.
- No claim carries a confidence, a score or a probability.

## The boundaries

Each file under `docs/boundaries/` holds the rules for one part of samt.
Read it before you change the modules it names.

| Boundary file | Read it before you touch |
|---|---|
| `docs/boundaries/agents.md` | `agents.py`, `findings.py`, `baseline.py`, `samt agents`, the goal's principles |
| `docs/boundaries/commands.md` | `verifier.py`, anything that starts a process, `models.RUNNERS` |
| `docs/boundaries/consent.md` | `trust.py`, `ledger.py`, `setup.py`, `samt pause`, `env.py` |
| `docs/boundaries/coverage.md` | `proposer.tool_schema`, `Proposed.merged`, the report's criteria count |
| `docs/boundaries/doctor.md` | `doctor.py`, `proposer.probe` |
| `docs/boundaries/draft.md` | `draft.py`, the `guard:` rule |
| `docs/boundaries/grounding.md` | the proposer's gate (`admit_claim`, `_prune`), `contains` anchors |
| `docs/boundaries/history.md` | `history.py`, `cli.record`, `cli.staleness` |
| `docs/boundaries/hooks.md` | `hooks.py`, anything that writes `.claude/settings.local.json` |
| `docs/boundaries/init.md` | `init.py`, `notes.py` |
| `docs/boundaries/investigation.md` | `deep.py`, `reads.py`, `verifier.lapse` |
| `docs/boundaries/lane.md` | `lane.py`, `samt lane`, `Report.lane`, watching for drift in `samt setup` |
| `docs/boundaries/mcp.md` | `server.py` |
| `docs/boundaries/measure.md` | `measure.py`, `samt measure`, `proposer.resolution`, `src/samt/goldens/` |
| `docs/boundaries/next.md` | `instructions.py`, `samt next`, `ledger.Kind` |
| `docs/boundaries/observation.md` | `deep.observed`, `models.Observation` |
| `docs/boundaries/probe.md` | `bearing.py`, `replica.py`, `verifier.discount` |
| `docs/boundaries/providers.md` | `providers.py`, `gemini.py`, `proposer.make_client` |
| `docs/boundaries/screens.md` | `screen.py`, how a screen is shaped and printed |
| `docs/boundaries/sealed.md` | `seal.py`, `vault.py`, `SealedTestEvidence` |
| `docs/boundaries/sync.md` | `sync.py`, `loader.strip_derived` |
| `docs/boundaries/watch.md` | `watch.py`, `chat.py`, `tree.py`, `views.py` |

## Pull requests

Open them against `main`, with the suite green.

Report a security problem privately, as `SECURITY.md` says, never in a public issue.
