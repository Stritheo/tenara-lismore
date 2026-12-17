"""Tenara Lismore simulation: one fixed synthetic cohort, several policy designs, one ledger.

Model: claude-opus-5-5, effort high. Written 13 December 2026 AEDT for Miles (Tenara).
Status: internal working material; a demonstration, not a calibrated catastrophe model and
not a pricing approval. Every number below is either agreed, sourced (with grade), a design
hypothesis or an illustrative input; ASSUMPTIONS says which.

Source of truth: the ledger. Every figure the HTML, CSV and slides show is summed from ledger
rows (or from per-home state the same run wrote) by this module. The UI does no arithmetic.

Money is integer cents throughout. Time: day 0 is the first flood shock; enrolment is bound at
day -30; the horizon is 24 months.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field, asdict

from geometry import RIVERS, ZONES, WINDOW, to_xy

MODEL_VERSION = "0.1.0"
MODEL_DATE = "13 December 2026"   # fixed so unchanged inputs give byte-identical outputs
SEED = 20220228
COHORT_SIZE = 1000
HORIZON_MONTHS = 24

# ---------------------------------------------------------------------------------------------
# Assumptions register: id, value, status, basis. Status vocabulary:
#   agreed | engineering choice | design hypothesis | sourced V | sourced R (reported) |
#   illustrative (user-set; not observed, not calibrated) | synthetic fixture
# ---------------------------------------------------------------------------------------------
ASSUMPTIONS = [
    ("cohort_size", COHORT_SIZE, "agreed", "Starter assumptions.csv: hold fixed in comparisons"),
    ("seed", SEED, "engineering choice", "Starter BRIEF.md"),
    ("cba_share_of_mortgages", 0.254, "sourced R (reported)",
     "CBA 25.4% of ADI housing loans, APRA monthly ADI statistics March 2026 as reported by "
     "Broker News. National, all housing loans, not owner-occupier only, not Lismore. Applied "
     "at Miles's direction (13 Dec 2026) to select CBA's loans from all mortgaged homes. "
     "APRA's own workbook not yet read."),
    ("insured_share_flood", 0.23, "sourced V (national proxy)",
     "About 77% of the 242,000 homes at severe to extreme flood risk have no flood cover "
     "(Insurance Council of Australia estimate, cited in APRA, Mind the Gap, March 2026, "
     "s2.2.1). National, high-risk homes only; applied to the whole Lismore cohort at Miles's "
     "direction (13 Dec 2026). Likely understates cover on flood-free homes."),
    ("insured_weight_by_band", {"H": 0.25, "M": 0.6, "L": 1.0, "N": 1.6}, "illustrative",
     "Miles's direction: insurance placed selectively where cover is affordable and accessible. "
     "Relative odds of holding flood cover by hazard band; the 23% total is held exactly."),
    ("mortgaged_homes_total", None, "derived",
     "cohort_size / cba_share_of_mortgages; not checked against the 2021 Census count"),
    ("zone_weights", "see geometry.ZONES", "synthetic fixture",
     "Density by synthetic zone; not census counts; dots are artificial, no address"),
    ("ground_level_surface", "see ground_level()", "synthetic fixture",
     "Ground level rises with distance from the river and to the east. Not a DEM."),
    ("event_levels_m", {"F10": 10.3, "F100": 12.4, "F200": 13.0, "FEB": 14.2, "MAR": 11.6},
     "synthetic fixture",
     "Illustrative flat water levels standing in for official layers that are unavailable "
     "this slice. Not gauge readings, not design flood levels, not AHD-verified."),
    ("cbd_levee_crest_m", 10.9, "synthetic fixture", "Illustrative; protects the CBD zone below it"),
    ("floor_unknown_share", 0.08, "synthetic fixture", "Homes whose floor level is not known"),
    ("high_set_share_floodplain", 0.45, "synthetic fixture", "High-set (raised) homes on the floodplain"),
    ("weekly_accommodation_cost_aud", 650, "illustrative", "User-set; test against local costs"),
    ("tenara_weekly_cap_aud", 600, "illustrative", "Starter: requires scenario input"),
    ("tenara_max_weeks", 52, "design hypothesis", "Combined across shocks of one recovery"),
    ("home_insurer_accom_weeks", 26, "illustrative", "Temporary accommodation in a home policy"),
    ("annual_premium_aud", 240, "illustrative",
     "User-set. Never derived from the three stress events (starter assumptions.csv)"),
    ("premium_payer", "borrower", "illustrative", "Starter: borrower; bank or shared as variants"),
    ("opt_in_take_up", 0.25, "illustrative", "Take-up response unvalidated"),
    ("opt_out_rate", 0.10, "illustrative", "Share who opt out under default enrolment"),
    ("opt_in_adverse_take_up", {"H": 0.50, "M": 0.35, "L": 0.20, "N": 0.12}, "illustrative",
     "Higher-risk homes select in; insured homes at 0.7 times (cover overlap)"),
    ("ordinary_hardship_request", 0.5, "illustrative", "Share of affected who ask for hardship"),
    ("ordinary_hardship_months", 3, "illustrative", ""),
    ("hardship_only_months", 6, "design hypothesis", "Automatic pause for every displaced loan"),
    ("mortgage_rate_pa", 0.062, "illustrative", ""),
    ("living_cost_share", 0.55, "illustrative", "Non-housing living costs as a share of net income"),
    ("income_shock", 0.25, "illustrative", "Income lost while displaced, up to 3 months"),
    ("total_loss_probability", {"1.2-2.0": 0.2, ">2.0": 0.5}, "illustrative",
     "Depth alone cannot establish total loss: a structural draw is applied and verification "
     "takes until month 3"),
    ("voluntary_exit_probability", {"uninsured": 0.6, "insured": 0.3}, "illustrative",
     "Household choice after verified total loss; others rebuild"),
    ("sale_lag_months", 6, "illustrative", "Verification to settlement of the land sale"),
    ("land_share_of_value", 0.45, "illustrative", ""),
    ("post_flood_land_haircut", 0.5, "illustrative (direction from R source)",
     "PointData via Broker News (21 Mar 2024) reports land values 'halving' in North and South "
     "Lismore; no percentage given; graded R; applied to bands H and M"),
    ("selling_costs", 0.03, "illustrative", ""),
    ("residual_recovery_rate", 0.5, "illustrative", "Lender recovers half of unsecured residual"),
    ("regulatory_capital_relief", 0, "agreed (base case)", "Starter assumptions.csv"),
]
A = {k: v for k, v, _, _ in ASSUMPTIONS}

EVENTS = {
    "F10": {"label": "10% AEP (1 in 10)", "shocks": [("F10", 0)],
            "official_layer": "unavailable: inside the 2021 FRMS TUFLOW model zip; not extracted or verified"},
    "F100": {"label": "1% AEP (1 in 100)", "shocks": [("F100", 0)],
             "official_layer": "unavailable: inside the 2021 FRMS TUFLOW model zip; not extracted or verified"},
    "F200": {"label": "0.5% AEP (1 in 200)", "shocks": [("F200", 0)],
             "official_layer": "unavailable: 0.5% AEP availability in the FRMS not yet inspected; 0.2% is not relabelled"},
    "REPLAY": {"label": "February 2022 replay, with March 2022", "shocks": [("FEB", 0), ("MAR", 30)],
               "official_layer": "unavailable: Feb 2022 results 5.7 GB zip, NSW Govt Licence, limited external access; March dataset not inspected"},
}

POLICIES = {
    "baseline": "Baseline: existing cover and ordinary hardship",
    "hardship": "Hardship-only: automatic 6-month pause",
    "optin": "Tenara opt-in",
    "optout": "Tenara opt-out (default enrolment)",
    "optin_as": "Tenara opt-in with adverse selection",
}
ACCOM_PATHS = {"all": "Accommodation for every displaced pathway",
               "rebuild_relocate": "Accommodation for rebuild or relocation only"}
PAYERS = {"insurer": "Insurer settles shortfall", "lender": "Lender waives shortfall",
          "household": "Household retains shortfall"}

CENTS = 100


def c(aud: float) -> int:
    return int(round(aud * CENTS))


# ---------------------------------------------------------------------------------------------
# Pure arithmetic, checked against the starter oracle (amounts in any one unit).
# ---------------------------------------------------------------------------------------------
def accommodation_benefit(eligible: bool, displaced_cost: int, other_accom: int, cap: int) -> int:
    """Tenara's accommodation contribution: the cost not met by other cover, up to the cap."""
    if not eligible:
        return 0
    return min(cap, max(0, displaced_cost - other_accom))


