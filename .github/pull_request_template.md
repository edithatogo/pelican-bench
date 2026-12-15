## Change summary

Explain the concrete problem, why it matters and the resulting behaviour.
Identify what users or maintainers will observe after this change.

## Related issues and scope

Link the Conductor track/phase/work package and related issues. Identify affected
contracts and any work that remains open; use closing keywords only for satisfied
acceptance criteria.

## Verification

Record commands, actual outcomes and the reviewed commit. Name unavailable or
deferred lanes and link retained evidence where useful.

## Research, security and compatibility

State scoring, rights and protocol effects, remaining external gates and any
rollback consideration. Use "none" where applicable and explain why.

## Documentation

Link the instructions or reference material updated for this change. If no
documentation change is needed, explain why existing guidance remains accurate.

## Before integration

- [ ] Focused checks and `uv run --locked --extra dev bash scripts/harness.sh` have run; outcomes and unavailable optional lanes are recorded.
- [ ] Generated views were regenerated from authoritative metadata, or no such metadata changed.
- [ ] Tests, coverage, typing, lint, prose, security and protocol-lock gates were preserved.
- [ ] User and contributor documentation matches the resulting behaviour.
- [ ] Score-affecting changes include before/after evidence and comparability notes, or this change does not affect scores.
- [ ] No secrets, sealed tasks, private participant records or rights-restricted source media are included.
- [ ] Material changes received independent review, with findings resolved and any agent role identified.
- [ ] Required hosted checks, coverage and relevant dependency results have been verified on the final head.
- [ ] Remaining empirical, participant, permission and release requirements remain explicit.
