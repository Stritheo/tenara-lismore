"""Build every output of the Lismore simulation from one deterministic run set.

Model: claude-opus-5-5, effort high. Written 13 December 2026 AEDT.

Usage (from the repository root, Python 3.11+, standard library only):
    python3 model/build.py --out release/v0.1.0

Writes: data JSON for the HTML, the scenario CSV, the full ledger and outcomes (gzip CSV), the
cohort and hazard tables, the oracle export, the sensitivity table, the assumptions and source
registers and the run manifest. The HTML, slides and map PNGs are built from these files by
web/build_html.py, slides/build_pptx.py and tools/render_maps.mjs.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import subprocess
import sys
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lismore_sim import (  # noqa: E402
    A, ASSUMPTIONS, EVENTS, POLICIES, ACCOM_PATHS, PAYERS, MODEL_VERSION, MODEL_DATE, SEED, RunSpec,
    build_cohort, cohort_hash, hazard_table, simulate, summarise, accommodation_benefit,
    exit_settlement, exposure,
)
from geometry import RIVERS, ROADS, ZONES, WINDOW, ATTRIBUTION, OSM_BASE, to_xy, size_m  # noqa: E402

AEDT = timezone(timedelta(hours=11))

SOURCES = [
    ("S1", "Lismore Floodplain Risk Management Study (Rous County Council; Engeny, 2021)",
     "https://flooddata.ses.nsw.gov.au/flood-projects/lismore-floodplain-risk-management-study",
     "design AEP layers", "unavailable this slice",
     "Read 13 Dec 2026: TUFLOW, URBS and report zips published 13/04/2021; design grids not extracted; "
     "licence, CRS and vertical datum not yet read. Not used."),
    ("S2", "Lismore February 2022 Flood Results (DCCEEW; Engeny)",
     "https://flooddata.ses.nsw.gov.au/dataset/lismore-february-2022-flood-results",
     "historical replay", "unavailable this slice",
     "Read 13 Dec 2026: 5.7 GB zip (max grids, XMDF, POs), NSW Govt Licence, access level 'Limited "
     "external access', published 23 Feb 2024. Not downloaded. Not used."),
    ("S3", "Lismore March 2022 flood results", "https://flooddata.ses.nsw.gov.au/dataset/losmore-march-2022flood-results",
     "second shock", "not inspected", "Starter link not opened this slice. Not used."),
    ("S4", "February 2022 damages spreadsheet",
     "https://flooddata.ses.nsw.gov.au/related-dataset/lismore-february-2022-flood-damages-spreadsheet",
     "damage inputs", "not inspected", "Not used."),
    ("S5", "ABS 2021 Census QuickStats, Lismore urban centre", "https://www.abs.gov.au/census/find-census-data/quickstats/2021/UCL112012",
     "population anchor", "not inspected", "Zone weights are synthetic; not checked against Census."),
    ("S6", "NSW Audit Office, flood housing response", "https://www.audit.nsw.gov.au/our-work/reports/flood-housing-response",
     "accommodation context", "not inspected", "Accommodation cost and availability are illustrative inputs."),
    ("S7", "Lismore City Council property flood information",
     "https://www.lismore.nsw.gov.au/Community/Natural-hazards-and-emergency-information/Flood-information-for-Lismore1/Lismore-property-flood-information",
     "floor levels lead", "not inspected", "Floor heights are synthetic."),
    ("S8", "Residential geography", "to resolve", "dwelling distribution", "synthetic fallback",
     "Synthetic zones in model/geometry.py; dots are artificial."),
    ("OSM", "OpenStreetMap via Overpass API (overpass.kumi.systems)", "https://www.openstreetmap.org/copyright",
     "base map rivers and roads", "used (ODbL 1.0)", f"OSM base {OSM_BASE}; extracted 13 Dec 2026; thinned; schematic."),
    ("ICA-APRA", "APRA, Mind the Gap (March 2026), s2.2.1, citing the Insurance Council of Australia",
     "https://www.apra.gov.au/", "insured share", "used as national proxy (V as previously read)",
     "About 77% of 242,000 homes at severe to extreme flood risk lack flood cover. National, high-risk "
     "homes only. Re-read at source pending in this repository."),
    ("APRA-MADIS", "APRA Monthly ADI Statistics (October 2026 edition, published 30 Nov 2026)",
     "https://www.apra.gov.au/monthly-authorised-deposit-taking-institution-statistics",
     "CBA share of housing loans", "workbook not yet read",
     "25.4% (March 2026) used as reported by Broker News, graded R, pending the workbook."),
    ("PointData", "Broker News reporting PointData, 21 March 2024", "https://brokernews.com.au/",
     "post-flood land value direction", "used as direction only (R)", "'land values halving'; no percentage given."),
]


def git_sha(root: str) -> str:
    try:
        return subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:
        return "uncommitted"


def sha256_file(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_csv(path, rows, fields=None, gz=False):
    fields = fields or list(rows[0].keys())
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k) for k in fields})
    data = buf.getvalue().encode()
    if gz:
        with open(path, "wb") as f:
            f.write(gzip.compress(data, mtime=0))
    else:
        with open(path, "wb") as f:
            f.write(data)


def oracle_export(starter_dir: str, out_path: str):
    """Run the starter oracle's cases through the model's own functions, in cents, export dollars."""
    with open(os.path.join(starter_dir, "oracle.json")) as f:
        rows = json.load(f)
    out = []
    for r in rows:
        acc = accommodation_benefit(r["eligible"], r["displaced_cost"] * 100, r["other_accom"] * 100, r["cap"] * 100)
        s = exit_settlement(r["exit"], r["loan"] * 100, r["net_sale"] * 100, r["other_recovery"] * 100, r["payer"])
        out.append({"id": r["id"], "tenara_accom": acc // 100, "shortfall": s["shortfall"] // 100,
                    "insurer_debt": s["insurer_debt"] // 100, "waiver": s["waiver"] // 100,
                    "borrower_residual": s["borrower_residual"] // 100})
    with open(out_path, "w") as f:
        json.dump(out, f, indent=1)


STATUS_CODE = {"unaffected": 0, "access": 1, "impacted": 2, "unknown": 3}
PATH_CODE = {"none": 0, "access": 1, "assess": 2, "repair": 3, "rebuild": 4, "relocate": 5}

SUMMARY_ROWS = [
    # key, label, unit, denominator note
    ("displaced", "Households displaced", "count", "of eligible loans"),
    ("days_displaced", "Days displaced", "days", "all eligible households"),
    ("days_funded", "Days housed at no cost to the household", "days", "all eligible households; third-party cover met the full cost"),
    ("days_household_paid", "Days housed, household paid part", "days", "all eligible households"),
    ("days_unhoused", "Days displaced without secured housing", "days", "all eligible households"),
    ("arrears_ever", "Loans ever in arrears", "count", "of eligible loans, 24 months"),
    ("default_ever", "Loans ever 90+ days in arrears", "count", "of eligible loans, 24 months"),
    ("enrolled", "Loans enrolled in Tenara", "count", "of eligible loans"),
    ("premium", "Premium collected (one year)", "aud", "participating loans; illustrative price"),
    ("tenara_accom", "Tenara accommodation paid", "aud", "this event"),
    ("tenara_shortfall", "Tenara shortfall settled", "aud", "this event"),
    ("carrier_gross_claims", "Carrier gross claims", "aud", "this event"),
    ("carrier_net_event", "Carrier result: one year's premium less this event's claims", "aud", "event-conditional, not annual pricing"),
    ("waiver", "Lender waivers", "aud", "this event"),
    ("borrower_residual", "Shortfall retained by households", "aud", "this event"),
    ("lender_credit_loss", "Lender credit loss (illustrative recovery)", "aud", "this event"),
    ("household_accom", "Households' own accommodation spend", "aud", "this event"),
    ("unfunded_repair", "Uninsured repair cost not funded", "aud", "this event"),
    ("closing_debt", "Closing debt, all eligible loans", "aud", "month 24"),
    ("claims_per_eligible", "Carrier claims per eligible loan", "aud", "÷ 1,000 eligible loans"),
    ("claims_per_participating", "Carrier claims per participating loan", "aud", "÷ enrolled loans (n/a if none)"),
]


def pair_diffs(summaries):
    """B minus A for every summary row, every ordered pair of policies, computed here not in the UI."""
    idx = {(s["event"], s["policy"], s["accom_paths"], s["payer"]): s for s in summaries}
    out = {}
    for (ev, pa, ap_, py), sa in idx.items():
        for pb in POLICIES:
            sb = idx[(ev, pb, ap_, py)]
            row = {}
            for key, *_ in SUMMARY_ROWS:
                va, vb = sa.get(key), sb.get(key)
                row[key] = None if va is None or vb is None else vb - va
            out[f"{ev}|{ap_}|{py}|{pa}|{pb}"] = row
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--starter", default=os.path.join(os.path.dirname(__file__), "..", "inputs", "starter"))
    args = ap.parse_args(argv)
    out = os.path.abspath(args.out)
    os.makedirs(os.path.join(out, "data"), exist_ok=True)
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    homes = build_cohort()
    chash = cohort_hash(homes)
    cba = [h for h in homes if h.lender == "CBA"]

    # Cohort and hazard tables
    write_csv(os.path.join(out, "data", "cohort.csv"), [{
        "home_id": h.home_id, "zone": h.zone, "synthetic_location": f"{-28.8 + h.a / 1e4:.4f},{153.28 + h.b / 1e4:.4f}",
        "lender": h.lender, "ground_m": h.ground_m, "floor_basis": h.floor_basis, "floor_height_m": h.floor_height_m,
        "hazard_risk_band": h.hazard_risk_band, "starting_loan": h.starting_loan / 100, "cash_buffer": h.cash_buffer / 100,
        "income": h.income / 100, "instalment": h.instalment / 100, "existing_cover": h.existing_cover,
        "fixed_behaviour_draw": json.dumps({k: round(v, 6) for k, v in sorted(h.draws.items())}),
    } for h in cba])
    hz = []
    for ev in EVENTS:
        hz += hazard_table(cba, ev)
    write_csv(os.path.join(out, "data", "hazard.csv"), hz)

    # Run grid
    specs = [RunSpec(ev, pol, ap_, py) for ev in EVENTS for pol in POLICIES for ap_ in ACCOM_PATHS for py in PAYERS]
    summaries, all_ledger, all_outcomes, runs = [], [], [], []
    per_home, timelines = {}, {}
    for spec in specs:
        meta, ledger, outcomes, tl = simulate(homes, spec, chash)
        s = summarise(meta, ledger, outcomes)
        summaries.append(s)
        all_ledger += ledger
        all_outcomes += outcomes
        runs.append(meta)
        key = f"{spec.event}|{spec.policy}|{spec.accom_paths}|{spec.payer}"
        per_home[key] = [[PATH_CODE[o["pathway"]], int(o["enrolled"]), o["days_displaced"], o["days_funded"],
                          o["days_unhoused"], int(o["arrears_ever"]), int(o["default_ever"]),
                          round(o["closing_debt"] / 100), round(o["carrier_gross_claims"] / 100),
                          round((o["waiver"]) / 100), round(o["borrower_residual"] / 100),
                          round(o["household_accom"] / 100), round(o["premium"] / 100),
                          round(o["lender_credit_loss"] / 100)] for o in outcomes]
        if spec.accom_paths == "all" and spec.payer == "insurer":
            timelines[f"{spec.event}|{spec.policy}"] = {hid: [[d, t, b] for d, t, b in v] for hid, v in tl.items() if v}

    # Worse-off check: any household worse than baseline on unhoused days, default or closing debt.
    base = {}
    for o, r in zip(all_outcomes, [None] * len(all_outcomes)):
        pass
    by_run = {}
    for o in all_outcomes:
        by_run.setdefault(o["run_id"], []).append(o)
    spec_by_run = {m["run_id"]: m["spec"] for m in runs}
    base_runs = {(m["spec"]["event"], m["spec"]["accom_paths"], m["spec"]["payer"]): m["run_id"] for m in runs if m["spec"]["policy"] == "baseline"}
    for s in summaries:
        b = {o["home_id"]: o for o in by_run[base_runs[(s["event"], s["accom_paths"], s["payer"])]]}
        worse = 0
        worse_cost_only = 0
        for o in by_run[s["run_id"]]:
            bo = b[o["home_id"]]
            if o["days_unhoused"] > bo["days_unhoused"] or (o["default_ever"] and not bo["default_ever"]) or o["closing_debt"] > bo["closing_debt"]:
                worse += 1
            elif o["premium"] > 0 and o["carrier_gross_claims"] == 0:
                worse_cost_only += 1
        s["households_worse_than_baseline"] = worse
        s["households_paid_premium_no_claim"] = worse_cost_only

    write_csv(os.path.join(out, "scenario.csv"), summaries)
    write_csv(os.path.join(out, "data", "ledger.csv.gz"), all_ledger, gz=True)
    write_csv(os.path.join(out, "data", "outcomes.csv.gz"), all_outcomes, gz=True)

    # Sensitivity: take-up, weekly cap and premium at the 1% AEP and the replay; insured share via cohorts.
    sens = []
    for ev in ("F100", "REPLAY"):
        for tu in (0.05, 0.10, 0.25, 0.50, 0.75, 0.90):
            m, l, o, _ = simulate(homes, RunSpec(ev, "optin", take_up=tu), chash)
            s = summarise(m, l, o)
            sens.append({"axis": "opt_in_take_up", "value": tu, **{k: s[k] for k in ("event", "policy", "enrolled", "days_unhoused", "default_ever", "carrier_gross_claims", "carrier_net_event", "claims_per_participating")}})
        m, l, o, _ = simulate(homes, RunSpec(ev, "optin_nochannel"), chash)
        s = summarise(m, l, o)
        sens.append({"axis": "no_channel_difference", "value": "opt-in at opt-out retention", **{k: s[k] for k in ("event", "policy", "enrolled", "days_unhoused", "default_ever", "carrier_gross_claims", "carrier_net_event", "claims_per_participating")}})
        for cap in (300, 450, 600, 650):
            m, l, o, _ = simulate(homes, RunSpec(ev, "optout", weekly_cap_aud=cap), chash)
            s = summarise(m, l, o)
            sens.append({"axis": "weekly_cap_aud", "value": cap, **{k: s[k] for k in ("event", "policy", "enrolled", "days_unhoused", "default_ever", "carrier_gross_claims", "carrier_net_event", "claims_per_participating")}})
        for prem in (0, 120, 240, 480, 960):
            m, l, o, _ = simulate(homes, RunSpec(ev, "optout", premium_aud=prem), chash)
            s = summarise(m, l, o)
            sens.append({"axis": "annual_premium_aud", "value": prem, **{k: s[k] for k in ("event", "policy", "enrolled", "days_unhoused", "default_ever", "carrier_gross_claims", "carrier_net_event", "claims_per_participating")}})
    for share in (0.10, 0.23, 0.40):
        h2 = build_cohort(insured_share=share)
        ch2 = cohort_hash(h2)
        for pol in ("baseline", "optout"):
            m, l, o, _ = simulate(h2, RunSpec("F100", pol), ch2)
            s = summarise(m, l, o)
            sens.append({"axis": "insured_share (alternative cohort)", "value": share, **{k: s[k] for k in ("event", "policy", "enrolled", "days_unhoused", "default_ever", "carrier_gross_claims", "carrier_net_event", "claims_per_participating")}})
    write_csv(os.path.join(out, "sensitivity.csv"), sens)

    # Registers
    write_csv(os.path.join(out, "assumptions.csv"), [
        {"parameter": k, "value": json.dumps(v) if not isinstance(v, (int, float, str)) or v is None else v,
         "status": st, "basis": basis} for k, v, st, basis in ASSUMPTIONS])
    write_csv(os.path.join(out, "sources.csv"), [
        {"source_id": a, "source": b, "link": c_, "use": d, "status": e, "note": f} for a, b, c_, d, e, f in SOURCES])

    # Oracle export from the implementation
    starter = os.path.abspath(args.starter)
    oracle_export(starter, os.path.join(out, "data", "oracle-actual.json"))

    # HTML data
    W, H = size_m()
    geo = {
        "w": round(W), "h": round(H), "attribution": ATTRIBUTION,
        "rivers": [[n, [[round(x), round(y)] for x, y in (to_xy(a, b) for a, b in pts)]] for n, pts in RIVERS.items()],
        "roads": [[n, [[round(x), round(y)] for x, y in (to_xy(a, b) for a, b in pts)]] for n, pts in ROADS.items()],
        "zones": [[n, [round(v) for v in to_xy(*cen)]] for n, cen, _, _ in ZONES],
    }
    exposure_by_event = {}
    for ev, e in EVENTS.items():
        codes = []
        for h in homes:
            sts = [exposure(h, code)["exposure_status"] for code, _ in e["shocks"]]
            st = sts[0]
            if st == "unaffected" and len(sts) > 1 and sts[1] != "unaffected":
                st = sts[1]
            codes.append(STATUS_CODE[st])
        exposure_by_event[ev] = "".join(str(x) for x in codes)
    cba_index = [i for i, h in enumerate(homes) if h.lender == "CBA"]
    # Two worked household journeys for the first slice, chosen by rule from the replay under opt-out.
    jr = {o["home_id"]: o for o in by_run[[m["run_id"] for m in runs if m["spec"] == {"event": "REPLAY", "policy": "optout", "accom_paths": "all", "payer": "insurer", "premium_aud": None, "take_up": None, "weekly_cap_aud": None}][0]]}
    journeys = {
        "repair": next(h for h, o in sorted(jr.items()) if o["pathway"] == "repair" and o["enrolled"] and o["tenara_accom"] > 0 and o["home_insurer_accom"] > 0),
        "exit": next(h for h, o in sorted(jr.items()) if o["pathway"] == "relocate" and o["enrolled"] and o["tenara_shortfall"] > 0),
    }
    data = {
        "journeys": journeys,
        "model_version": MODEL_VERSION, "cohort_hash": chash, "seed": SEED,
        "built": MODEL_DATE,
        "geo": geo,
        "homes": [[h.home_id, round(h.x), round(h.y), 1 if h.lender == "CBA" else 0] for h in homes],
        "cba_index": cba_index,
        "cba_detail": [[h.zone, h.hazard_risk_band, h.floor_basis, h.floor_height_m, h.ground_m, int(h.existing_cover),
                        round(h.starting_loan / 100), round(h.instalment / 100)] for h in cba],
        "exposure": exposure_by_event,
        "events": {k: {"label": v["label"], "official_layer": v["official_layer"],
                       "levels": [[code, A["event_levels_m"][code], day] for code, day in v["shocks"]]} for k, v in EVENTS.items()},
        "policies": POLICIES, "accom_paths": ACCOM_PATHS, "payers": PAYERS,
        "per_home_fields": ["pathway", "enrolled", "days_displaced", "days_funded", "days_unhoused", "arrears_ever",
                            "default_ever", "closing_debt", "carrier_claims", "waiver", "borrower_residual",
                            "household_accom", "premium", "lender_credit_loss"],
        "pathways": list(PATH_CODE.keys()),
        "per_home": per_home,
        "timelines": timelines,
        "summary_rows": SUMMARY_ROWS,
        "summaries": {f"{s['event']}|{s['policy']}|{s['accom_paths']}|{s['payer']}": s for s in summaries},
        "pair_diffs": pair_diffs(summaries),
        "assumptions": [[k, v if isinstance(v, (int, float, str)) or v is None else json.dumps(v), st, basis] for k, v, st, basis in ASSUMPTIONS],
        "sources": [list(s) for s in SOURCES],
        "n_total": len(homes), "n_cba": len(cba),
        "cba_share": A["cba_share_of_mortgages"], "insured_share": A["insured_share_flood"],
    }
    with open(os.path.join(out, "data", "sim-data.json"), "w") as f:
        json.dump(data, f, separators=(",", ":"))

    # Manifest
    files = {}
    for dp, _, fns in os.walk(out):
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, out)
            if rel == "manifest.json":
                continue
            files[rel] = sha256_file(p)
    inputs = {}
    for fn in sorted(os.listdir(starter)):
        inputs[f"inputs/starter/{fn}"] = sha256_file(os.path.join(starter, fn))
    for fn in ("lismore_sim.py", "geometry.py", "build.py"):
        inputs[f"model/{fn}"] = sha256_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), fn))
    manifest = {
        "model_version": MODEL_VERSION, "seed": SEED, "cohort_hash": chash, "git_sha": git_sha(root),
        "written_by": "claude-opus-5-5, effort high", "model_date": datetime.now(AEDT).isoformat(timespec="seconds"),
        "runs": runs, "inputs_sha256": inputs, "outputs_sha256": files,
        "parameters": {k: v for k, v, _, _ in ASSUMPTIONS},
    }
    with open(os.path.join(out, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1, default=str)
    print(f"built {len(specs)} runs, {len(all_ledger)} ledger rows, cohort {chash[:12]} -> {out}")


if __name__ == "__main__":
    main()