def exit_settlement(exit_: bool, loan: int, net_sale: int, other_recovery: int, payer: str) -> dict:
    """Shortfall on voluntary exit after verified total loss, and who bears it. Surplus separate."""
    shortfall = max(0, loan - net_sale - other_recovery) if exit_ else 0
    surplus = max(0, net_sale + other_recovery - loan) if exit_ else 0
    return {
        "shortfall": shortfall,
        "insurer_debt": shortfall if payer == "insurer" else 0,
        "waiver": shortfall if payer == "lender" else 0,
        "borrower_residual": shortfall if payer == "household" else 0,
        "surplus": surplus,
    }


# ---------------------------------------------------------------------------------------------
# Synthetic terrain and cohort
# ---------------------------------------------------------------------------------------------
_RIVER_SEGS = []
for _pts in RIVERS.values():
    _xy = [to_xy(a, b) for a, b in _pts]
    _RIVER_SEGS += list(zip(_xy[:-1], _xy[1:]))


def dist_to_river(x: float, y: float) -> float:
    best = 1e12
    for (x1, y1), (x2, y2) in _RIVER_SEGS:
        dx, dy = x2 - x1, y2 - y1
        L = dx * dx + dy * dy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L))
        px, py = x1 + t * dx, y1 + t * dy
        d = (x - px) ** 2 + (y - py) ** 2
        if d < best:
            best = d
    return math.sqrt(best)


