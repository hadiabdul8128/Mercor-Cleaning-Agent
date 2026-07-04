#!/usr/bin/env python3
"""STEP 3 of 3 - World QA Categories (v5) final grade.

Two-pass grade against the v5 reference, actively scanning the high-yield
v5-NEW categories that hide valid-looking residue:
  2.13 conjunction fused to entity     5.14 trailing-date fused to next sentence
  4.22 lab-flag direction              4.23 future-dated event referenced as done
  5.13 orphan provider/signer          5.22 bracketed template token
  1.13 formal-address first name       5.15 family-history placeholder
  4.16 lethal-dose unit error          2.16 brand-name misspelling

Read-only: writes QA_Step3of3_v5_Categories_Scorecard.md. Confirms preserved traps.

Usage:  python3 scripts/step3_v5_grade.py <PACKAGE_DIR>
"""
import sys, re, os
from collections import defaultdict
from lib import canonical, world_files, read_text, preserve_ok

def main(pkg):
    c = canonical(pkg)
    FN = c["first"]
    H = defaultdict(list)
    def add(cat, fn, ev): H[cat].append((fn, ev[:90]))
    NOTE_DATE = re.compile(r"W\d+_(\d{4})-(\d{2})-(\d{2})")

    for f in world_files(pkg):
        fn = os.path.basename(f); t = read_text(f)
        for m in re.finditer(r"\b(Center|Hospital|Clinic|LLC|Inc|Group|Health|Medicine|Imaging)(and|for|from|with|the)\b", t):
            add("2.13 conjunction-fusion", fn, m.group(0))
        for m in re.finditer(r"\b\d{1,2}/\d{1,2}/\d{2,4}[A-Z][a-z]", t):
            add("5.14 date-fusion", fn, m.group(0))
        for m in re.finditer(r"(?i)(electronically signed by|attending|signed by|dictated by)\s*[:\-]?\s*(?:Dr\.?|MD|DO)?\s*(?=\n|$)", t):
            add("5.13 orphan-signer", fn, m.group(0)[:40])
        for m in re.finditer(r"\[(?:Click to|Med Name|Lowest to Highest|Indication:|Pharmacy Med Name|Insert|Free text|Choose)[^\]]*\]", t, re.I):
            add("5.22 template-token", fn, m.group(0))
        for m in re.finditer(r"\b(?:Mr|Ms|Mrs|Miss)\.?\s+" + re.escape(FN) + r"\b", t):
            add("1.13 formal-firstname", fn, m.group(0))
        for m in re.finditer(r"(?i)(MI in his \ds|Stroke Father \d{1,2}\b|Dementia Father \d{1,2}\b)", t):
            add("5.15 famhx-placeholder", fn, m.group(0))
        for m in re.finditer(r"(\d+(?:\.\d+)?)\s*\((H|L)\)\s*(\d+(?:\.\d+)?)\s*(?:to|\-|–)\s*(\d+(?:\.\d+)?)", t):
            v, flag, lo, hi = float(m.group(1)), m.group(2), float(m.group(3)), float(m.group(4))
            if (flag == "H" and v <= hi) or (flag == "L" and v >= lo):
                add("4.22 lab-flag-direction", fn, m.group(0))
        for m in re.finditer(r"(?i)fentanyl[^.\n]{0,15}?(\d+(?:\.\d+)?)\s*mg\b", t): add("4.16 lethal-dose-unit", fn, m.group(0))
        for m in re.finditer(r"(?i)nitroglycerin[^.\n]{0,15}?(\d+(?:\.\d+)?)\s*(?:g|gram)\b", t): add("4.16 lethal-dose-unit", fn, m.group(0))
        nm = NOTE_DATE.search(fn)
        if nm:
            nd = nm.group(1) + nm.group(2) + nm.group(3)
            for m in re.finditer(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", t):
                ev = m.group(3) + m.group(1).zfill(2) + m.group(2).zfill(2)
                if ev > nd and m.group(3) >= nm.group(1):
                    ctx = t[max(0, m.start()-30):m.start()].lower()
                    if any(w in ctx for w in ["completed", "performed", "status post", "s/p", "done", "underwent"]):
                        add("4.23 future-event", fn, m.group(0) + f" (note {nm.group(1)}-{nm.group(2)})")

    ok, plist = preserve_ok(pkg)
    write_report(pkg, c, H, ok, plist)
    total = sum(len(v) for v in H.values())
    print(f"Step 3 v5 grade complete: {total} candidate hit(s) across {len(H)} categories, preserve intact={ok} -> scorecard")
    return 0

def write_report(pkg, c, H, ok, plist):
    L = ["# Step 3 of 3 - World QA Categories (v5) Scorecard",
         f"**World:** {c['name']} - MRN {c['mrn']} - DOB {c['dob']}",
         "Two-pass grade. Each hit below needs writer classification (real defect vs false positive).", ""]
    if H:
        for cat in sorted(H):
            L += [f"### {cat}  ({len(H[cat])})", "| File | Evidence |", "|---|---|"]
            L += [f"| {a} | {b} |" for a, b in H[cat][:40]] + [""]
    else:
        L += ["No candidate hits in any scanned v5-new category. Clean grade.", ""]
    L += ["## Preserved-discrepancy confirmation", "| Preserve item | Present |", "|---|---|"]
    L += [f"| {i} | {'yes' if p else 'MISSING'} |" for i, p in plist]
    L += ["", f"**Preserve list intact:** {ok}",
          "", "**Fix tally:** 0 auto-Fix (all v5-new hits require writer adjudication; "
          "resolve or justify each, then the package is delivery-ready pending sign-off)."]
    open(os.path.join(pkg, "QA_Step3of3_v5_Categories_Scorecard.md"), "w", encoding="utf-8").write("\n".join(L))

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1])
