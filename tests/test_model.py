"""Acceptance tests for the Lismore simulation (BRIEF.md, acceptance 1 and 2). Standard library only.

Model: claude-opus-5-5, effort high. Run: python3 -m unittest discover -s tests -v
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "model"))

from lismore_sim import (  # noqa: E402
    A, EVENTS, POLICIES, ACCOM_PATHS, PAYERS, COHORT_SIZE, RunSpec, accommodation_benefit,
    build_cohort, cohort_hash, exit_settlement, simulate, summarise, totals_from_ledger, c,
)

HOMES = build_cohort()
CH = cohort_hash(HOMES)
CACHE = {}


def run(spec):
    k = json.dumps(spec.__dict__, sort_keys=True)
    if k not in CACHE:
        CACHE[k] = simulate(HOMES, spec, CH)
    return CACHE[k]


class Arithmetic(unittest.TestCase):
    def test_oracle_cases_through_model_functions(self):
        with open(os.path.join(ROOT, "inputs", "starter", "oracle.json")) as f:
            rows = json.load(f)
        for r in rows:
            acc = accommodation_benefit(r["eligible"], r["displaced_cost"], r["other_accom"], r["cap"])
            s = exit_settlement(r["exit"], r["loan"], r["net_sale"], r["other_recovery"], r["payer"])
            got = {"tenara_accom": acc, **{k: s[k] for k in ("shortfall", "insurer_debt", "waiver", "borrower_residual")}}
            self.assertEqual(got, r["expected"], r["id"])

    def test_starter_comparator_on_implementation_export(self):
        with tempfile.TemporaryDirectory() as d:
            sys.path.insert(0, os.path.join(ROOT, "model"))
            from build import oracle_export
            out = os.path.join(d, "actual.json")
            oracle_export(os.path.join(ROOT, "inputs", "starter"), out)
            r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "inputs", "starter", "check.py"), out],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("PASS: 5", r.stdout)

    def test_partial_other_cover_and_cap(self):
        self.assertEqual(accommodation_benefit(True, c(650), c(300), c(600)), c(350))
        self.assertEqual(accommodation_benefit(True, c(650), c(0), c(600)), c(600))
        self.assertEqual(accommodation_benefit(True, c(650), c(650), c(600)), 0)   # duplicate cover: no top-up
        self.assertEqual(accommodation_benefit(True, c(650), c(900), c(600)), 0)   # floored at zero

    def test_upside_equity_belongs_to_household(self):
        s = exit_settlement(True, c(200_000), c(180_000), c(60_000), "insurer")
        self.assertEqual(s["shortfall"], 0)
        self.assertEqual(s["surplus"], c(40_000))
        self.assertEqual(s["insurer_debt"], 0)


class Cohort(unittest.TestCase):
    def test_fixed_cohort_and_filters(self):
        cba = [h for h in HOMES if h.lender == "CBA"]
        self.assertEqual(len(cba), COHORT_SIZE)
        self.assertEqual(len(HOMES), round(COHORT_SIZE / A["cba_share_of_mortgages"]))
        self.assertEqual(sum(h.existing_cover for h in cba), round(A["insured_share_flood"] * COHORT_SIZE))
        self.assertTrue(all(not h.existing_cover for h in HOMES if h.lender != "CBA"))

    def test_insured_share_leans_to_lower_risk(self):
        cba = [h for h in HOMES if h.lender == "CBA"]
        by = defaultdict(list)
        for h in cba:
            by[h.hazard_risk_band].append(h.existing_cover)
        rate = {k: sum(v) / len(v) for k, v in by.items()}
        self.assertLess(rate["H"], rate["N"])
        self.assertLess(rate["M"], rate["N"])

    def test_deterministic_and_stable_ids(self):
        h2 = build_cohort()
        self.assertEqual(cohort_hash(h2), CH)
        self.assertEqual([h.home_id for h in h2], [h.home_id for h in HOMES])
        self.assertEqual(len({h.home_id for h in HOMES}), len(HOMES))

    def test_unknown_and_unaffected_states_present(self):
        meta, led, out, _ = run(RunSpec("REPLAY", "baseline"))
        st = Counter(o["exposure_status"] for o in out)
        for k in ("impacted", "access", "unknown", "unaffected"):
            self.assertGreater(st[k], 0, k)


PHYS = ("exposure_status", "damage", "pathway", "total_loss", "second_hit", "days_displaced")


class Invariance(unittest.TestCase):
    def test_same_physical_event_across_policies_designs_and_price(self):
        for ev in EVENTS:
            ref = None
            specs = [RunSpec(ev, p, a, y) for p in POLICIES for a in ACCOM_PATHS for y in PAYERS]
            specs += [RunSpec(ev, "optout", premium_aud=0), RunSpec(ev, "optout", premium_aud=5000)]
            for s in specs:
                _, _, out, _ = run(s)
                phys = [tuple(o[k] for k in PHYS) for o in out]
                if ref is None:
                    ref = phys
                self.assertEqual(phys, ref, f"{ev} {s}")

    def test_only_cba_homes_simulated(self):
        _, led, out, _ = run(RunSpec("F100", "optout"))
        cba = {h.home_id for h in HOMES if h.lender == "CBA"}
        self.assertEqual({o["home_id"] for o in out}, cba)
        self.assertTrue({r["home_id"] for r in led} <= cba)

    def test_reproducible_run_id_and_ledger(self):
        s = RunSpec("REPLAY", "optin_as", "rebuild_relocate", "lender")
        m1, l1, _, _ = simulate(HOMES, s, CH)
        m2, l2, _, _ = simulate(build_cohort(), s, cohort_hash(build_cohort()))
        self.assertEqual(m1["run_id"], m2["run_id"])
        h = lambda L: hashlib.sha256(json.dumps(L, sort_keys=True).encode()).hexdigest()
        self.assertEqual(h(l1), h(l2))


class Benefits(unittest.TestCase):
    def test_opt_outs_and_non_enrolled_receive_nothing(self):
        for p in POLICIES:
            for ev in EVENTS:
                _, led, out, _ = run(RunSpec(ev, p))
                enrolled = {o["home_id"] for o in out if o["enrolled"]}
                for r in led:
                    if r["payer"] == "Tenara carrier" or r["action"] == "premium":
                        self.assertIn(r["home_id"], enrolled, f"{p} {ev} {r}")
                if p in ("baseline", "hardship"):
                    self.assertEqual(len(enrolled), 0)

    def test_zero_damage_zero_claims(self):
        _, _, out, _ = run(RunSpec("REPLAY", "optout"))
        for o in out:
            if o["exposure_status"] == "unaffected":
                self.assertEqual(o["carrier_gross_claims"], 0)
                self.assertEqual(o["days_displaced"], 0)

    def test_missing_floor_never_total_loss(self):
        for ev in EVENTS:
            _, _, out, _ = run(RunSpec(ev, "optout"))
            for o in out:
                if o["exposure_status"] == "unknown":
                    self.assertFalse(o["total_loss"])
                    self.assertNotEqual(o["pathway"], "relocate")

    def test_weekly_cap_and_maximum_weeks(self):
        _, led, _, _ = run(RunSpec("REPLAY", "optout"))
        weeks = Counter()
        for r in led:
            if r["action"] == "accom_tenara":
                self.assertLessEqual(r["amount_cents"], c(A["tenara_weekly_cap_aud"]))
                weeks[r["home_id"]] += 1
        self.assertTrue(weeks)
        self.assertLessEqual(max(weeks.values()), A["tenara_max_weeks"])

    def test_duplicate_cover_tops_up_only(self):
        _, led, _, _ = run(RunSpec("REPLAY", "optout"))
        ins = defaultdict(dict)
        for r in led:
            if r["action"] in ("accom_home_insurer", "accom_tenara"):
                ins[(r["home_id"], r["day"])][r["action"]] = r["amount_cents"]
        cost = c(A["weekly_accommodation_cost_aud"])
        for k, v in ins.items():
            self.assertLessEqual(sum(v.values()), cost, k)

    def test_second_flood_no_second_payout(self):
        _, led, out, _ = run(RunSpec("REPLAY", "optout"))
        self.assertTrue(any(o["second_hit"] for o in out))
        exits = Counter(r["claim_key"] for r in led if r["claim_key"].endswith(":EXIT"))
        self.assertTrue(exits)
        self.assertEqual(max(exits.values()), 1)
        keys = {r["claim_key"] for r in led if r["claim_key"]}
        for k in keys:
            self.assertTrue(k.endswith(":ACC") or k.endswith(":EXIT"))

    def test_payer_variants_move_the_shortfall_only(self):
        res = {y: run(RunSpec("REPLAY", "optout", "all", y)) for y in PAYERS}
        t = {y: totals_from_ledger(v[1]) for y, v in res.items()}
        self.assertEqual(t["insurer"]["tenara_shortfall"], t["lender"]["waiver"])
        # Non-enrolled households retain their shortfall in every variant.
        self.assertEqual(t["insurer"]["tenara_shortfall"] + t["insurer"]["borrower_residual"],
                         t["household"]["borrower_residual"])
        self.assertEqual(t["lender"]["borrower_residual"], t["insurer"]["borrower_residual"])
        self.assertEqual(t["lender"]["tenara_shortfall"], 0)

    def test_settlement_does_not_erase_default(self):
        _, _, out, tl = run(RunSpec("REPLAY", "baseline"))
        hit = [o for o in out if o["pathway"] == "relocate" and o["default_ever"]]
        for o in hit:
            self.assertTrue(o["default_ever"])
            self.assertTrue(any("does not erase" in t[1] for t in tl[o["home_id"]]))


class Reconciliation(unittest.TestCase):
    def test_every_run_reconciles_ledger_to_outcomes_to_summary(self):
        keys = ("premium", "tenara_accom", "tenara_shortfall", "waiver", "borrower_residual", "surplus",
                "home_insurer_accom", "household_accom", "carrier_gross_claims")
        for ev in EVENTS:
            for p in POLICIES:
                for a in ACCOM_PATHS:
                    for y in PAYERS:
                        m, led, out, _ = run(RunSpec(ev, p, a, y))
                        s = summarise(m, led, out)
                        t = totals_from_ledger(led)
                        for k in keys:
                            self.assertEqual(s[k], t[k], k)
                            self.assertEqual(s[k], sum(o[k] for o in out), f"{k} {ev} {p} {a} {y}")
                        per_home = defaultdict(int)
                        for r in led:
                            if r["action"] == "accom_tenara":
                                per_home[r["home_id"]] += r["amount_cents"]
                        for o in out:
                            self.assertEqual(o["tenara_accom"], per_home.get(o["home_id"], 0))

    def test_zero_premium_and_zero_enrolment_denominators(self):
        m, led, out, _ = run(RunSpec("F100", "optout", premium_aud=0))
        s = summarise(m, led, out)
        self.assertEqual(s["premium"], 0)
        self.assertFalse(any(r["action"] == "premium" for r in led))
        self.assertEqual(s["premium_per_participating"], 0)
        m, led, out, _ = run(RunSpec("F100", "optin", take_up=0.0))
        s = summarise(m, led, out)
        self.assertEqual(s["enrolled"], 0)
        self.assertIsNone(s["claims_per_participating"])

    def test_no_channel_difference_sensitivity(self):
        a = summarise(*run(RunSpec("F100", "optin_nochannel"))[:3])
        b = summarise(*run(RunSpec("F100", "optout"))[:3])
        for k in ("enrolled", "carrier_gross_claims", "days_unhoused", "default_ever"):
            self.assertEqual(a[k], b[k], k)


if __name__ == "__main__":
    unittest.main()