GIRARDS_HILL_XY = to_xy(-170, 30)


def ground_level(x: float, y: float, noise: float) -> float:
    """Synthetic ground level in metres (illustrative datum). Not a DEM."""
    d = dist_to_river(x, y)
    z = 7.4 + 6.8 * min(1.0, d / 1100.0) ** 0.8
    z += max(0.0, x - 6000.0) * 0.009                      # rise to the eastern ridges
    gx, gy = GIRARDS_HILL_XY
    z += 6.0 * math.exp(-(((x - gx) ** 2 + (y - gy) ** 2) / (2 * 380.0 ** 2)))
    return round(z + noise, 2)


@dataclass
class Home:
    home_id: str
    zone: str
    a: int
    b: int
    x: float
    y: float
    lender: str            # "CBA" or "other"
    ground_m: float = 0.0
    floor_basis: str = "known"
    floor_height_m: float | None = None
    hazard_risk_band: str = "N"
    starting_loan: int = 0
    property_value: int = 0
    cash_buffer: int = 0
    income: int = 0          # monthly net
    instalment: int = 0      # monthly
    existing_cover: bool = False
    draws: dict = field(default_factory=dict)


def _instalment(principal_cents: int, rate_pa: float, months: int = 300) -> int:
    r = rate_pa / 12
    return int(round(principal_cents * r / (1 - (1 + r) ** -months)))


def band_for(ground: float) -> str:
    lv = A["event_levels_m"]
    if ground < lv["F10"]:
        return "H"
    if ground < lv["F100"]:
        return "M"
    if ground < lv["FEB"] + 0.5:
        return "L"
    return "N"


def build_cohort(seed: int = SEED, cba_share: float | None = None, insured_share: float | None = None):
    """All mortgaged homes (dots); CBA's share of them is the fixed eligible cohort of 1,000."""
    cba_share = A["cba_share_of_mortgages"] if cba_share is None else cba_share
    insured_share = A["insured_share_flood"] if insured_share is None else insured_share
    n_total = int(round(COHORT_SIZE / cba_share))
    rng = random.Random(seed)
    weights = [z[3] for z in ZONES]
    homes: list[Home] = []
    taken = set()
    while len(homes) < n_total:
        zi = rng.choices(range(len(ZONES)), weights)[0]
        name, (ca, cb), (sa, sb), _ = ZONES[zi]
        a = int(round(rng.gauss(ca, sa)))
        b = int(round(rng.gauss(cb, sb)))
        if not (WINDOW["a_min"] + 10 < a < WINDOW["a_max"] - 10 and WINDOW["b_min"] + 10 < b < WINDOW["b_max"] - 10):
            continue
        if (a, b) in taken:
            continue
        x, y = to_xy(a, b)
        if dist_to_river(x, y) < 45:
            continue
        taken.add((a, b))
        homes.append(Home(home_id="", zone=name, a=a, b=b, x=x, y=y, lender="other"))
    # Stable order and ids: sort by position, then number.
    homes.sort(key=lambda h: (-h.a, h.b))
    for i, h in enumerate(homes):
        h.home_id = f"H{i + 1:04d}"
    # CBA share filter: exactly COHORT_SIZE homes, chosen uniformly (no spatial weighting assumed).
    for h in rng.sample(homes, COHORT_SIZE):
        h.lender = "CBA"
    for h in homes:
        hr = random.Random(f"{seed}:{h.home_id}")   # per-home stream: common random numbers
        h.ground_m = ground_level(h.x, h.y, hr.uniform(-0.6, 0.6))
        h.hazard_risk_band = band_for(h.ground_m)
        if hr.random() < A["floor_unknown_share"]:
            h.floor_basis = "unknown"
            h.floor_height_m = None
            hr.random()
        else:
            high_set = hr.random() < (A["high_set_share_floodplain"] if h.hazard_risk_band in "HM" else 0.15)
            h.floor_height_m = round(hr.uniform(2.0, 2.8) if high_set else hr.uniform(0.3, 0.8), 2)
        value = hr.lognormvariate(math.log(560_000), 0.22)
        if h.hazard_risk_band in "HM":
            value *= 0.85
        lvr = hr.uniform(0.35, 0.85)
        h.property_value = c(round(value, -3))
        h.starting_loan = c(round(value * lvr, -3))
        h.instalment = _instalment(h.starting_loan, A["mortgage_rate_pa"])
        # Serviceability: the instalment is at most 30% of net income at origination.
        h.income = max(c(round(hr.lognormvariate(math.log(8_200), 0.25), -1)), int(h.instalment / 0.30))
        h.cash_buffer = c(round(hr.lognormvariate(math.log(9_000), 0.9), -2))
        h.draws = {k: hr.random() for k in (
            "enrol", "insure", "hardship", "total_loss", "exit", "displace", "delay", "repair")}
    # Insured filter: exactly round(share * cohort) CBA homes hold flood cover, weighted by band
    # (Efraimidis-Spirakis weighted sampling without replacement on the fixed 'insure' draw).
    w = A["insured_weight_by_band"]
    cba = [h for h in homes if h.lender == "CBA"]
    n_ins = int(round(insured_share * len(cba)))
    keyed = sorted(cba, key=lambda h: -(max(h.draws["insure"], 1e-12) ** (1.0 / w[h.hazard_risk_band])))
    for h in keyed[:n_ins]:
        h.existing_cover = True
    return homes


