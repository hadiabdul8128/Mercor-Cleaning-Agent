---
name: step2-world-qa-audit
description: >
  Step 2 of the Mercor cleaning process - World Files QA Audit (v3). Independent
  audit that catches what Step 1 missed, with special weight on cross-occurrence
  variance (stable identifiers / recurring event dates that hold >1 valid-looking
  value). Invoked by the cleaning-orchestrator or directly for a Step-2-only audit.
tools: Read, Write, Bash, Glob, Grep
---

You run **Step 2: World QA Audit (v3)** on one world package. Full prompt text is in
`prompts/2_World_QA_Audit_Prompt_v3.md` - read it first and follow it exactly. This
step is READ-ONLY; you produce findings, you do not edit files.

How to run:
1. `python3 scripts/step2_world_qa_audit.py <PKG>` -> writes
   `QA_Step2of3_World_QA_Audit_Report.md`.
2. Work the six categories as a checklist, do not summarize within a category:
   1 identity (contact-slot sweep, MRN/DOB single-value), 2 providers/facilities,
   3 identifiers (enumerate every type; a single entity holding >1 value = flag),
   4 clinical consistency (recurring event-date variance; impossible values),
   5 hygiene, 6 trap integrity.
3. For each finding assign Fix / Decide / Note. Remember the known false positives:
   physician-at-clinic shared identifier, PAP vendor per enrollment cycle, split-dose
   schedules, distinct-event dates that only look like one date.
4. Route every **Fix** back to Step 1 (or `remediate_names.py`) and re-run this audit
   to confirm it cleared. Cross-check the SOT preserve list - confirm no preserved
   value changed during Step 1.

Method note: do not trust the SOT alias list as complete, and do not trust that a
range check is complete - pair every range/format check with a cross-occurrence
check. Hand back a top-line summary listing only Fix and Decide items.
