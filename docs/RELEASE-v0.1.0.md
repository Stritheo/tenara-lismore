# Release v0.1.0: first slice and full first package

Written 13 December 2026 (AEDT) by Claude Code, claude-opus-5-5, effort high. Internal working material.

## Version and provenance

Model 0.1.0, seed 20220228, cohort hash `6701b36e418db14e1733f44c320bcbd4f36f7e10e77f76f2c23d661695f436b0`, 120 runs. Input and output checksums for every file are in `release/v0.1.0/manifest.json`. Key outputs:

| File | SHA-256 |
|---|---|
| `release/v0.1.0/Tenara-Lismore-simulator.html` | `7913d9aa884c65998debd3536e7c5194ef63e70e0fc262aef1225a99df3e2666` |
| `release/v0.1.0/Tenara-Lismore.pptx` | `e558bad559079799920f141e119397f8319fa1fb1f0c0f92f1307babd10fec3d` |
| `release/v0.1.0/scenario.csv` | `884066b094e7d25e1a8500d3f0214afebab7d459df4d0eddc13aa7f3e341dcdf` |
| `release/v0.1.0/data/ledger.csv.gz` | `a9eaa29607b15c7e39f004f951044d4edd75f7ccc8c1fd1899258e9b28cbd0a0` |

## Scenario definitions

| Event | Meaning here | Official layer |
|---|---|---|
| F10 | Synthetic level 10.3 m standing in for the 10% AEP | Unavailable |
| F100 | Synthetic level 12.4 m standing in for the 1% AEP | Unavailable |
| F200 | Synthetic level 13.0 m standing in for the 0.5% AEP | Unavailable (0.2% not relabelled) |
| REPLAY | Synthetic 14.2 m on day 0 and 11.6 m on day 30, one recovery history | Unavailable |

Policies: baseline (existing cover, ordinary hardship); hardship-only (automatic six-month pause); Tenara opt-in (25% take-up); Tenara opt-out (10% opt out); opt-in with adverse selection. Designs: accommodation for every displaced pathway or for rebuild and relocation only; the post-sale shortfall settled by the insurer, waived by the lender or retained by the household. All terms and rates are illustrative and user-set in `model/lismore_sim.py`.

## Measured test results (13 December 2026)

- Starter self-test `inputs/starter/check.py`: PASS, 5 cases.
- Starter comparator on the implementation's own export (`data/oracle-actual.json`): PASS, 5 cases.
- Unit tests `tests/test_model.py`: 22 pass. They cover the oracle through model functions, partial and duplicate cover, the cap and the 52-week limit, upside equity, the fixed cohort and both filters, determinism and stable ids, unknown and unaffected states, identical physical outcomes across 30 policy, design and price variants per event, opt-outs receiving nothing, zero damage, missing floor, the second flood (one exit claim key per home), payer variants, settlement not erasing default, ledger-to-outcome-to-summary reconciliation on all 120 runs, zero premium, zero enrolment denominators and the no-channel-difference sensitivity.
- HTML against `scenario.csv` (`tools/verify_html.cjs`): 1,512 displayed figures checked across 4 events, 3 designs and 3 policy pairs; 0 mismatches.
- Offline HTML in headless Chromium from `file://`: no console errors, no network requests; controls, dot clicks, arrow keys and Enter checked by script.
- Rebuild determinism: two builds byte-identical for data, CSV and HTML; run ids identical.
- Slides: rendered to PDF with LibreOffice and inspected for clipping; one overflow found and fixed. Not opened in desktop PowerPoint.
- Video: H.264, 1600 by 900, 37 seconds, produced headless. Not played on a Mac.

## Gaps

1. No official flood layer, no verified ground or floor levels, no Census check of the synthetic density.
2. CBA's share is a reported figure (R); the APRA workbook is unread.
3. The insured share is a national figure for high-risk homes used as a Lismore-wide proxy.
4. Take-up, accommodation cost and availability, hardship behaviour and land values are illustrative; results that rank the designs depend on them.
5. The hardship-only design leaves 240 households worse than baseline on closing debt in the replay, because paused interest is capitalised. That is a model result to discuss, not a defect.
6. Fonts: the Archivo subset from the Tenara site is bundled; glyphs outside it fall back to system fonts. Slides name Archivo; machines without it substitute.
7. No independent review (judge or cross-vendor) has read this release.
