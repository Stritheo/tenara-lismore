# tenara-lismore

A Tenara workload compartment: the Lismore flood simulation, a synthetic, offline demonstration that compares policy designs on one fixed cohort of 1,000 eligible mortgaged homes. Not a calibrated catastrophe model, not a price, not an approval. Under the Tenara Platform operating model, this repository keeps its own rulings, model and outputs; the platform never reads it, and anything going to the platform goes through the platform's intake, placed by Miles.

## Who decides

Miles is the accountable executive and rules by merging. Claude works on branches, pushes only with Miles's approval in the thread, opens pull requests and never merges. Nothing is sent, published or shared outside this repository. Decisions are in `docs/decisions/`.

## Rules

1. The ledger is the source of truth. Every figure in the HTML, CSV, slides and maps is summed from ledger rows by `model/`; the page and the slide builder do no financial arithmetic.
2. Keep evidence, synthetic inputs, design hypotheses and calculated outcomes apart. Every assumption carries a status in `model/lismore_sim.py` (ASSUMPTIONS); every source a status in `model/build.py` (SOURCES). An official layer that is not verified is marked unavailable, never imitated.
3. No real household, customer, loan or counterparty data. Dots are synthetic. Sources are public; nothing confidential is committed.
4. Same cohort and same physical event in every comparison; seed 20220228; stable home ids; common random draws. A change that breaks `tests/` is not merged.
5. Inputs in `inputs/starter/` are the original starter pack, unchanged.
6. Every artefact names the model id and effort that wrote it. Australian English, AUD, Sydney time (AEDT or AEST).

## Build and check

`./build.sh` runs the starter self-test, the unit tests, the model, the oracle comparison, the HTML, the map renders, the HTML-to-CSV check, the slides, the walkthrough video and the manifest. See `README.md`.
