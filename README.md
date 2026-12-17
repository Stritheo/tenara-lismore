# Tenara | Lismore simulator

Model: claude-opus-5-5, effort high. Version 0.1.0, 13 December 2026 (AEDT). Internal working material: not for external reliance or distribution.

The same 1,000 synthetic CBA-eligible owner-occupier mortgages in Lismore, the same synthetic floods, five policy designs: baseline (existing cover and ordinary hardship), hardship-only, Tenara opt-in, Tenara opt-out and opt-in with adverse selection; crossed with two accommodation designs and three shortfall payers. 120 runs, one ledger.

## Open it

No server, no network. On the Mac, after cloning or copying the release:

```
open release/v0.1.0/Tenara-Lismore-simulator.html
```

Or double-click the file. Everything (fonts, base map, data) is inside the one HTML file.

- Choose the flood, policy A and policy B, the accommodation design and who bears a post-sale shortfall.
- Exposure view: each eligible home by state (flooded over floor, dry with access cut, floor unknown, unaffected). Other lenders' homes in pale grey.
- Difference view (`D`): each home better, worse or the same under B than A.
- Click a dot, use the arrow keys and Enter, or the two worked-journey buttons, to open a household's outcomes and timeline under A and B, each step tagged with its evidence basis.

## Release contents (`release/v0.1.0/`)

| File | What |
|---|---|
| `Tenara-Lismore-simulator.html` | The offline demonstration |
| `Tenara-Lismore.pptx` | Nine editable 16:9 slides built from the outputs |
| `Tenara-Lismore-walkthrough.mp4` | 37-second H.264 screen recording of the HTML |
| `maps/*.png` | Static maps: four severities, two difference views |
| `scenario.csv` | One row per run: every aggregate shown anywhere |
| `sensitivity.csv` | Take-up, cap, premium, no channel difference, insured share |
| `assumptions.csv`, `sources.csv` | The assumption and source registers with status |
| `data/ledger.csv.gz`, `data/outcomes.csv.gz` | Household ledger and outcomes for all 120 runs |
| `data/cohort.csv`, `data/hazard.csv` | The synthetic cohort and its exposure per event |
| `data/oracle-actual.json` | The starter oracle's cases run through the model's own functions |
| `manifest.json` | Run ids, seed, cohort hash, git SHA, parameters, input and output checksums |

## Rebuild

Python 3.11 or later (standard library) for the model and tests; python-pptx 1.0.2 for the slides; Node with Playwright and Chromium for the maps, the HTML check and the video; ffmpeg for the MP4.

```
./build.sh
```

Unchanged inputs give byte-identical data, CSV and HTML and the same run ids (checked 13 December 2026).

## Layout

`inputs/` the handover and the unchanged starter pack; `model/` cohort, hazard, simulation, ledger and build; `web/` the HTML template and bundled fonts; `slides/` the PowerPoint builder; `tools/` renders and browser checks; `tests/` acceptance tests; `docs/` decisions and release notes.
