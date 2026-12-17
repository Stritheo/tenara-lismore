# Tenara | Lismore simulation recovery and implementation

**To:** Claude Code  
**Prepared:** 13 December 2026 AEDT  
**Repository:** https://github.com/Stritheo/natcat-total-loss-cover  
**Owner:** Miles / Tenara  
**Status:** Internal working material. Not for external reliance or distribution.

## 1. Purpose and mandate

Recover and complete the interactive Lismore natural catastrophe simulation discussed on 3 December 2026. Miles remembers a map of Lismore with individual home dots. The objective is a defensible, offline demonstration that compares the effects of alternative policy designs on the same 1,000 synthetic eligible mortgaged homes, not a calibrated catastrophe model or a product pricing approval.

This handover is the consolidated instruction. The accompanying `Tenara-Lismore-starter/` directory is the original, unchanged starter pack. Read it as input evidence and acceptance criteria. The historical `START.md` is a Codex launch prompt; use this handover for your Claude Code session instead, while preserving the substantive requirements in the original brief. A finished simulator HTML file has not been recovered. The name previously proposed was `Tenara-Lismore-simulator.html`; it is a search lead, not a confirmed file. You do not require it to begin.

## 2. Repository and recovery before implementation

Work in the existing private `Stritheo/natcat-total-loss-cover` checkout. If the repo is not open or accessible, stop and ask Miles to open it or grant access. Do not create a parallel repo or assume the attached ZIP contains the repository.

1. Read the current repository governance: `CLAUDE.md`, `AGENTS.md` if present, `README.md`, active kickoff, current progress/backlog, `docs/PRD.md`, `docs/SPEC.md`, `docs/TECH.md`, applicable rules/skills and worktree procedures. Repo policy prevails for implementation and approvals.
2. Record the actual HEAD, branch, working tree status and existing worktrees. Inspect relevant local and remote branches, commit history, PRs/issues, prior release outputs and any accessible untracked artefacts for `Lismore`, `simulation`, `simulator`, `2022`, `cohort`, flood mapping and household dot maps. Search for HTML/PPTX and model code as well as the proposed filename. Do not assume missing files were ever built.
3. Identify the existing data, model, geospatial, ledger, test and PowerPoint assets. Reuse the existing approved architecture, model conventions, governance and data pipeline. Determine if this was implemented, partly implemented, or remains a brief. Preserve work already in progress. Do not overwrite or discard it.
4. Report the recovery result, exact file paths and commit(s) if found, and what remains missing. If the simulator exists, open it locally and verify it against the brief before deciding whether to change anything. If no implementation exists, follow the repository's existing intake and worktree process. If an active kickoff conflicts, stop at the governance gate and present the specific decision Miles needs to make.
5. Proceed with permitted local work after preflight, not just a plan. Do not commit, push, open a PR, merge, publish, change access, purchase, or communicate externally without Miles's separate explicit approval and applicable repo gates. Do not send anything on Miles's behalf.

## 3. Inputs (all included)

| File | Role |
|---|---|
| `Tenara-Lismore-starter/BRIEF.md` | Product design, cohort and data contract, full acceptance criteria |
| `Tenara-Lismore-starter/assumptions.csv` | Agreed/synthetic settings, unknown inputs and sensitivities |
| `Tenara-Lismore-starter/sources.csv` | Candidate public sources and verification work; not verified datasets |
| `Tenara-Lismore-starter/worked-cases.md` | Illustrative remediation and voluntary exit cases |
| `Tenara-Lismore-starter/oracle.json` | Five independently specified expected calculations |
| `Tenara-Lismore-starter/check.py` | Standard-library arithmetic comparator and implementation export check |
| `Tenara-Lismore-starter/environment.md` | Original environment guidance; recheck against current repository |
| `Tenara-Lismore-starter/START.md` | Historical Codex launch instruction; contextual, not current launch prompt |

The original pack contains no flood GIS layers, actual lender data, HTML, slide deck or production implementation. Some historical source URLs may be stale. Resolve official source bytes, metadata, dates, licence, spatial coverage, CRS, vertical datum and applicability before using them. Do not silently relabel or upscale a flood extent. Synthetic fixture data is acceptable for the first slice only if visibly labelled. Keep actual evidence, synthetic inputs, policy hypotheses and calculated outcomes separate throughout. No private household-level financial data in the map.

## 4. Design and technical requirements

Make the analytics model and scenario ledger the source of truth. The HTML and slides consume the same model outputs; do not implement separate financial logic in the UI. Continue within the current repo's approved stack, dependency management, data assurance and worktree process. Maintain deterministic seed, stable household IDs, common random draws and a reproducible run manifest. Preserve an auditable path from the map to household-level scenario outcomes and totals.

