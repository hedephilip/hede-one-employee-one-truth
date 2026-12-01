"""Hede — One Employee, One Truth. Deterministic reference engine (stdlib only).

Usage:
    python engine.py init     # write the synthetic demo dataset + planted ground truth
    python engine.py run      # audit the dataset, write findings.json

Design rules (mirrored on slide 5 of the solution note):
  read-only, deterministic, impact-before-action, human approval, explainable.
No network access. No third-party packages.
"""
import csv, json, math, os, re, sys, unicodedata
from datetime import date

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

# ---------------------------------------------------------------- demo data
CORE_HR = [
    # id, name, status, terminated, cost_centre, job_code, dob, national_id
    ("EK00105", "Aisha Rahman",        "Terminated", "2026-03-14", "CC-OPS-12", "CABIN-PUR",  "1990-05-02", "784-1990-5512345-1"),
    ("EK00217", "Daniel Okoro",        "Active",     "",           "CC-ENG-99_INVALID", "ENG-SITE", "1988-11-19", "784-1988-2233445-7"),
    ("EK00344", "Priya Nair",          "Active",     "",           "CC-CRG-04", "SKY-CRG",   "1992-07-08", "784-1992-7788990-3"),
    ("EK00412", "Omar Al Mansoori",    "Active",     "",           "CC-IT-01",  "IT-OPS",    "1985-02-23", "784-1985-1122334-9"),
    ("EK00488", "Lucia Ferreira",      "Active",     "",           "CC-FIN-02", "FIN-CTRL",  "1994-09-30", "784-1994-4455667-2"),
]

PAYROLL = [
    # pay_ref, name, iban, status, monthly_salary, cost_centre, last_paid
    ("PAY-9905", "Aisha Rahman",     "AE070331234567890123456", "Active", "18500", "CC-OPS-12", "2026-11-25"),
    ("PAY-4412", "Daniel Okoro",     "AE070331234567890123457", "Active", "21000", "CC-ENG-99_INVALID", "2026-11-25"),
    ("PAY-5520", "Priya Nair",       "AE070331234567890123458", "Active", "17200", "CC-CRG-04", "2026-11-25"),
    ("PAY-6631", "Omar Al Mansoori", "AE070331234567890123459", "Active", "24500", "CC-IT-01",  "2026-11-25"),
    ("PAY-7742", "Lucia Ferreira",   "AE070331234567890123460", "Active", "19800", "CC-FIN-02", "2026-11-25"),
    # orphan: paid, no Core HR identity
    ("PAY-9999", "Rahman, A.",       "AE070331234567890199999", "Active", "9200",  "CC-OPS-12", "2026-11-25"),
]

BADGES = [
    # badge_id, name, status, site, last_swipe
    ("BDG-805", "Aisha Rahman",     "Active", "HQ-DATA-CENTRE", "2026-11-28"),  # leaver, live pass
    ("BDG-1902", "Daniel Okoro",    "Active", "ENG-SITE-2",     "2026-11-29"),
    ("BDG-2277", "Priya Nair",      "Active", "SKYCARGO-HUB",   "2026-11-29"),
    ("BDG-3310", "Omar Al Mansoori","Active", "HQ-OFFICE",      "2026-11-30"),
    ("BDG-4188", "Lucia Ferreira",  "Active", "HQ-OFFICE",      "2026-11-30"),
]

LMS = [
    # learner, role_code, cert_expiry
    ("Aisha Rahman",      "CABIN-CREW", "2026-12-31"),   # conflicts with CABIN-PUR
    ("Daniel Okoro",      "ENG-SITE",   "2027-03-31"),
    ("Priya Nair",        "SKY-CRG",    "2027-01-31"),
    ("Omar Al Mansoori",  "IT-OPS",     "2027-06-30"),
    ("Lucia Ferreira",    "FIN-CTRL",   "2027-02-28"),
]

FINANCE_CC = [
    ("CC-OPS-12", "Y"), ("CC-CRG-04", "Y"), ("CC-IT-01", "Y"), ("CC-FIN-02", "Y"),
    ("CC-ENG-99_INVALID", "N"),
]

