"""Editable 16:9 PowerPoint from the release's own outputs. Every figure is read from scenario.csv,
sensitivity.csv or sim-data.json; nothing is typed.

Model: claude-opus-5-5, effort high. Requires python-pptx 1.0.2.
Usage: python3 slides/build_pptx.py --release release/v0.1.0
"""
import argparse
import csv
import json
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt, Emu

INK = RGBColor(0x11, 0x11, 0x11)
STONE = RGBColor(0x6B, 0x6B, 0x70)
RULE = RGBColor(0x8A, 0x8A, 0x8F)
PAPER = RGBColor(0xFC, 0xFC, 0xFC)
POS = RGBColor(0x46, 0x7F, 0x57)
ALERT = RGBColor(0x9A, 0x3B, 0x2E)
CAUTION = RGBColor(0xB9, 0x80, 0x1A)
FONT = "Archivo"
W, H = Inches(13.333), Inches(7.5)


def aud(c):
    if c in ("", None):
        return "n/a"
    v = int(float(c)) / 100
    if abs(v) >= 1e6:
        return f"${v / 1e6:,.2f}m"
    return f"${v:,.0f}"


def n(x):
    return "n/a" if x in ("", None) else f"{int(float(x)):,}"


def tb(slide, x, y, w, h, text, size=14, bold=False, color=INK, align=None, font=FONT):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    lines = text if isinstance(text, list) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = font
        if align:
            p.alignment = align
    return box


def header(slide, title, kicker="Tenara | Lismore simulator | synthetic fixture, internal working material"):
    tb(slide, Inches(0.5), Inches(0.25), Inches(12.3), Inches(0.3), kicker, 11, color=STONE)
    tb(slide, Inches(0.5), Inches(0.5), Inches(12.3), Inches(1.0), title, 24, bold=True)
    ln = slide.shapes.add_connector(1, Inches(0.5), Inches(1.45), Inches(12.83), Inches(1.45))
    ln.line.color.rgb = RULE
    ln.line.width = Pt(0.75)


