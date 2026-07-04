#!/usr/bin/env python3
"""Identity-drift name remediation (category 1.1 / 1.3 / 1.9).

Strips leaked / randomized narrative names down to the canonical patient, mirroring
the Writer QC Kit's three identity-drift detectors, guarded by MED_CAPS / NARR_STOP /
facility words so real providers, roles, and facilities are never clobbered.

Reads canonical identity from the package sot.json. Run this when Step 1 or the
Writer QC Kit flags BLOCKER-class identity drift.

Usage:  python3 scripts/remediate_names.py <PACKAGE_DIR>
"""
import sys, re, os
from lib import canonical, world_files, edit_docx, MED_CAPS, NARR_STOP, FAC

def main(pkg):
    c = canonical(pkg)
    FN, LN = c["first"], c["last"]
    CNU = {FN.upper(), LN.upper()}; CNL = {FN.lower(), LN.lower()}

    def fix(t):
        # 1) ALL-CAPS "NAME NAME + verb" -> "The patient + verb"
        def r1(m):
            w1, w2 = m.group(1), m.group(2)
            if w1 in CNU or w2 in CNU or w1 in MED_CAPS or w2 in MED_CAPS: return m.group(0)
            return "The patient " + m.group(3)
        t = re.sub(r"\b([A-Z]{3,}[A-Z'\-]*)\s+([A-Z]{3,}[A-Z'\-]*)\s+"
                   r"(states|reports|presents|denies|complains|admits|returns|"
                   r"is (?:a |an )?(?:[A-Z][a-z]+ )?\d{1,3}[ \-]?(?:y\.?o\.?|year))", r1, t)
        # 2) honorific + wrong name -> "Mr. LAST"
        def r2(m):
            pl = {w.lower() for w in m.group(1).split()}
            if pl & CNL or pl & NARR_STOP: return m.group(0)
            return "Mr. " + LN
        t = re.sub(r"\b(?:Ms|Mrs|Miss|Mr)\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z'\-]+){0,2})", r2, t)
        # 3) Title-case name + narrative verb -> "The patient + verb"
        def r3(m):
            nm = m.group(1); pl = {w.lower() for w in nm.split()}
            if pl & CNL or pl & NARR_STOP or FAC.search(nm): return m.group(0)
            return "The patient " + m.group(2)
        t = re.sub(r"(?<![A-Za-z.])\b([A-Z][a-z]{2,}(?:\s+[A-Z][a-z'\-]+)?)\s+"
                   r"(reports|states|presents|denies|complains|admits|returns|"
                   r"was placed on|stopped taking|is a \d{1,3}\s*(?:yr|year|y\.?o))", r3, t)
        return re.sub(r"[ ]{2,}", " ", t)

    n = 0
    for f in world_files(pkg):
        if edit_docx(f, fix): n += 1
    print(f"remediate_names: canonical={c['name']} | identity-drift files fixed: {n}")
    return 0

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1])