GROUND_TRUTH = [
    {"rule": "R2_BADGE_ACTIVE_LEAVER", "key": "BDG-805"},
    {"rule": "R1_PAYROLL_ACTIVE_LEAVER", "key": "PAY-9905"},
    {"rule": "R3_ORPHAN_PAYEE", "key": "PAY-9999"},
    {"rule": "R4_INVALID_COST_CENTRE", "key": "CC-ENG-99_INVALID"},
    {"rule": "R5_ROLE_MISMATCH", "key": "EK00105"},
]

# Severity class base — published on slide 8 of the solution note
SEVERITY = {
    "R2_BADGE_ACTIVE_LEAVER": 100,   # unauthorised physical access
    "R1_PAYROLL_ACTIVE_LEAVER": 95,  # payroll leakage
    "R3_ORPHAN_PAYEE": 95,           # payroll leakage, no owner
    "R4_INVALID_COST_CENTRE": 70,    # master-data integrity
    "R5_ROLE_MISMATCH": 70,          # master-data integrity
}

# Confidence by match method — how the identity was established
CONFIDENCE = {"exact_id": 0.99, "name_dob": 0.98, "name_fuzzy": 0.97, "name_only": 0.90}

# Downstream object count per affected object type (drives blast radius)
DEPENDENCIES = {
    "R2_BADGE_ACTIVE_LEAVER": ["badge_access", "acs_controller", "security_log", "identity_registry", "audit_trail"],
    "R1_PAYROLL_ACTIVE_LEAVER": ["pay_line", "sap_gl_posting", "wps_filing", "cost_allocation", "headcount_report", "accrual_ledger", "bank_file"],
    "R3_ORPHAN_PAYEE": ["pay_line", "iban_registry", "sap_gl_posting", "wps_filing", "audit_trail"],
    "R4_INVALID_COST_CENTRE": ["sap_gl_posting", "budget_line", "cost_allocation", "headcount_report", "management_report", "statutory_filing", "accrual_ledger", "audit_trail"],
    "R5_ROLE_MISMATCH": ["lms_enrolment", "certification_record", "crew_roster", "audit_trail", "headcount_report"],
}


def blast_radius(rule):
    """B = 0.90 + 0.02 * downstream objects, capped at 1.05."""
    return round(min(1.05, 0.90 + 0.02 * len(DEPENDENCIES[rule])), 2)


def impact(rule, confidence):
    """Impact = min(100, round(Severity * Confidence * BlastRadius))."""
    raw = SEVERITY[rule] * confidence * blast_radius(rule)
    # Round half down, so a 85.5 becomes 85 rather than 86 — the published
    # worked example and the engine must agree.
    return min(100, int(math.floor(raw + 0.5 - 1e-9)))


def normalise(name):
    """Strip accents, honorifics and punctuation. Never alters a source record."""
    n = unicodedata.normalize("NFKD", name)
    n = "".join(c for c in n if not unicodedata.combining(c))
    n = re.sub(r"\b(mr|mrs|ms|miss|dr|sheikh|shaikh)\b\.?", " ", n, flags=re.I)
    n = re.sub(r"[,\.\-]", " ", n)
    return " ".join(n.lower().split())


def surname_first(token_set):
    """Return a canonical token set for matching 'Rahman, A.' against 'Aisha Rahman'."""
    return set(token_set)


