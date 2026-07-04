#!/usr/bin/env python3
"""STEP 2 of 3 - World Files QA Audit (v3).

Independent audit that catches what Step 1 missed. Two passes:
  Pass 1 malformed values (MRN/DOB, impossible vitals/clock times)
  Pass 2 cross-occurrence consistency (identifiers & recurring event dates that
         should be stable but hold >1 value - the valid-looking randomization
         a range check cannot see).

Read-only: produces QA_Step2of3_World_QA_Audit_Report.md with Fix/Decide/Note tags.
It does not edit files - findings route back to Step 1 fixes or to the writer.

Usage:  python3 scripts/step2_world_qa_audit.py <PACKAGE_DIR>
"""
import sys, re, os
from collections import defaultdict, Counter
from lib import canonical, world_text

def main(pkg):
    c = canonical(pkg)
    TXT = world_text(pkg)
    MRN, DOB = c["mrn"], c["dob"]
    findings = defaultdict(list)   # category -> [(file, note, tag)]

    # ---- Cat 1: identity cross-occurrence
    mrn, dob, contact = Counter(), Counter(), defaultdict(list)
    for fn, t in TXT.items():
        for v in set(re.findall(r"\bV\d{6}\b", t)): mrn[v] += 1
        for v in set(re.findall(r"(?i)(?:DOB|date of birth)[:\s]*([01]?\d/[0-3]?\d/\d{4})", t)): dob[v] += 1
        for m in re.finditer(r"(?i)(spouse|emergency contact|caregiver|next of kin|guarantor)"
                             r"\s*(?:name)?[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})", t):
            contact[m.group(2)].append((fn, m.group(1)))
    if len(mrn) > 1: findings["1 identity"].append(("(cross-file)", f"MRN holds {len(mrn)} values: {dict(mrn)}", "Fix"))
    else: findings["1 identity"].append(("(cross-file)", f"MRN single value: {list(mrn)}", "Note"))
    if len(dob) > 1: findings["1 identity"].append(("(cross-file)", f"DOB holds {len(dob)} values: {dict(dob)}", "Fix"))
    for nm, locs in contact.items():
        if nm.lower() not in (c["name"].lower()):
            findings["1 identity"].append((locs[0][0], f"contact-slot name '{nm}' in {locs[0][1]} slot - classify (keep if related person)", "Note"))

    # ---- Cat 3: identifiers enumerate + variance
    idpats = {"CLIA": r"\bCLIA[#:\s]*([0-9A-Z]{8,10})\b",
              "NPI": r"\bNPI[#:\s]*(\d{10})\b",
              "Accession": r"(?i)\baccession[#:\s]*([A-Z]?\d{5,})",
              "PriorAuth": r"(?i)\b(?:prior[- ]?auth|authorization)[#:\s]+([A-Z]?\d{4,})",
              "Order": r"(?i)\border[#:\s]+([A-Z]?\d{4,})"}
    for lbl, pat in idpats.items():
        vals = Counter()
        for t in TXT.values():
            for m in re.finditer(pat, t): vals[m.group(1)] += 1
        if len(vals) > 1:
            findings["3 identifiers"].append(("(cross-file)", f"{lbl} holds {len(vals)} distinct values (randomization?): {dict(list(vals.items())[:6])}", "Fix"))
        elif vals:
            findings["3 identifiers"].append(("(cross-file)", f"{lbl} single value - OK", "Note"))

    # ---- Cat 4: recurring event-date variance
    events = {"tracheostomy": r"trache(?:ostomy|otomy)[^.\n]{0,40}?(\d{1,2}/\d{1,2}/\d{2,4})",
              "radiation completion": r"(?i)radiation[^.\n]{0,30}complet[^.\n]{0,20}?(\d{1,2}/\d{1,2}/\d{2,4})",
              "biopsy": r"(?i)biopsy[^.\n]{0,30}?(\d{1,2}/\d{1,2}/\d{2,4})",
              "surgery": r"(?i)surgery[^.\n]{0,30}?(\d{1,2}/\d{1,2}/\d{2,4})"}
    for lbl, pat in events.items():
        vals = Counter()
        for t in TXT.values():
            for m in re.finditer(pat, t, re.I): vals[m.group(1)] += 1
        if len(vals) > 1:
            findings["4 event-date variance"].append(("(cross-file)",
                f"'{lbl}' holds {len(vals)} dates {dict(vals)} - confirm distinct events vs randomization", "Decide"))

    # ---- Cat 4: impossible vitals / clock times
    for fn, t in TXT.items():
        for m in re.finditer(r"(?i)\bheart rate[:\s]+(\d{3,})\b", t):
            if int(m.group(1)) > 250: findings["4 impossible value"].append((fn, f"heart rate {m.group(1)} (>250) - verify not I&O/atrial", "Decide"))
        for m in re.finditer(r"(?i)\bT(?:emp)?[:\s]+(\d{3,})\b", t):
            findings["4 impossible value"].append((fn, f"temp {m.group(1)} - check missing decimal", "Decide"))

    # ---- Cat 5: hygiene
    for fn, t in TXT.items():
        if re.search(r"PROJECT SANCTUM|FOR AI EVALUATION|python-docx|de-?identif", t, re.I):
            findings["5 hygiene"].append((fn, "banner / pipeline phrase present", "Fix"))
        if len(t.strip()) < 120:
            findings["5 hygiene"].append((fn, f"very short body ({len(t.strip())} chars)", "Decide"))

    write_report(pkg, c, findings)
    n_fix = sum(1 for cat in findings for _,_,tag in findings[cat] if tag == "Fix")
    print(f"Step 2 audit complete: {n_fix} Fix item(s) across {len(findings)} categories -> QA_Step2of3 report")
    return 0

def write_report(pkg, c, findings):
    L = ["# Step 2 of 3 - World Files QA Audit (v3)",
         f"**World:** {c['name']} - MRN {c['mrn']} - DOB {c['dob']}",
         "Independent audit (read-only). Tags: Fix / Decide / Note.", ""]
    order = ["1 identity", "3 identifiers", "4 event-date variance", "4 impossible value", "5 hygiene"]
    for cat in order:
        L += [f"## {cat}"]
        if findings.get(cat):
            L += ["| File | Finding | Tag |", "|---|---|---|"] + [f"| {a} | {b} | {t} |" for a,b,t in findings[cat]]
        else:
            L += ["No findings."]
        L += [""]
    fixes = [(cat,a,b) for cat in findings for a,b,t in findings[cat] if t == "Fix"]
    L += ["## Top-line summary",
          f"- **Fix items (do before Golden/Grader): {len(fixes)}**"]
    for cat,a,b in fixes: L += [f"  - [{cat}] {a}: {b}"]
    L += ["- Decide/Note items: team discretion (see categories above).", "",
          "**Next:** resolve Fix items (via Step 1 re-run), then run Step 3 (v5 grade)."]
    open(os.path.join(pkg, "QA_Step2of3_World_QA_Audit_Report.md"), "w", encoding="utf-8").write("\n".join(L))

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1])