def cohort_hash(homes) -> str:
    rows = [(h.home_id, h.lender, h.a, h.b, h.ground_m, h.floor_basis, h.floor_height_m,
             h.hazard_risk_band, h.starting_loan, h.cash_buffer, h.income, h.instalment,
             h.existing_cover, sorted(h.draws.items())) for h in homes]
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


# ---------------------------------------------------------------------------------------------
# Hazard
# ---------------------------------------------------------------------------------------------
def exposure(h: Home, level_code: str) -> dict:
    level = A["event_levels_m"][level_code]
    protected = h.zone == "Lismore CBD" and level < A["cbd_levee_crest_m"]
    over_ground = round(level - h.ground_m, 2)
    if protected or over_ground <= -1.0:
        return {"exposure_status": "unaffected", "floor_depth": None, "access": "open",
                "over_ground": over_ground}
    if over_ground <= 0:
        return {"exposure_status": "access", "floor_depth": None, "access": "cut",
                "over_ground": over_ground}
    if h.floor_basis == "unknown":
        return {"exposure_status": "unknown", "floor_depth": None, "access": "cut",
                "over_ground": over_ground}
    fd = round(over_ground - h.floor_height_m, 2)
    if fd <= 0:
        return {"exposure_status": "access", "floor_depth": fd, "access": "cut",
                "over_ground": over_ground}
    return {"exposure_status": "impacted", "floor_depth": fd, "access": "cut",
            "over_ground": over_ground}


def hazard_table(homes, event_id: str):
    rows = []
    for h in homes:
        for code, day in EVENTS[event_id]["shocks"]:
            e = exposure(h, code)
            rows.append({"event_id": event_id, "shock": code, "day": day, "home_id": h.home_id,
                         **e, "level_m": A["event_levels_m"][code], "datum": "illustrative (not AHD)",
                         "uncertainty": "floor unknown" if h.floor_basis == "unknown" else "synthetic surface",
                         "source_id": "FIX-01"})
    return rows


# ---------------------------------------------------------------------------------------------
# Simulation of one run: one event, one policy, one design
# ---------------------------------------------------------------------------------------------
@dataclass
class RunSpec:
    event: str
    policy: str
    accom_paths: str = "all"
    payer: str = "insurer"
    premium_aud: float | None = None
    take_up: float | None = None
    weekly_cap_aud: float | None = None

    def run_id(self, chash: str) -> str:
        blob = json.dumps({**asdict(self), "cohort": chash, "v": MODEL_VERSION, "seed": SEED}, sort_keys=True)
        return "R" + hashlib.sha256(blob.encode()).hexdigest()[:12]

    def scenario_hash(self) -> str:
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()[:16]


def enrolled(h: Home, spec: RunSpec) -> bool:
    if h.lender != "CBA":
        return False
    u = h.draws["enrol"]
    p = spec.policy
    if p == "optin":
        return u < (A["opt_in_take_up"] if spec.take_up is None else spec.take_up)
    if p == "optout":
        return u >= A["opt_out_rate"]
    if p == "optin_as":
        t = A["opt_in_adverse_take_up"][h.hazard_risk_band] * (0.7 if h.existing_cover else 1.0)
        return u < t
    if p == "optin_nochannel":       # sensitivity: opt-in with no assumed channel difference
        return u >= A["opt_out_rate"]
    return False


def _week_start(m: int) -> int:
    return round(m * 52 / 12)