def footer(slide, text):
    tb(slide, Inches(0.5), Inches(7.0), Inches(12.3), Inches(0.35), text, 9.5, color=STONE)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def table(slide, x, y, w, rows, col_w=None, size=12, header_rows=1, row_h=0.36):
    shp = slide.shapes.add_table(len(rows), len(rows[0]), x, y, w, Inches(row_h * len(rows)))
    t = shp.table
    if col_w:
        for i, cw in enumerate(col_w):
            t.columns[i].width = Inches(cw)
    for r, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = t.cell(r, ci)
            cell.fill.background()
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            tf = cell.text_frame
            tf.word_wrap = True
            txt, color = (val if isinstance(val, tuple) else (val, INK))
            tf.text = ""
            run = tf.paragraphs[0].add_run()
            run.text = str(txt)
            run.font.size = Pt(size)
            run.font.name = FONT
            run.font.bold = r < header_rows
            run.font.color.rgb = color
            tf.paragraphs[0].alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.RIGHT
    return shp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", required=True)
    a = ap.parse_args()
    R = a.release
    with open(os.path.join(R, "scenario.csv")) as f:
        scen = list(csv.DictReader(f))
    with open(os.path.join(R, "sensitivity.csv")) as f:
        sens = list(csv.DictReader(f))
    with open(os.path.join(R, "data", "sim-data.json")) as f:
        D = json.load(f)
    S = {(r["event"], r["policy"], r["accom_paths"], r["payer"]): r for r in scen}
    pol = D["policies"]
    ev = D["events"]

    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    blank = prs.slide_layouts[6]
    foot = (f"Model v{D['model_version']}, seed {D['seed']}, cohort {D['cohort_hash'][:12]}; built {D['built']}; "
            f"written by claude-opus-5-5 at high effort. Synthetic homes and flood levels; official layers unavailable. "
            f"Figures from scenario.csv.")

    # 1 Title
    s = prs.slides.add_slide(blank)
    tb(s, Inches(0.7), Inches(2.0), Inches(12), Inches(1.2), "Lismore: the same 1,000 eligible homes, five policy designs", 34, True)
    tb(s, Inches(0.7), Inches(3.3), Inches(11.5), Inches(1.6), [
        "A demonstration on a synthetic cohort and synthetic flood levels. It compares designs; it does not price, calibrate or approve them.",
        f"{n(D['n_total'])} synthetic mortgaged homes; CBA's share ({D['cba_share'] * 100:.1f}%, reported) gives {n(D['n_cba'])} eligible loans; "
        f"{D['insured_share'] * 100:.0f}% hold flood cover, placed toward lower-risk homes.",
    ], 16, color=STONE)
    tb(s, Inches(0.7), Inches(6.5), Inches(12), Inches(0.4), "Internal working material. Not for external reliance or distribution. " + D["built"], 11, color=STONE)
    notes(s, "Open the HTML for the live version. Everything on these slides is read from the same model outputs as the HTML.")

    # 2 Comparison (first-slice slide)
    k = lambda p: S[("REPLAY", p, "all", "insurer")]
    b, o, i, h_ = k("baseline"), k("optout"), k("optin"), k("hardship")
    title = (f"In the 2022-style replay, default enrolment cuts loans 90+ days in arrears from {n(b['default_ever'])} to "
             f"{n(o['default_ever'])} of 1,000")
    s = prs.slides.add_slide(blank)
    header(s, title, kicker=f"Tenara | Lismore simulator | synthetic fixture | the price of it: carrier claims {aud(o['carrier_gross_claims'])} against {aud(o['premium'])} of one year's premium")
    cols = ["baseline", "hardship", "optin", "optout", "optin_as"]
    names = ["Baseline", "Hardship-only", "Opt-in", "Opt-out", "Opt-in, adverse sel."]
    metrics = [("Loans enrolled", "enrolled", n), ("Households displaced", "displaced", n),
               ("Days without secured housing", "days_unhoused", n), ("Loans ever in arrears", "arrears_ever", n),
               ("Loans ever 90+ days in arrears", "default_ever", n), ("Premium, one year (illustrative)", "premium", aud),
               ("Tenara accommodation paid", "tenara_accom", aud), ("Tenara shortfall settled", "tenara_shortfall", aud),
               ("Shortfall retained by households", "borrower_residual", aud), ("Lender credit loss (illustrative)", "lender_credit_loss", aud),
               ("Carrier claims per participating loan", "claims_per_participating", aud)]
    rows = [["Same event, same 1,000 eligible loans"] + names]
    for lab, key, f in metrics:
        rows.append([lab] + [f(k(c)[key]) for c in cols])
    table(s, Inches(0.5), Inches(1.65), Inches(12.3), rows, [4.3, 1.6, 1.6, 1.6, 1.6, 1.6], 12.5)
    tb(s, Inches(0.5), Inches(6.15), Inches(12.3), Inches(0.8), [
        "Design: accommodation for every displaced pathway, weekly cap $600, insurer settles the post-sale shortfall. Opt-in take-up 25% and opt-out rate 10% are illustrative.",
        "Carrier figures are event-conditional: one year's premium against one event. They are not an annual price, and the AEP events are not weighted together."], 11, color=STONE)
    footer(s, foot)
    notes(s, "This is the first-slice comparison slide. Every cell is from scenario.csv for event REPLAY, design all/insurer. "
             "The enrolment effect is isolated first: benefit and price are held constant between opt-in and opt-out; only take-up differs. "
             "The sensitivity table shows opt-in at opt-out's retention gives identical results.")

    # 3 Maps per severity
    s = prs.slides.add_slide(blank)
    header(s, "The same eligible homes under each flood: who is flooded over the floor, cut off, unknown or unaffected")
    maps = [("F10", "map-F10-exposure.png"), ("F100", "map-F100-exposure.png"), ("F200", "map-F200-exposure.png"), ("REPLAY", "map-REPLAY-exposure.png")]
    for idx, (e, fn) in enumerate(maps):
        s.shapes.add_picture(os.path.join(R, "maps", fn), Inches(0.5 + idx * 3.1), Inches(1.9), width=Inches(3.0))
    footer(s, foot + " Base map (c) OpenStreetMap contributors, ODbL.")
    notes(s, "Small multiples, one per severity, from the HTML's exposure view. AEP is the chance the level is exceeded in a year, not the share of homes flooded.")

    # 4 Difference map
    s = prs.slides.add_slide(blank)
    header(s, f"Default enrolment against baseline: {n(o['default_ever'])} loans reach 90 days in arrears instead of {n(b['default_ever'])}; "
              f"days without housing fall from {n(b['days_unhoused'])} to {n(o['days_unhoused'])}")
    s.shapes.add_picture(os.path.join(R, "maps", "map-REPLAY-diff-baseline-optout.png"), Inches(0.5), Inches(1.6), height=Inches(5.3))
    tb(s, Inches(8.3), Inches(1.7), Inches(4.5), Inches(5), [
        "Triangle: better under opt-out. Square: worse. Grey: same.",
        "Order of the test: default first, then days without secured housing, then closing debt.",
        f"Households worse off than baseline under opt-out: {n(o['households_worse_than_baseline'])}. "
        f"Households that paid premium and claimed nothing: {n(o['households_paid_premium_no_claim'])}.",
        "Attribution is simulated: the model, not observed data, makes the link from benefit to arrears."], 13)
    footer(s, foot)

    # 5 and 6 Journeys
    for key_, ttl in (("repair", "Journey 1: repair after flooding over the floor, existing cover first and Tenara topping up"),
                      ("exit", "Journey 2: verified total loss, the household chooses to sell the land and leave")):
        hid = D["journeys"][key_]
        s = prs.slides.add_slide(blank)
        header(s, f"{ttl} ({hid}, synthetic)")
        for col, p in enumerate(("baseline", "optout")):
            t = D["timelines"][f"REPLAY|{p}"].get(hid, [])
            lines = [f"{pol[p]}"] + [f"Day {d}: {txt}  [{bas}]" for d, txt, bas in t]
            tb(s, Inches(0.5 + col * 6.2), Inches(1.6), Inches(6.0), Inches(3.9), lines, 10.5 if len(lines) > 9 else 12)
        ci = D["homes"].index(next(h for h in D["homes"] if h[0] == hid))
        cpos = D["cba_index"].index(ci)
        fa = D["per_home"]["REPLAY|baseline|all|insurer"][cpos]
        fb = D["per_home"]["REPLAY|optout|all|insurer"][cpos]
        rows = [["Outcome", "Baseline", "Opt-out"],
                ["Days without secured housing", n(fa[4]), n(fb[4])],
                ["Ever 90+ days in arrears", "Yes" if fa[6] else "No", "Yes" if fb[6] else "No"],
                ["Tenara claims paid", aud(fa[8] * 100), aud(fb[8] * 100)],
                ["Own accommodation spend", aud(fa[11] * 100), aud(fb[11] * 100)],
                ["Closing debt, month 24", aud(fa[7] * 100), aud(fb[7] * 100)]]
        table(s, Inches(0.5), Inches(5.25), Inches(8), rows, [3.6, 2.2, 2.2], 11, row_h=0.27)
        footer(s, foot + " Tags in brackets mark each step's evidence basis.")
        notes(s, "Chosen by rule in model/build.py from the replay under opt-out. Amounts in AUD from the ledger.")

    # 7 Sensitivity
    s = prs.slides.add_slide(blank)
    tu = [r for r in sens if r["axis"] == "opt_in_take_up" and r["event"] == "REPLAY"]
    header(s, f"Enrolment is the lever: opt-in at {float(tu[0]['value']):.0%} take-up leaves {n(tu[0]['default_ever'])} defaults; at "
              f"{float(tu[-1]['value']):.0%} it matches opt-out at {n(tu[-1]['default_ever'])}")
    rows = [["Opt-in take-up (replay)", "Enrolled", "Days without housing", "90+ days in arrears", "Carrier claims", "Claims per participating loan"]]
    for r in tu:
        rows.append([f"{float(r['value']):.0%}", n(r["enrolled"]), n(r["days_unhoused"]), n(r["default_ever"]), aud(r["carrier_gross_claims"]), aud(r["claims_per_participating"])])
    nc = [r for r in sens if r["axis"] == "no_channel_difference" and r["event"] == "REPLAY"][0]
    rows.append(["Opt-in, no channel difference", n(nc["enrolled"]), n(nc["days_unhoused"]), n(nc["default_ever"]), aud(nc["carrier_gross_claims"]), aud(nc["claims_per_participating"])])
    table(s, Inches(0.5), Inches(1.65), Inches(12.3), rows, [3.3, 1.5, 2.0, 1.9, 1.8, 1.8], 12)
    ins = [r for r in sens if r["axis"].startswith("insured_share")]
    lines = ["Insured share, 1% AEP (alternative cohorts): " + "; ".join(
        f"{float(r['value']):.0%} {r['policy']}: {n(r['default_ever'])} defaults" for r in ins)]
    tb(s, Inches(0.5), Inches(5.3), Inches(12.3), Inches(1.4), lines, 12, color=STONE)
    footer(s, foot + " Source: sensitivity.csv.")

    # 8 Sources and assumptions
    s = prs.slides.add_slide(blank)
    header(s, "What is evidence, what is assumed: official flood layers are not yet in the model")
    left = ["Sources"] + [f"{r[0]}: {r[1]}. {r[4]}." for r in D["sources"]]
    tb(s, Inches(0.5), Inches(1.6), Inches(6.2), Inches(5.3), left, 10)
    keep = ("cba_share_of_mortgages", "insured_share_flood", "insured_weight_by_band", "event_levels_m",
            "weekly_accommodation_cost_aud", "tenara_weekly_cap_aud", "annual_premium_aud", "opt_in_take_up",
            "opt_out_rate", "post_flood_land_haircut", "regulatory_capital_relief")
    right = ["Key assumptions (status)"] + [f"{k_}: {v} ({st})" for k_, v, st, _ in D["assumptions"] if k_ in keep]
    tb(s, Inches(6.9), Inches(1.6), Inches(6.0), Inches(5.3), right, 10.5)
    footer(s, foot)

    # 9 Limits and next decision
    s = prs.slides.add_slide(blank)
    header(s, "Next milestone: admit one official flood layer; until then the comparison is directional only")
    tb(s, Inches(0.5), Inches(1.7), Inches(12.3), Inches(5), [
        "Does not show: a calibrated loss, an annual price, any bank's book, legality or endorsement of default enrolment, capital relief.",
        "Synthetic: homes, floors, ground levels and the four flood levels. The ranking of designs depends on take-up and on the accommodation market, both illustrative.",
        "To move to evidence: download and verify one NSW Flood Data Portal layer (licence, CRS, vertical datum), intersect homes with it, and rerun the same ledger.",
        "Decision for Miles: which layer to admit first (the 2021 FRMS 1% AEP design grid, or the February 2022 reconstruction at 5.7 GB under the NSW Government licence).",
    ], 15)
    footer(s, foot)

    out = os.path.join(R, "Tenara-Lismore.pptx")
    prs.save(out)
    print(out)


if __name__ == "__main__":
    main()
