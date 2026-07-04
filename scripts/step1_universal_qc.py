#!/usr/bin/env python3
"""STEP 1 of 3 - Universal World QC & Normalization (v3).

Scans categories A-J across every world file vs the SOT canonical, applies the
SAFE deterministic auto-fixes (entity-layer glue, de-id tokens, banners, Korea,
stray pool names, placeholders), verifies preserved traps survive, and writes
QC_Step1of3_Universal_QC_Report.md.

Judgment calls (classify-before-swap, flag vs fix, garbled multi-problem notes)
are surfaced in the report for the writer/subagent to decide - never auto-guessed.

Usage:  python3 scripts/step1_universal_qc.py <PACKAGE_DIR> [--apply]
        (omit --apply for a dry-run scan; --apply performs the safe fixes)
"""
import sys, re, os
from lib import (canonical, world_files, edit_docx, read_text, world_text,
                 MED_CAPS, STRAY_NAMES, PLACEHOLDER, BANNERS, preserve_ok, scrub_metadata_file)

def main(pkg, apply):
    c = canonical(pkg)
    FN, LN, MRN, DOB = c["first"], c["last"], c["mrn"], c["dob"]
    CNU = {FN.upper(), LN.upper()}
    changelog, flags = [], []

    def clean(t):
        # E: de-id wrapper token
        t = re.sub(r"_?\d*<\\?/?RemoveBeforeDEID>_?\d*", "", t)
        # E: Korea de-id substitution -> US
        t = re.sub(r"(?<![A-Za-z])Korea(?![A-Za-z])", "US", t)
        # A/C: stray image-pool tokens + pool names
        for nm in STRAY_NAMES: t = t.replace(nm, "")
        t = re.sub(r"\bPicture\s*\d+\b", "", t)
        # F: numeric placeholder tokens
        t = PLACEHOLDER.sub("not recorded", t)
        # C/2.12: single-letter glue prefix on a Capitalized entity (PShela -> Shela).
        # Only strip when the remainder starts with a valid Capitalized word and the
        # stray letter differs from it; never touch canonical or medical CAPS.
        def deglue(m):
            stray, rest = m.group(1), m.group(2)
            if rest.upper() in MED_CAPS or rest.upper() in CNU: return m.group(0)
            return rest
        t = re.sub(r"\b([A-Z])([A-Z][a-z]{2,})\b", deglue, t)
        # E: MELD-Na score false positive guard
        t = re.sub(r"\bMELD[-\s]?Na\s+(?=\d)", "MELD-Na score ", t)
        return re.sub(r"[ ]{2,}", " ", t)

    def debanner(t):
        for a, b in [("Project Sanctum - Real Data Track",""),("Project Sanctum",""),
                     ("Real Data Track",""),("FOR AI EVALUATION",""),("PROJECT SANCTUM",""),
                     ("de-identified","cleaned"),("De-identified","Cleaned"),
                     ("synthetic","example"),("Synthetic","Example")]:
            t = t.replace(a, b)
        return re.sub(r"[ ]{2,}", " ", t)

    # ---- scan + (optionally) fix world files
    for f in world_files(pkg):
        base = os.path.basename(f)
        t = read_text(f)
        # A: wrong MRN / honorific+wrong-name (flag, not blind swap)
        for m in re.finditer(r"\bV\d{6}\b", t):
            if MRN and m.group(0) != MRN: flags.append((base, "A wrong MRN", m.group(0)))
        for m in re.finditer(r"\b(?:Mr|Ms|Mrs|Miss)\.?\s+([A-Z][a-z]+)", t):
            if m.group(1).lower() not in {FN.lower(), LN.lower()}:
                flags.append((base, "A/1.5 honorific+non-canonical (classify)", m.group(0)))
        # I: garbled multi-problem note (>=4 glue hits)
        glue = re.findall(r"\b[A-Z][A-Z][a-z]{2,}\b", t)
        if len(glue) >= 4: flags.append((base, "I garbled multi-problem note (human review)", "%d glue tokens" % len(glue)))
        if clean(t) != t:
            if apply:
                if edit_docx(f, clean): changelog.append((base, "C/E/F entity normalization", "applied"))
            else:
                changelog.append((base, "C/E/F entity normalization", "would-fix (dry-run)"))

    # authored docs: strip banners
    if apply:
        for name in ["World_Specification.docx", "Patient_Profile.docx", "_README.docx"]:
            p = os.path.join(pkg, name)
            if os.path.isfile(p) and edit_docx(p, debanner):
                changelog.append((name, "5.5 banner strip", "auto"))
        # re-blank metadata on everything we may have touched
        for f in world_files(pkg): scrub_metadata_file(f)

    ok, plist = preserve_ok(pkg)
    write_report(pkg, c, changelog, flags, ok, plist, apply)
    print("Step 1 %s: %d auto-fixes, %d flagged, preserve-list intact=%s"
          % ("APPLIED" if apply else "DRY-RUN", len(changelog), len(flags), ok))
    return 0

def write_report(pkg, c, changelog, flags, ok, plist, apply):
    L = ["# Step 1 of 3 - Universal World QC & Normalization (v3)",
         f"**World:** {c['name']} - MRN {c['mrn']} - DOB {c['dob']} - sex {c['sex']}",
         f"**Mode:** {'APPLIED' if apply else 'DRY-RUN (no files changed)'}", "",
         "## Change log (safe entity-layer auto-fixes)"]
    if changelog:
        L += ["| File | Category | Fix |","|---|---|---|"] + [f"| {a} | {b} | {d} |" for a,b,d in changelog]
    else:
        L += ["No auto-fixes needed."]
    L += ["", "## Flagged for judgment (classify before swap / human review)"]
    if flags:
        L += ["| File | Category | Evidence |","|---|---|---|"] + [f"| {a} | {b} | {d} |" for a,b,d in flags[:200]]
    else:
        L += ["No findings."]
    L += ["", "## Preserved-discrepancy confirmation",
          "| Preserve item | Present |","|---|---|"] + [f"| {i} | {'yes' if p else 'MISSING'} |" for i,p in plist]
    L += ["", f"**Preserve list intact:** {ok}", "",
          "**Next:** run Step 2 (World QA Audit) once flags are resolved."]
    open(os.path.join(pkg, "QC_Step1of3_Universal_QC_Report.md"), "w", encoding="utf-8").write("\n".join(L))

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1], "--apply" in sys.argv)