- One fixed cohort of 1,000 synthetic eligible owner-occupier mortgages in Lismore. Use the same cohort and hazards in every comparison; include unaffected and unknown exposure states and opt-outs. Preserve household agency, existing insurance, and duplicate cover rules.
- Scenario selector for 10%, 1% and 0.5% AEP (1-in-10, 1-in-100, 1-in-200) and February 2022 replay; model March 2022 separately within the same recovery history as specified by the original brief. Official layers must be verified separately. If a layer is missing, mark it unavailable, never fabricate it. A synthetic test event must be clearly distinguished from historical/design events.
- Comparison controls for opt-in, opt-out and baseline/hardship-only; hold benefit and price constant first to isolate enrolment, then test affordability, adverse selection, cover overlap, payer and benefits separately. Do not infer that either enrolment design is lawful, endorsed, priced or operationally approved.
- Household journey: immediate/temporary accommodation support as permitted under the scenario, and separately a verified total-loss voluntary exit after land sale and applicable recovery. Track arrears, hardship, closing debt, insurer and lender costs, and housing actually secured. No double counting. No assumption that later debt settlement reverses prior default. Distinguish simulated attribution and transfers from genuine social benefit.
- Financial inputs that are unresolved in the assumptions register must be user-set or transparent illustrative ranges, never represented as observed rates or calibrated parameters. No capital relief in the base case. Do not infer annual prices from three overlapping AEPs.

## 5. Demonstration experience and deliverables

Restore or create a clear, offline, interactive HTML demonstration named `Tenara-Lismore-simulator.html` unless an existing canonical equivalent already exists (preserve its location/name if suitable). Prefer a map displaying the same synthetic homes as individual dots. Show a legend that distinguishes impacted, unaffected and unknown homes, event labels, policy A/B selection and a difference view. Clicking a home should display the timeline, policy eligibility, accommodation, payment and mortgage outcomes with evidence/assumption distinctions. Include a summary that compares the policies for the same event and cohort, with clear denominators. Readable on a projector. All assets local; no live tile or CDN dependencies. Apply Tenara's existing design system where available.

Deliver first a minimal working slice: one verified flood layer if available (otherwise unmistakably labelled synthetic fixture), two worked household journeys, reconciled scenario ledger and one editable 16:9 PowerPoint comparison slide. Show Miles the recovered or working HTML through a usable local path and give exact commands for opening it without a server, or an explicit explanation if an offline build requires a local server.

Then deliver the complete package specified in `BRIEF.md`: repeatable model and manifest, full HTML, editable PowerPoint, static map PNGs, scenario CSV, source and assumption manifests, tests and offline walkthrough video/fallback where feasible. Use canonical repo paths in accordance with its policy; do not assume file names are already present or create duplicate outputs. The earlier proposed names were `Tenara-Lismore.pptx`, `Tenara-Lismore-walkthrough.mp4`, and `Tenara-Lismore-model.zip`.

## 6. Acceptance and reporting

Run `python3 check.py` from the extracted starter directory following repo execution rules. This is a five-case arithmetic smoke test, not calibration. Export results from the actual implementation and compare with the independent oracle using `python3 check.py <actual.json>`. Expand tests for zero damage, unknown floor, no enrolment, opt-outs, overlap, cap, equity, recoveries, a second flood and other requirements in `BRIEF.md`.

Reconcile household ledger totals to every displayed aggregate. Verify cohort/hazard invariance across policies, determinism and version provenance. Validate any GIS layer and its licence before admission to the governed data pipeline. Test the offline HTML in a browser and click scenario controls and sample homes; check console errors, keyboard access, legends and aggregate agreement. Render and inspect slides; distinguish structural checks from actual PowerPoint playback. Test only what you can actually test and report missing evidence. Do not treat a passing starter script as a completed model.

Return a concise status report with:
- Recovery disposition: what already existed, where, and on what commit/branch; what was reused or built.
- Exact paths to the working simulator, source and build instructions, data/assumption manifests, CSV and PowerPoint (if available).
- Test results, evidence limitations and remaining gaps, including any unsupported flood layers, licensing or assumptions.
- A one-minute walkthrough and the specific decision required for the next milestone, if any.

**Definition of ready:** the dot-map and household timeline are demonstrably usable offline; each visible financial figure reconciles to the scenario ledger; verified sources and illustrative inputs are clearly separated; repo governance is satisfied. If a significant scope change or modelling choice would change the conclusion, stop and ask Miles rather than guessing.
