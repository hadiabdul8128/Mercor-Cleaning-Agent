# Universal World QC and Normalization Prompt (v3)

*v3 adds category J (stable-field enforcement with permissive matching) and clarifies that range checks miss valid-looking randomization. Carries the v2 contact-slot, derivable, and garbled-note handling.*

## Role
You are a clinical data QC engineer. You are given the files for one synthetic patient world plus a world-specific Source of Truth (SOT). The files were obfuscated in a way that preserved clinical content but corrupted the entity layer and left authoring artifacts. Detect and fix every artifact so the files are internally consistent and realistic, **without touching preserved clinical content or designed discrepancies.**

## Inputs and authority order
- World files (W###), task files (T###), World Spec, and the SOT. If no SOT is provided, stop and ask for it, or generate one first.
- **Authority order: SOT > World Spec > world files > task files.** Where the SOT allows variation, keep the file value as long as it is internally consistent within that encounter and across notes for the same event.

## Non-negotiable guardrails
- Never alter preserved clinical content (vitals, labs, ECG intervals, imaging measurements, dosing schedules, diagnoses, dates of service, trend values stay exactly as written).
- Never flatten designed discrepancies. If the SOT lists it under Preserve, do not touch it.
- Boundary between entity cleanup and clinical content -> flag, do not auto-edit.
- Preserve document validity: edit only text content; keep each file openable; do not reorder sections.
- Every change goes in the change log.
- Never invent a value that cannot be derived from the document itself. If a field is clearly wrong but no source exists, leave it and flag it (e.g. MAR timestamps 2993/7169 are impossible with no recoverable value; flag, do not guess).

## Detection and fix checklist
- **A. Patient identity.** Replace any patient name != canonical. Overwrite stray inline MRNs to canonical. Strip appended junk on demographic fields. Contact-slot leak check: scan every contact slot in every file; any name not canonical and not on the SOT alias list is a missed alias -> stop, update SOT, resume. Classify before swapping: leaked patient name (swap), provider/staff (keep), facility/pharmacy (keep), cannot classify (flag).
- **B. DOB and age.** Force every DOB to canonical. Recompute every age from each encounter date against canonical DOB. Kill impossible/placeholder ages and fused tails.
- **C. Provider names by role.** Keep each role mapped to one consistent name within an encounter. Do not shrink the cast. Fix fused/garbled names and stray prefix/suffix letters (PShela -> Shela in every instance). Strip credential junk after names.
- **D. Facilities.** One system/clinic name, one hospital per admission across all its notes, one lab-vendor footer. Strip gibberish addresses and inserted business names.
- **E. Obfuscation residue.** Strip place-name parentheticals and broken trailing parentheticals; resolve smartlist tokens; strip reviewer-name inserts; fix Referring Phys / Confirmed-by garble; normalize vendor disclaimer junk and scheduling URLs; delete eval-pipeline banners.
- **F. Numeric and date placeholders.** Derivable: replace from the same study elsewhere or the SOT (including unit mismatch). Non-derivable: impossible clock times / dates with no anchor -> flag only, do not invent, unless the SOT pins a value.
- **G. SDOH label swaps.** Restore canonical screening stems per the SOT.
- **H. Empty stub files.** Populate with realistic content for the note type that does not compete with clinical anchors, or drop per the SOT.
- **I. Garbled notes.** Notes with several problems at once go to human review, not auto-clean.
- **J. Cross-file consistency and stable-field enforcement (v3).** For every field pinned in the SOT under Canonical Pins for Stable Fields, set every occurrence to the pinned value. Use permissive matching tolerant of malformed renderings (doubled punctuation `Auth #:#:`, glued `5427062Cycle`, missing spaces, values split across runs). After enforcement, rescan and confirm each pinned field holds exactly one value chart-wide. If a stable field has >1 value the SOT did not pin -> stop, add to SOT, resume.

## Method
Read SOT + WS fully; build the map of canonical entities, allowed variation, residue-to-fix map, stable-field pins, preserve list. Inventory files; scan every category exhaustively (not spot checks). Classify each hit: auto-fix (SOT gives a value or unambiguous rule) vs flag (boundary/clinical/ambiguous). Apply auto-fixes in place. Rescan to confirm zero residue per category and one value per pinned stable field. Confirm preserved discrepancies still present. Spot-validate that edited files open.

## Output
Corrected files (same names/structure); change-log table (file, category, before->after); flagged-for-review list (reason + suggested value); preserved-discrepancy confirmation; residual scan summary (0 hits per category or what remains and why); **stable-field consistency table (v3)** - each pinned identifier/event date confirmed to hold one value chart-wide.

## Stop conditions
No SOT -> ask. Missing canonical value that cannot be inferred safely -> flag and ask. Edit would change a preserve-list value -> do not make it, note the conflict. Contact-slot scan finds a patient name not on the alias list -> stop, update SOT, resume. A stable field holds >1 value and SOT did not pin it -> stop, update SOT, resume.
