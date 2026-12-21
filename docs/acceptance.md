# Observed acceptance evidence

Seed 0, 24 synthetic ticks, terrestrial profile, severity 1 for fault cases. These are arbitrary dimensionless parameters and results, not occupied-habitat recommendations.

| Case | Observed reference result |
|---|---|
| A Nominal | Ten separately scoped inventory/accounting witnesses reconciled and zero resource-deficit ticks. |
| B Atmospheric and water loss | Both leak events detected in the modeled ledger; water recovery fell. Buffers covered water demand in this fixture, so zero water-deficit ticks is not a universal guarantee. |
| C Agricultural failure | Modeled production fell; the reserve incurred one deficit tick. |
| D Blackout | Thirteen unresolved critical deficit ticks. Essential demand remained unmet in the arithmetic, and 17.66 discretionary energy tokens were shed. |
| E Redundancy | Independently failing one route caused no logical essential outage. The shared-bus fault caused two outage ticks despite nominal redundant paths. |
| F Circular stock | 11.67 external input tokens and 7.46 loss tokens in the chosen fixture. No perpetual closed loop claimed. |
| G Economic independence | Identical allocation traces at ANC 0 and 100,000. Economic balances are not inputs to essential allocation. |
| H Recovery | One team used all four fictional repair credits. Bus and route repaired in their windows; storage remained unresolved. |
| I Integrity | Five bad requests and a fabricated authority flag were refused. |
| J Replay | Same-runtime canonical result bytes match; independent replay does not rewrite the journal. |

Reproduce using `python -m phihabitat.acceptance` and the test suite. This is a transparent deterministic scenario study, not a universal feasibility proof. Unit tests separately exercise extreme inputs, sensor disagreement and availability, storage limits and numerical structure assumptions.

Browser reproduction (optional): after building, run `python studio/tests/browser_integration.py /path/to/trusted/chromium` with local Playwright. It drives the actual local engine (not a mock), including the blackout, nine keyboard-accessible tabs, original-byte export and explicit replay. Tests do not assess a physical phone or WaveLab.

The first integrated renderer attempt preceded the production build and found no index. The sequential retry reached the UI but exposed an ambiguous computed label on the nested fault selector. The selector now has an explicit accessible name; the browser check still requires the same fault, exactly nine tabs, a real computed deficit and byte-exact replay.

Independent audit: clone the recorded exact main SHA into a clean workspace; verify git rev-parse HEAD. Install from the Studio lock without running lifecycle scripts, build the Studio before the Python suite, run both unit suites and the A–J CLI, and optionally run local Z3 and the actual browser check. Compare replay under the same runtime and preserve mismatches. Test-only hosted CI has no secrets, hardware controls or deployment.

Repository audit: the main branch reported protected=false with no active branch rules at inspection. Gate order was enforced procedurally by checking the expected current base, exact publication head, branch and PR workflow results, normal merge and post-merge CI. No rules or repository permissions were added or changed.

The optional `python -m phihabitat.acceptance --matrix` also executed 126 combinations (six profiles × seven faults × three severities, each 128 ticks). Every case produced a verified finite accounting receipt. That includes deficit cases: a valid receipt is not a successful habitat outcome.
