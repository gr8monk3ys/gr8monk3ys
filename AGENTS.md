# gr8monk3ys

## How we work

- **Corrections become checks:** a mistake corrected twice becomes a lint,
  type or test whose error names the fix; delete the prose once it lands.
- Simplest correct fix at the root cause, not the smallest diff. Later agents
  copy band-aids.

## Agent skills

### Issue tracker

GitHub Issues on `gr8monk3ys/gr8monk3ys`, via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical roles, label string equal to role name. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.