def simulate(homes, spec: RunSpec, chash: str):
    """Returns (run_meta, ledger_rows, outcomes, timelines). Only CBA homes are simulated."""
    run_id = spec.run_id(chash)
    cba = [h for h in homes if h.lender == "CBA"]
    shocks = EVENTS[spec.event]["shocks"]
    cost_w = c(A["weekly_accommodation_cost_aud"])
    cap_w = c(A["tenara_weekly_cap_aud"] if spec.weekly_cap_aud is None else spec.weekly_cap_aud)
    premium = c(A["annual_premium_aud"] if spec.premium_aud is None else spec.premium_aud)
    r_m = A["mortgage_rate_pa"] / 12

    # Physical state is computed before and independently of the policy (acceptance 1).
    phys = {}
    n_displaced = 0
    for h in cba:
        ex = [exposure(h, code) for code, _ in shocks]
        first = ex[0]
        st = first["exposure_status"]
        d = h.draws
        weeks = 0
        damage = "none"
        total_loss = False
        pathway = "none"
        if st == "impacted":
            fd = first["floor_depth"]
            if fd < 0.3:
                damage, weeks = "minor", 4 + int(d["displace"] * 7)
                pathway = "repair"
            elif fd < 1.2:
                damage, weeks = "major", 20 + int(d["displace"] * 21)
                pathway = "repair"
            else:
                damage, weeks = "severe", 40 + int(d["displace"] * 31)
                p_tl = 0.5 if fd > 2.0 else 0.2
                total_loss = d["total_loss"] < p_tl
                pathway = "rebuild"
                if total_loss:
                    p_exit = A["voluntary_exit_probability"]["insured" if h.existing_cover else "uninsured"]
                    if d["exit"] < p_exit:
                        pathway = "relocate"
                        weeks = round((3 + A["sale_lag_months"]) * 52 / 12) + 4
                    else:
                        weeks = 70 + int(d["displace"] * 31)
        elif st in ("access", "unknown"):
            weeks = 1 + int(d["displace"] * (6 if st == "unknown" else 2))
            pathway = "access" if st == "access" else "assess"
        # Second shock: extends an open displacement; no new claim key, no second full payout.
        second_hit = False
        if len(ex) > 1 and ex[1]["exposure_status"] in ("impacted", "access", "unknown"):
            second_hit = True
            if weeks > 0:
                weeks += 6
            else:
                weeks = 2 + int(d["displace"] * 4)
                pathway = "access" if ex[1]["exposure_status"] != "unknown" else "assess"
        if weeks > 0:
            n_displaced += 1
        phys[h.home_id] = dict(status=st, exposures=ex, damage=damage, weeks=weeks,
                               total_loss=total_loss, pathway=pathway, second_hit=second_hit)
    scarcity = n_displaced / max(1, len(cba))
    max_delay = 1 + int(round(10 * scarcity))

    ledger, outcomes, timelines = [], [], {}

    for h in cba:
        P = phys[h.home_id]
        d = h.draws
        enr = enrolled(h, spec)
        rows = []
        tl = []

        def L(day, action, payer, payee, amount, benefit, basis, reason, key=""):
            rows.append({"run_id": run_id, "home_id": h.home_id, "day": day, "action": action,
                         "payer": payer, "payee": payee, "amount_cents": int(amount),
                         "benefit": benefit, "evidence_basis": basis, "decision_reason": reason,
                         "claim_key": key})

        if enr:
            if premium > 0:
                L(-30, "premium", "household", "Tenara carrier", premium, "cover",
                  "illustrative input", f"enrolled ({spec.policy}); premium bound before the event")
            tl.append((-30, "Enrolled in Tenara cover before the event", "design hypothesis"))
        elif spec.policy in ("optin", "optout", "optin_as"):
            tl.append((-30, "Not enrolled (opted out or did not take up): no Tenara benefits", "design hypothesis"))

        st = P["status"]
        if st == "impacted":
            tl.append((0, f"Flood over floor {P['exposures'][0]['floor_depth']:.2f} m: {P['damage']} damage", "synthetic fixture"))
        elif st == "access":
            tl.append((0, "Home dry above floor; access cut, household leaves", "synthetic fixture"))
        elif st == "unknown":
            tl.append((0, "Water on the lot; floor level unknown, assessment needed", "synthetic fixture"))
        if P["second_hit"]:
            tl.append((30, "Second flood (March): displacement extended; no second payout", "synthetic fixture"))

        # Tenara accommodation eligibility by design
        acc_eligible = enr and P["pathway"] in (
            ("repair", "rebuild", "relocate", "access", "assess") if spec.accom_paths == "all" else ("rebuild", "relocate"))
        if P["total_loss"]:
            tl.append((91, "Total loss verified", "illustrative input"))

        # Hardship
        pause_from, pause_to = None, None
        affected = P["weeks"] > 0
        if spec.policy == "hardship" and affected:
            pause_from, pause_to = 0, A["hardship_only_months"]
        elif affected and d["hardship"] < A["ordinary_hardship_request"]:
            pause_from, pause_to = 1, 1 + A["ordinary_hardship_months"]
        if pause_from is not None:
            tl.append((round(pause_from * 365 / 12), f"Lender hardship: repayments paused {pause_to - pause_from} months, interest capitalised", "illustrative input"))

        balance = h.starting_loan
        arrears = 0
        cash = h.cash_buffer
        default_ever = False
        arrears_ever = False
        cured = False
        insurer_weeks_left = A["home_insurer_accom_weeks"] if h.existing_cover else 0
        tenara_weeks_left = A["tenara_max_weeks"] if acc_eligible else 0
        delay = int(d["delay"] * max_delay) if P["weeks"] > 0 else 0
        weeks_needed = P["weeks"]
        days_displaced = weeks_needed * 7
        wk_funded = wk_household = wk_unhoused = 0
        unfunded_repair = 0
        exited = False
        sale_month = 3 + A["sale_lag_months"]
        residual_debt = 0
        tenara_accom = tenara_short = waiver = residual = surplus = 0
        home_ins_accom = home_ins_other = household_accom = 0
        cum_need = cum_recv = peak_need = 0
        housed_note = False
        first_day = {}
        n_weeks = {"ins": 0, "ten": 0, "hh": 0}

        for m in range(HORIZON_MONTHS):
            day_m = round(m * 365 / 12)
            shock_m = (P["weeks"] > 0) and m < math.ceil(weeks_needed * 12 / 52) and m < 3
            income = h.income - (int(h.income * A["income_shock"]) if shock_m else 0)
            cash += income - int(h.income * A["living_cost_share"])
            # Repair outlay for uninsured repairs and rebuilds (month 2)
            if m == 2 and P["damage"] != "none" and P["pathway"] in ("repair", "rebuild"):
                cost = {"minor": 20_000, "major": 70_000, "severe": 250_000}[P["damage"]]
                cost = c(cost)
                if h.existing_cover:
                    L(day_m, "repair_home_insurer", "home insurer", "builder", cost, "repair",
                      "illustrative input", "existing home and contents cover pays the repair")
                    home_ins_other += cost
                else:
                    paid = max(0, min(cash, cost))
                    if paid:
                        L(day_m, "repair_household", "household", "builder", paid, "repair",
                          "illustrative input", "uninsured repair paid from savings")
                    cash -= paid
                    unfunded_repair += cost - paid
                    cum_need += cost
                    if cost - paid > 0:
                        tl.append((day_m, f"Uninsured repair: ${(cost - paid) / 100:,.0f} unfunded", "illustrative input"))
            # Accommodation, weekly
            for w in range(_week_start(m), _week_start(m + 1)):
                if w >= weeks_needed:
                    break
                day_w = w * 7
                if w < delay:
                    wk_unhoused += 1
                    continue
                if not housed_note:
                    tl.append((day_w, "Temporary housing secured" + (f" after a wait of {delay} week{'s' if delay > 1 else ''}" if delay else ""), "illustrative input"))
                    housed_note = True
                other = cost_w if insurer_weeks_left > 0 else 0
                insurer_weeks_left -= 1 if other else 0
                t = accommodation_benefit(tenara_weeks_left > 0, cost_w, other, cap_w)
                tenara_weeks_left -= 1 if t else 0
                gap = cost_w - other - t
                cum_need += cost_w
                if other:
                    first_day.setdefault("ins", day_w)
                    n_weeks["ins"] += 1
                    L(day_w, "accom_home_insurer", "home insurer", "accommodation provider", other,
                      "accommodation", "illustrative input", "existing cover pays first",
                      f"{run_id}:{h.home_id}:ACC")
                    home_ins_accom += other
                    cum_recv += other
                if t:
                    first_day.setdefault("ten", day_w)
                    n_weeks["ten"] += 1
                    L(day_w, "accom_tenara", "Tenara carrier", "accommodation provider", t,
                      "accommodation", "illustrative input",
                      "top-up over other cover, capped" if other else "eligible pathway, capped",
                      f"{run_id}:{h.home_id}:ACC")
                    tenara_accom += t
                    cum_recv += t
                if gap > 0:
                    if cash >= gap:
                        first_day.setdefault("hh", day_w)
                        n_weeks["hh"] += 1
                        cash -= gap
                        L(day_w, "accom_household", "household", "accommodation provider", gap,
                          "accommodation", "illustrative input", "household pays the remainder")
                        household_accom += gap
                        wk_household += 1
                    else:
                        wk_unhoused += 1
                        cum_recv += 0
                        continue
                else:
                    wk_funded += 1
                peak_need = max(peak_need, cum_need - cum_recv)
            peak_need = max(peak_need, cum_need - cum_recv)
            if exited:
                continue
            # Voluntary exit settlement
            if P["pathway"] == "relocate" and m == sale_month:
                land = int(h.property_value * A["land_share_of_value"])
                if h.hazard_risk_band in "HM":
                    land = int(land * (1 - A["post_flood_land_haircut"]))
                net_land = int(land * (1 - A["selling_costs"]))
                recovery = c(320_000) if h.existing_cover else 0
                payout = balance + arrears
                payer = spec.payer if enr else "household"
                s = exit_settlement(True, payout, net_land, recovery, payer)
                L(day_m, "land_sale", "buyer", "lender", net_land, "exit", "illustrative input",
                  "land sold after verified total loss (net of selling costs)")
                if recovery:
                    L(day_m, "recovery_home_insurer", "home insurer", "lender", recovery, "exit",
                      "illustrative input", "applicable building claim applied once")
                    home_ins_other += recovery
                if s["insurer_debt"]:
                    L(day_m, "shortfall_tenara", "Tenara carrier", "lender", s["insurer_debt"], "exit",
                      "oracle-checked arithmetic", "insurer settles post-sale shortfall", f"{run_id}:{h.home_id}:EXIT")
                if s["waiver"]:
                    L(day_m, "shortfall_waiver", "lender", "household", s["waiver"], "exit",
                      "oracle-checked arithmetic", "lender waives shortfall (not a cash transfer)", f"{run_id}:{h.home_id}:EXIT")
                if s["borrower_residual"]:
                    L(day_m, "shortfall_residual", "household", "lender", s["borrower_residual"], "exit",
                      "oracle-checked arithmetic", "household retains shortfall as unsecured debt")
                if s["surplus"]:
                    L(day_m, "surplus_to_household", "lender", "household", s["surplus"], "exit",
                      "oracle-checked arithmetic", "surplus equity belongs to the household")
                    cash += s["surplus"]
                tenara_short += s["insurer_debt"]
                waiver += s["waiver"]
                residual += s["borrower_residual"]
                surplus += s["surplus"]
                residual_debt = s["borrower_residual"]
                tl.append((day_m, f"Land sold; loan paid out ${payout / 100:,.0f}; shortfall ${s['shortfall'] / 100:,.0f} "
                           + ({"insurer": "settled by insurer", "lender": "waived by lender", "household": "retained by household"}[payer] if s["shortfall"] else "")
                           + (f"; surplus ${s['surplus'] / 100:,.0f} to household" if s["surplus"] else ""),
                           "oracle-checked arithmetic"))
                if arrears > 0:
                    tl.append((day_m, "Settlement does not erase earlier arrears or default", "design rule"))
                balance = 0
                arrears = 0
                exited = True
                continue
            # Mortgage
            interest = int(balance * r_m)
            if pause_from is not None and pause_from <= m < pause_to:
                balance += interest
                L(day_m, "hardship_capitalised", "lender", "household", interest, "hardship",
                  "illustrative input", "repayment paused; interest capitalised (not a cash transfer)")
                continue
            due = h.instalment + arrears
            pay = max(0, min(cash, due))
            cash -= pay
            principal_paid = min(pay, h.instalment) - interest
            balance -= max(0, principal_paid)
            if principal_paid < 0:
                balance += -principal_paid
            arrears = due - pay if pay < due else 0
            if pay > h.instalment:
                arrears = max(0, arrears)
            if arrears > 0:
                if not arrears_ever:
                    tl.append((day_m, "First missed repayment: in arrears", "illustrative input"))
                arrears_ever = True
                L(day_m, "instalment_missed", "household", "lender", min(arrears, h.instalment), "mortgage",
                  "illustrative input", "instalment not paid in full")
            if arrears >= 3 * h.instalment and not default_ever:
                default_ever = True
                tl.append((day_m, "90 days in arrears: default", "illustrative input"))
            if default_ever and arrears == 0 and not cured:
                cured = True
                tl.append((day_m, "Arrears cleared (cured); the default stays on the record", "illustrative input"))

        if home_ins_accom:
            tl.append((first_day["ins"], f"Home insurer pays temporary accommodation: {n_weeks['ins']} weeks, ${home_ins_accom / 100:,.0f}", "illustrative input"))
        if tenara_accom:
            tl.append((first_day["ten"], f"Tenara pays accommodation: {n_weeks['ten']} weeks, ${tenara_accom / 100:,.0f}"
                       + (" (top-up after other cover, capped)" if home_ins_accom else " (capped)"), "design hypothesis"))
        if household_accom:
            tl.append((first_day["hh"], f"Household pays towards accommodation: {n_weeks['hh']} weeks, ${household_accom / 100:,.0f} in all", "illustrative input"))
        if wk_unhoused > delay:
            tl.append((delay * 7, f"{wk_unhoused - delay} further week{'s' if wk_unhoused - delay > 1 else ''} without secured housing: cash ran out", "illustrative input"))
        if weeks_needed > 0:
            end_txt = {"relocate": "Rehoused after the land sale", "rebuild": "Rebuilt home ready", "repair": "Repairs done, back home"}.get(P["pathway"], "Back home")
            tl.append((weeks_needed * 7, f"{end_txt}: displaced {weeks_needed} weeks", "illustrative input"))
        closing_debt = balance + arrears + residual_debt
        credit_loss = waiver + int(residual * (1 - A["residual_recovery_rate"]))
        equity = (surplus if exited else
                  int(h.property_value * (0.5 if (P["total_loss"] and P["pathway"] == "rebuild" and not h.existing_cover) else 1.0)) - balance - arrears)
        outcomes.append({
            "run_id": run_id, "home_id": h.home_id, "exposure_status": st, "damage": P["damage"],
            "pathway": P["pathway"], "total_loss": P["total_loss"], "second_hit": P["second_hit"],
            "enrolled": enr, "existing_cover": h.existing_cover, "band": h.hazard_risk_band,
            "days_displaced": days_displaced, "days_funded": wk_funded * 7,
            "days_household_paid": wk_household * 7, "days_unhoused": wk_unhoused * 7,
            "available_housing_days": (wk_funded + wk_household) * 7,
            "arrears_ever": arrears_ever, "default_ever": default_ever, "cured": cured,
            "closing_debt": closing_debt, "equity": equity, "lender_credit_loss": credit_loss,
            "premium": premium if enr else 0, "tenara_accom": tenara_accom, "tenara_shortfall": tenara_short,
            "carrier_gross_claims": tenara_accom + tenara_short, "waiver": waiver, "borrower_residual": residual,
            "surplus": surplus, "home_insurer_accom": home_ins_accom, "home_insurer_other": home_ins_other,
            "household_accom": household_accom, "unfunded_repair": unfunded_repair,
            "peak_funding_need": peak_need,
        })
        ledger += rows
        timelines[h.home_id] = sorted(tl, key=lambda t: t[0])

    meta = {"run_id": run_id, "spec": asdict(spec), "scenario_hash": spec.scenario_hash(),
            "cohort_hash": chash, "seed": SEED, "model_version": MODEL_VERSION,
            "n_cba": len(cba), "scarcity": round(scarcity, 4), "max_delay_weeks": max_delay}
    return meta, ledger, outcomes, timelines


