#!/usr/bin/env python3
"""Mercor World-Package Cleaning - orchestrator.

Runs the 3-step cleaning process ONE BY ONE against a world package, stopping
between steps so a writer/EPM (or the cleaning subagents) can review each report
before advancing - exactly the gated flow the process requires.

  Step 1  Universal QC (v3)        -> safe entity auto-fixes + QC_Step1of3 report
  Step 2  World QA Audit (v3)      -> independent audit + QA_Step2of3 report
  Step 3  v5 Categories grade      -> final scorecard + QA_Step3of3 report

Usage:
  python3 run_cleaning.py <PACKAGE_DIR>            # gated: runs a step, then waits
  python3 run_cleaning.py <PACKAGE_DIR> --all      # run all three without pausing
  python3 run_cleaning.py <PACKAGE_DIR> --step N   # run only step N (1|2|3)
  python3 run_cleaning.py <PACKAGE_DIR> --dry-run  # Step 1 scans only, no edits

A package must contain sot.json (canonical identity + preserve list) and a
World_Level_Files/ folder. See README.md.
"""
import sys, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "scripts")

STEPS = [
    ("Step 1 - Universal QC (v3)",      "step1_universal_qc.py"),
    ("Step 2 - World QA Audit (v3)",    "step2_world_qa_audit.py"),
    ("Step 3 - v5 Categories grade",    "step3_v5_grade.py"),
]

def run_step(i, pkg, apply=True):
    title, script = STEPS[i]
    print("\n" + "=" * 68 + f"\n{title}\n" + "=" * 68)
    cmd = [sys.executable, os.path.join(SCRIPTS, script), pkg]
    if i == 0 and apply: cmd.append("--apply")
    return subprocess.call(cmd)

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    pkg = sys.argv[1]
    if not os.path.isdir(pkg): sys.exit(f"Not a directory: {pkg}")
    if not os.path.isfile(os.path.join(pkg, "sot.json")):
        print("WARNING: no sot.json found in package - identity resolution will fail.\n")
    dry = "--dry-run" in sys.argv
    if "--step" in sys.argv:
        n = int(sys.argv[sys.argv.index("--step") + 1]); run_step(n - 1, pkg, apply=not dry); return
    if "--all" in sys.argv:
        for i in range(3):
            if run_step(i, pkg, apply=not dry) != 0: sys.exit(f"Step {i+1} failed.");
        print("\nAll 3 steps complete. Review the QC_Step1 / QA_Step2 / QA_Step3 reports in the package.")
        return
    # gated default: one step at a time
    for i in range(3):
        run_step(i, pkg, apply=not dry)
        rep = ["QC_Step1of3_Universal_QC_Report.md","QA_Step2of3_World_QA_Audit_Report.md","QA_Step3of3_v5_Categories_Scorecard.md"][i]
        print(f"\n--> Review {os.path.join(pkg, rep)}")
        if i < 2:
            ans = input("    Proceed to the next step? [y/N] ").strip().lower()
            if ans != "y":
                print("Paused. Re-run with --step %d to resume." % (i + 2)); return
    print("\nCleaning complete. Next: run the Writer QC Kit (PreScan + qc_signoff) to gate for delivery.")

if __name__ == "__main__":
    main()
