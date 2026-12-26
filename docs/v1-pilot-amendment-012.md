# Amendment 012: accept and refreeze Native mutation discrepancies

Date: 2026-12-27 (Australia/Brisbane). Status: accepted. Supersedes: r11 (amendment 011) for the native-replay acceptance rule only.

Velma annotation: Dylan approved accepting/refreezing the Native mutation discrepancies. Public repo only.

The three retained native mutants in `scripts/replay_native_mutants.py` (`DEFAULT_MUTANTS`) repeatedly classify as `unqualified-native-outcome` (repeatable, but neither killed nor survived under the witness rules). That classification is now accepted for exactly those three mutants, recorded in the receipt as `accepted_discrepancies`, so a complete, repeatable replay can pass. Baseline failures, infrastructure errors, non-repeatable outcomes, and unqualified outcomes for any other mutant still fail.