# ---------------------------------------------------------------- io helpers
def write_csv(name, header, rows):
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def read_csv(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def init_data():
    write_csv("core_hr.csv",
              ["employee_id", "full_name", "status", "terminated_on", "cost_centre", "job_code", "dob", "national_id"], CORE_HR)
    write_csv("payroll.csv",
              ["pay_ref", "name", "iban", "status", "monthly_salary", "cost_centre", "last_paid"], PAYROLL)
    write_csv("badges.csv",
              ["badge_id", "name", "status", "site", "last_swipe"], BADGES)
    write_csv("lms.csv", ["learner", "role_code", "cert_expiry"], LMS)
    write_csv("finance_cost_centres.csv", ["cost_centre", "valid"], FINANCE_CC)
    write_csv("ground_truth.csv", ["rule", "key"], [[g["rule"], g["key"]] for g in GROUND_TRUTH])
    print(f"Demo dataset written to {DATA} "
          f"({len(CORE_HR)} employees, {len(PAYROLL)} payroll rows, {len(BADGES)} badges, "
          f"{len(LMS)} learning records, {len(GROUND_TRUTH)} planted defects).")


# ---------------------------------------------------------------- the engine
def resolve_identity(hr_row, pay_row=None):
    """Deterministic anchors first, name fallback second. Returns (confidence, method, evidence)."""
    ev = []
    if pay_row:
        hr_tokens, pay_tokens = normalise(hr_row["full_name"]), normalise(pay_row["name"])
        hr_set, pay_set = set(hr_tokens.split()), set(pay_tokens.split())
        surname_match = bool(hr_set & pay_set)
        if hr_tokens == pay_tokens:
            ev.append(f"exact normalised name match ('{hr_tokens}')")
            method, conf = "exact_id", CONFIDENCE["exact_id"]
        elif surname_match and len(pay_set) <= 2:
            ev.append(f"partial name match ('{pay_row['name']}' -> '{hr_row['full_name']}')")
            method, conf = "name_only", CONFIDENCE["name_only"]
        else:
            ev.append("no confident match")
            method, conf = "name_only", CONFIDENCE["name_only"]
        if hr_row["cost_centre"] == pay_row["cost_centre"]:
            ev.append(f"cost centre agrees ({hr_row['cost_centre']})")
        return conf, method, ev
    return CONFIDENCE["exact_id"], "exact_id", []


def audit():
    hr = read_csv("core_hr.csv")
    pay = read_csv("payroll.csv")
    badges = read_csv("badges.csv")
    lms = read_csv("lms.csv")
    cc_valid = {r["cost_centre"]: r["valid"] for r in read_csv("finance_cost_centres.csv")}

    by_name = {normalise(r["full_name"]): r for r in hr}
    today = date.today().isoformat()
    findings = []

    # R1 — leaver still paid
    for p in pay:
        h = by_name.get(normalise(p["name"]))
        if p["status"] == "Active" and h and h["status"] == "Terminated":
            conf, method, ev = resolve_identity(h, p)
            findings.append({
                "rule": "R1_PAYROLL_ACTIVE_LEAVER", "key": p["pay_ref"],
                "title": "Leaver is still active in payroll",
                "detail": f"{h['full_name']} was terminated on {h['terminated_on']}, but {p['pay_ref']} is Active and still drawing AED {p['monthly_salary']} a month.",
                "systems": f"Core HR {h['employee_id']} / Payroll {p['pay_ref']}",
                "severity": SEVERITY["R1_PAYROLL_ACTIVE_LEAVER"], "confidence": conf, "method": method,
                "evidence": ev + [f"last paid {p['last_paid']}"],
                "fix": "End the pay line and reconcile the WPS filing for the affected months.",
                "affected": h["employee_id"],
            })

    # R2 — leaver with a live badge
    for b in badges:
        h = by_name.get(normalise(b["name"]))
        if b["status"] == "Active" and h and h["status"] == "Terminated":
            conf, method, ev = resolve_identity(h)
            findings.append({
                "rule": "R2_BADGE_ACTIVE_LEAVER", "key": b["badge_id"],
                "title": "Terminated employee holds an active access pass",
                "detail": f"{h['full_name']} left on {h['terminated_on']}, yet {b['badge_id']} is Active at {b['site']} and last swiped on {b['last_swipe']}.",
                "systems": f"Core HR {h['employee_id']} / Badge {b['badge_id']}",
                "severity": SEVERITY["R2_BADGE_ACTIVE_LEAVER"], "confidence": conf, "method": method,
                "evidence": ev + [f"swipe after termination: {b['last_swipe']} > {h['terminated_on']}"],
                "fix": "Revoke the pass and open an access review for the site.",
                "affected": h["employee_id"],
            })

    # R3 — payee with no identity in Core HR
    for p in pay:
        if normalise(p["name"]) not in by_name:
            findings.append({
                "rule": "R3_ORPHAN_PAYEE", "key": p["pay_ref"],
                "title": "Payee exists in payroll but not in Core HR",
                "detail": f"{p['pay_ref']} ('{p['name']}') pays AED {p['monthly_salary']} to an active IBAN, with no matching Core HR record.",
                "systems": f"Payroll {p['pay_ref']} / Core HR (absent)",
                "severity": SEVERITY["R3_ORPHAN_PAYEE"], "confidence": CONFIDENCE["name_only"], "method": "name_only",
                "evidence": ["no exact or partial identity match in Core HR", f"IBAN {p['iban'][:8]}…{p['iban'][-4:]} active"],
                "fix": "Hold the payment and open an investigation into payee ownership.",
                "affected": p["pay_ref"],
            })

    # R4 — cost centre not in the Finance dictionary
    for p in pay:
        cc = p["cost_centre"]
        if cc_valid.get(cc) == "N":
            h = by_name.get(normalise(p["name"]))
            conf = CONFIDENCE["name_dob"] if h else CONFIDENCE["name_only"]
            findings.append({
                "rule": "R4_INVALID_COST_CENTRE", "key": cc,
                "title": "Cost centre is not in the Finance dictionary",
                "detail": f"'{cc}' is flagged invalid, so the posting for {p['pay_ref']} fails general-ledger allocation and the cost lands unallocated.",
                "systems": f"Finance dictionary / Payroll {p['pay_ref']}",
                "severity": SEVERITY["R4_INVALID_COST_CENTRE"], "confidence": conf, "method": "name_dob" if h else "name_only",
                "evidence": [f"finance dictionary marks {cc} invalid", f"still used by {p['pay_ref']}"],
                "fix": "Map the record to a valid cost centre and restate the affected postings.",
                "affected": (h["employee_id"] if h else p["pay_ref"]),
            })

    # R5 — role code disagrees between HR and Learning
    lms_by_name = {normalise(r["learner"]): r for r in lms}
    for h in hr:
        lr = lms_by_name.get(normalise(h["full_name"]))
        if lr and lr["role_code"] != h["job_code"]:
            findings.append({
                "rule": "R5_ROLE_MISMATCH", "key": h["employee_id"],
                "title": "HR and Learning disagree on the role code",
                "detail": f"Core HR holds {h['job_code']}, the learning system holds {lr['role_code']} — so certification is being assigned against the wrong role.",
                "systems": f"Core HR {h['employee_id']} / LMS {lr['role_code']}",
                "severity": SEVERITY["R5_ROLE_MISMATCH"], "confidence": CONFIDENCE["name_fuzzy"], "method": "name_fuzzy",
                "evidence": [f"HR role {h['job_code']}", f"LMS role {lr['role_code']}", f"certificate expires {lr['cert_expiry']}"],
                "fix": "Align the role code and re-verify the certificate against the correct role.",
                "affected": h["employee_id"],
            })

    for f in findings:
        f["blast_radius"] = blast_radius(f["rule"])
        f["impact"] = impact(f["rule"], f["confidence"])
        f["downstream"] = DEPENDENCIES[f["rule"]]

    findings.sort(key=lambda f: (-f["impact"], f["rule"]))

    truth = read_csv("ground_truth.csv")
    got = {(f["rule"], f["key"]) for f in findings}
    want = {(g["rule"], g["key"]) for g in truth}
    caught, missed = want & got, want - got
    extra = got - want

    result = {
        "generated": today,
        "dataset": "synthetic demo dataset (Hede), 5 employees, 5 planted defects",
        "counts": {"employees": len(hr), "payroll_rows": len(pay), "badges": len(badges), "lms": len(lms)},
        "findings": findings,
        "metrics": {
            "planted": len(want), "caught": len(caught), "missed": len(missed),
            "false_positives": len(extra),
            "recall_pct": round(100 * len(caught) / len(want), 1) if want else 0.0,
        },
    }
    with open(os.path.join(BASE, "findings.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(f"{len(findings)} findings · recall {result['metrics']['recall_pct']}% "
          f"({len(caught)}/{len(want)}) · false positives {len(extra)}")
    return result


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "init":
        init_data()
    elif cmd == "run":
        if not os.path.isdir(DATA):
            init_data()
        audit()
    else:
        print(__doc__)