# ---------------------------------------------------------------------------------------------
# Aggregation from the ledger (the only path to a displayed money figure)
# ---------------------------------------------------------------------------------------------
LEDGER_TO_TOTAL = {
    "premium": "premium", "accom_tenara": "tenara_accom", "shortfall_tenara": "tenara_shortfall",
    "shortfall_waiver": "waiver", "shortfall_residual": "borrower_residual",
    "surplus_to_household": "surplus", "accom_home_insurer": "home_insurer_accom",
    "accom_household": "household_accom",
}


def totals_from_ledger(ledger) -> dict:
    t = {v: 0 for v in LEDGER_TO_TOTAL.values()}
    for r in ledger:
        k = LEDGER_TO_TOTAL.get(r["action"])
        if k:
            t[k] += r["amount_cents"]
    t["carrier_gross_claims"] = t["tenara_accom"] + t["tenara_shortfall"]
    return t


def summarise(meta, ledger, outcomes) -> dict:
    t = totals_from_ledger(ledger)
    n = len(outcomes)
    enrolled_n = sum(o["enrolled"] for o in outcomes)

    def cnt(f):
        return sum(1 for o in outcomes if f(o))

    def per(x, d):
        return None if d == 0 else round(x / d)

    s = {
        "run_id": meta["run_id"], **meta["spec"], "eligible_loans": n, "enrolled": enrolled_n,
        "impacted": cnt(lambda o: o["exposure_status"] == "impacted"),
        "access_only": cnt(lambda o: o["exposure_status"] == "access"),
        "unknown": cnt(lambda o: o["exposure_status"] == "unknown"),
        "unaffected": cnt(lambda o: o["exposure_status"] == "unaffected"),
        "displaced": cnt(lambda o: o["days_displaced"] > 0),
        "total_loss": cnt(lambda o: o["total_loss"]),
        "voluntary_exit": cnt(lambda o: o["pathway"] == "relocate"),
        "days_displaced": sum(o["days_displaced"] for o in outcomes),
        "days_funded": sum(o["days_funded"] for o in outcomes),
        "days_household_paid": sum(o["days_household_paid"] for o in outcomes),
        "days_unhoused": sum(o["days_unhoused"] for o in outcomes),
        "arrears_ever": cnt(lambda o: o["arrears_ever"]),
        "default_ever": cnt(lambda o: o["default_ever"]),
        "closing_debt": sum(o["closing_debt"] for o in outcomes),
        "lender_credit_loss": sum(o["lender_credit_loss"] for o in outcomes),
        "unfunded_repair": sum(o["unfunded_repair"] for o in outcomes),
        "peak_funding_need": sum(o["peak_funding_need"] for o in outcomes),
        **t,
    }
    s["carrier_net_event"] = s["premium"] - s["carrier_gross_claims"]
    s["claims_per_eligible"] = per(s["carrier_gross_claims"], n)
    s["claims_per_participating"] = per(s["carrier_gross_claims"], enrolled_n)
    s["premium_per_participating"] = per(s["premium"], enrolled_n)
    return s
