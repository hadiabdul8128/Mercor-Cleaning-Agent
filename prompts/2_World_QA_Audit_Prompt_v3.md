# World Files QA Audit Prompt (v3)

*v3 strengthens category 3 to enumerate all identifier types and list values per entity, and category 4 to run a cross-file variance check on recurring dates. Range checks alone are necessary but not sufficient.*

You are auditing the chart files of a synthetic patient world. The files have already been cleaned via the SOT-based QC pass. Your job is to catch anything the SOT or QC missed. Patient name is `[PATIENT NAME]`. Canonical MRN is `[MRN]`. Canonical DOB is `[DOB]`. Index anchor date is `[DATE]`. Work through the categories in order, be exhaustive, do not summarize. If a check finds nothing, say **no findings**. Otherwise list each instance with file, location, expected value, actual value.

## Method note
Do not trust the SOT alias list as complete. Run **list-independent** scans (every name in every contact slot, then classify) rather than searching for known aliases. Classify before fixing: leaked patient name (swap), provider/staff (keep), facility/pharmacy (keep), cannot classify (flag). Never auto-fix a value that cannot be derived from the document itself.

**v3:** Do not trust that an impossible-value scan is complete either. Pair every range/format check with a cross-occurrence consistency check, because a randomized value often lands on a valid-looking value that no range check flags. For any field that should be stable, collect every value across all files and flag the field if it holds more than one.

## 1. Patient identity and demographics
List-independent contact-slot sweep across every note; classify each name; counts per file. For each patient-slot leak list every file/instance with context. Provider/staff/facility/pharmacy names -> list them (kept), do not swap. Cannot-classify -> human review. Scan every body (not just headers) for any patient name != canonical. Check MRN and DOB consistency (list distinct values + files). Check age math vs DOB and encounter date, watching for fused tails. Check marital status, spouse, caregiver, lives-alone, social history for contradictions. Scan for alias variants of the canonical name.

## 2. Providers and facilities
List every distinct provider name. Flag typos, garble residue, stray prefix/suffix letters (PShela where canonical is Shela), credential-format inconsistencies. Check the same name across files. Check one hospital per admission. Check clinic/system label consistency. Flag nonsensical one-file names to fold into the role holder.

## 3. Identifiers
For each lab vendor list every distinct CLIA (flag >1, check digit transposition). For each provider list distinct NPI (flag duplicates). List every accession/document ID appearing under more than one role (collision vs role distinction). **v3:** Enumerate every identifier type present (not only CLIA/NPI/accession) - include prior-auth and order numbers and device serials. For each identifier list every distinct value and the entity it binds to. More than one value for a single entity is a flag and almost always randomization residue.

## 4. Clinical content consistency
List every distinct primary-diagnosis label + ICD code; flag conflicts with the spec. List comorbidities charted consistently but not in spec. Check event-year consistency. Compare each active-med snapshot to actual regimen; flag stale entries as intentional trap or cleanup. Check each imaging value cited in HPI against the objective report; flag copy-forward as trap or error. Check labs/vitals at the same encounter for contradictions. Scan for impossible values (clock times outside 0000-2359, vitals outside physiologic range, future/impossibly-old dates, doses outside reasonable range) - derivable: recalc and fix; not derivable: flag only. **v3:** Run a cross-file variance check on every recurring event date (each chemo cycle, surgery, biopsy, diagnosis, prior admission). Collect every value of the same logical date across files and flag any that holds more than one value, including valid-looking ones.

## 5. Chart hygiene and authoring residue
Flag imaging/labs not clearly dated and labeled to their stay. Scan for meta sentences describing the document. Flag placeholder / very short bodies. Flag formatting that reads as authored not authentic. Scan every file for PROJECT SANCTUM / FOR AI EVALUATION banners. Check lab footers for consistency. Flag garbled multi-problem notes for human review.

## 6. Trap and design integrity
List every deliberate trap / EHR-lag pattern per the spec and confirm each is documented internally so a later pass does not fix it. Confirm every designed discrepancy is still present. Cross-check the SOT preserve list against the chart to confirm no preserved value was changed during QC.

## Output format
For each category: number + name, then findings with file, location, expected vs actual, and a tag (**Fix / Decide / Note / Pushback**). If none, "no findings". After all six, a top-line summary listing only Fix items (must do before GR/GG) and Decide items (team discretion). Do not summarize within a category. Treat it as a checklist. More than a few Fix items means the SOT or QC had gaps - flag that back so the prompts improve.
