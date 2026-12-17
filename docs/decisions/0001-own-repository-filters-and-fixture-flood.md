# 0001: the simulator is its own workload repository; two cohort filters; a synthetic flood until a layer is admitted

Date: 13 December 2026 (AEDT). Written by Claude Code (claude-opus-5-5, effort high) from Miles's answers in the project thread. Proposed for ruling by the merge of the pull request that carries it.

## What was ruled, in Miles's words or choices

1. **Where it lives.** Asked where to build given natcat's review mode (Decisions 0110 and 0111 there), Miles chose Tenara Platform (then named Tenara-data-platform). The platform's own `CLAUDE.md` puts each workload in its own repository and bars session-written Python and citing natcat, so the question was put again; Miles chose "New private workload repo" and created `Stritheo/tenara-lismore`.
2. **Two filters (Miles, 13 December 2026, 11:34 am AEDT):** "we need to reflect that CBA won't hold 100% of these mortgages in this area, and so I think that's a filter that needs to apply based on CBA's share of mortgages. The second filter is: 77% of people in flood-affected areas don't hold insurance ... Apply the 23%, but again, apply it selectively where it's probably going to be affordable and accessible."

## How the filters are implemented

- All mortgaged homes are drawn as dots: 1,000 divided by CBA's share, 3,937 at 25.4 per cent. Exactly 1,000 are drawn uniformly as CBA's, the fixed eligible cohort; the rest are shown as other lenders and are not modelled.
- Exactly 230 of the 1,000 hold flood cover, drawn by weighted sampling with relative odds 0.25, 0.6, 1.0 and 1.6 for hazard bands H, M, L and N (illustrative).

## Evidence and its limits

- CBA's share: 25.4 per cent of ADI housing loans (APRA monthly ADI statistics for March 2026, as reported by Broker News; graded R). National, all housing loans, not Lismore. APRA's October 2026 workbook is the source to read; downloading it awaits Miles's yes.
- Insured share: about 77 per cent of the 242,000 homes at severe to extreme flood risk lack flood cover (Insurance Council estimate cited by APRA, Mind the Gap, March 2026). National, and of high-risk homes only; applied to the whole cohort it likely understates cover on Lismore's flood-free homes. A sensitivity at 10 and 40 per cent is in `sensitivity.csv`.
- Flood: no official layer is admitted. The February 2022 results are a 5.7 GB zip under the NSW Government licence with limited external access; the 2021 FRMS design floods sit inside a TUFLOW model zip. The model runs on four flat synthetic levels, labelled as a fixture on every screen.

## Not ruled

- Whether CBA may be named in a handover set to Tenara Platform, whose rules say no counterparty is named in any file there.
- Which official layer to admit first.

## Door

Two-way: nothing confidential is held, and the repository is private.
