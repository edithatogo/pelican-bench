# Source admission candidates

These files are a review queue, separate from the accepted source registry and
rights ledger. A documented upstream licence and verified bytes permit inspection
of a candidate; they do not record independent benchmark admission or establish
model execution, human validation or release eligibility.

`licensed-history/manifest.json` retains the exact MIT scope, source revisions and
file hashes for six upstream SVGs. Its `admission_status` remains
`pending-independent-review` and `release_eligible` remains false. Keep the included
copyright and permission notice with the original bytes. The candidate analysis
records all static-profile outcomes, including rejection, without changing the
accepted ledger or historical fixtures.

Promotion into `data/derived` requires a compatible, explicitly reviewed ledger
decision. `scripts/check_rights.py` rejects these observations as an unregistered
source until that decision exists. A candidate cannot change its own admission
status to make the analysis script approve it.
