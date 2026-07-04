# World Files QA Categories Reference (v5)

Each category: structural pattern + detection + fix. Patterns generalize across worlds; names are illustrative. **Decision keys:** Fix = cleanup expected before submission; Decide = team discretion; Note = informational / known false positive; Pushback = defensible with rationale.

**Detection method (read first).** Run two passes on every world. **Pass 1 (malformed values):** range/format checks for impossible dates, out-of-range vitals, garbled names, placeholder strings, banners. **Pass 2 (cross-occurrence consistency):** for every field that should be stable, collect each distinct value across the chart and flag if it holds more than one. Pass 2 catches randomization that lands in a plausible range, which Pass 1 cannot see.

## 1. Patient identity and demographics
- **1.1** Wrong patient name in body text *(Fix)* — replace with canonical.
- **1.2** MRN/DOB conflict chart vs spec *(Decide)* — dominant chart rule: align goldens to chart, don't rewrite files.
- **1.3** Alias / obfuscation-residue names *(Fix)* — replace each with canonical.
- **1.4** Patient-name leak in a contact slot, not on alias list *(Fix)* — classify per 1.5 then swap if patient-leak.
- **1.5** Classify before swapping *(Note)* — patient-leak/provider/pharmacy/structural/place/cannot-classify. Swap only patient-leak.
- **1.6** Age math vs DOB + encounter date *(Fix)* — recompute, replace.
- **1.7** Social-history inconsistencies across documents *(Decide)* — reconcile to dominant or flag if designed.
- **1.8** Age fused to adjacent text *(Fix)* — respace.
- **1.9** Leaked name fused onto canonical name *(Fix)* — strip appended token.
- **1.10** Patient name inverted into a related-person slot *(Fix)* — replace with the consistent related-person name.
- **1.11** Multi-patient identity blocks in a form template *(Fix)* — scrub foreign blocks; also check comma-delimited `Patient: name, DOB, age, sex` sub-blocks.
- **1.12** Embedded-report age bound to embedded exam date, not note date *(Fix)* — pin each age to its own date anchor.
- **1.13** Patient first name in a formal-address slot (`Mr. [first name]`) *(Fix)* — replace with surname form.

## 2. Providers and facilities
- **2.1** Provider garbles/typos/format inconsistencies *(Fix)*; **2.2** facility consistency per admission *(Fix)*; **2.3** clinic/system label normalization *(Fix)*; **2.4** provider field artifacts that must be kept (MAR Route, standalone User tokens) *(Note)*; **2.5** place/country word in a provider slot *(Fix)*; **2.6** letterhead facility randomized within one admission *(Fix)*; **2.7** both provider tokens are common English words *(Fix)*; **2.8** structural prefix token masks a real name *(Fix)*; **2.9** business/practice name in a credentialed slot *(Fix)*.
- **2.10** Historical-event facility randomized across notes *(Fix)* — pin the event to one facility everywhere.
- **2.11** Same role, different names across role slots within one note *(Fix)* — pin to canonical role holder.
- **2.12** Single-letter glue prefix on entities in narrative (K/U/H/W/Z/S/P fused to next Capitalized word) *(Fix)* — strip leading letter; verify adjacent missing space (2.13).
- **2.13** Conjunction/short function-word fused to preceding entity (`Centerand`, `Hospitaland`, `LLCfor`) *(Fix)* — insert missing space; fix together with 2.12.
- **2.14** Physician-at-clinic shared identifier *(Note, known false positive)*.
- **2.15** PAP/PA vendor varies per file across enrollment cycles *(Note)*.
- **2.16** Brand-name misspelling for known products *(Fix)* — restore canonical brand spelling.
- **2.17** Credential punctuation inconsistency within one document *(Fix)* — normalize to one form per note.

## 3. Identifiers
- **3.1** CLIA/NPI/MRN digit transpositions *(Fix)* — pin to dominant. **3.2** identifier collision across roles *(Decide)*. **3.3** prior-auth/order identifier randomized across notes *(Fix)* — pin to one value. **3.4** per-procedure order/request ID variation *(Note)* — pin per procedure. **3.5** identifier field carries a generic English word *(Fix)* — restore a realistic identifier or strip.

## 4. Clinical content consistency
- **4.1** primary-dx label confusion *(Decide)*; **4.2** comorbidities consistent but not in spec *(Decide)*; **4.3** event-year discrepancies *(Decide)*; **4.4** med dose mismatch golden vs source *(Fix, update golden)*; **4.5** stale active med list *(Decide)*; **4.6** brand/formulation switch not propagated *(Fix)*; **4.7** imaging value copy-forward *(Decide)*; **4.8** internal lab/vital contradiction at one encounter *(Fix)*; **4.9** impossible values derivable vs not *(Fix/Decide)*; **4.10** narrative date randomized across copies, valid-looking *(Fix, pin canonical)*; **4.11** same diagnosis, different ICD codes across notes *(Fix, pin correct code)*; **4.12** superseded code system in ICD-10 chart *(Decide)*; **4.13** catch-all bucket code flagged as collision *(Note)*; **4.14** garbled clinical numeric fused with text *(Decide)*; **4.15** randomized concentration in a strength field *(Decide)*.
- **4.16** Lethal-dose unit error in a procedural med line *(Fix — patient-safety critical)* — wrong unit by >=1000x (mg where mcg for fentanyl, g where mg for nitro); fix on first detect, verify all copies.
- **4.17** Multi-field template render burst in one block *(Fix)* — rewrite whole block as one story anchored to readable values.
- **4.18** Designed cross-document trap *(Note)* — preserve the inconsistency.
- **4.19** Internal cross-field derivation break *(Fix)* — Hct≈3×Hgb, BUN/Cr 10-20:1, anion gap = Na−(Cl+HCO3), serum osm. Derivable: recompute; else flag to writer.
- **4.20** Insurance plan inconsistent with demographics *(Fix)*.
- **4.21** Medication identity mismatch spec vs chart *(Decide)* — dominant chart rule; align spec/golden/grader, not the chart.
- **4.22** Lab-flag direction inconsistent with value *(Fix)* — `Hct 65.7 (L) 39-51` is High not Low; fix flag or value per context.
- **4.23** Future-dated clinical event referenced as completed *(Fix)* — correct event date to before the note date or strip.
- **4.24** Same-document multi-perspective value split for one metric *(Decide)* — intentional reconciliation trap vs accidental discordance.
- **4.25** Complex split-dose schedule preservation *(Note)* — sum weekly dose; keep.
- **4.26** Designed negative annotation ("NO Watchman", "NOT on DOAC") *(Note)* — keep; it blocks false inference.
- **4.27** Outside-facility procedure intentionally incomplete *(Note)* — keep; do not fabricate dates/facility.

## 5. Chart hygiene and authoring residue
- **5.1** wrong stay/date attribution on imaging/labs *(Fix)*; **5.2** authoring residue / meta sentences *(Fix, delete)*; **5.3** internal staff asides / placeholder *(Decide)*; **5.4** unusual formatting reads as authored *(Decide)*; **5.5** authoring banners / pipeline markers *(Fix, strip)*; **5.6** lab vendor/performer footer consistency *(Fix)*; **5.7** garbled multi-problem notes *(Decide, human review)*; **5.8** imaging/footer disclaimer with rotating facility *(Fix)*; **5.9** author/scribe field carries patient name or fused token *(Decide)*; **5.10** de-identification narrative phrases in body *(Fix, strip)*; **5.11** form-template field LABELS carry place/business names *(Fix)*; **5.12** structured list field has type-mismatched items *(Fix)*.
- **5.13** Orphan provider/signer field after upstream name strip *(Fix)* — pin to canonical role holder; verify all copies. (If no canonical holder exists in SOT: flag, do not invent — see M7.)
- **5.14** Trailing date/token fused to next sentence (`done 9/25/2017Patient continues`) *(Fix)* — insert space or strip duplicate.
- **5.15** Template placeholder values in family-history fields (`MI in his 6s`, `Stroke Father 22`) *(Fix)* — pin canonical set.
- **5.16** Reviewer routing / QA comment left in chart body *(Fix)*; **5.17** address text bleeding into a numeric/ID field *(Fix)*; **5.18** device-specific clinical qualifier lost in normalization (leadless, drug-eluting…) *(Fix, restore)*; **5.19** embedded auxiliary form has its own demographic header *(Fix, normalize to canonical)*; **5.20** document metadata pipeline signatures (author `python-docx`, script names) *(Fix, scrub/blank)*; **5.21** differentiating duplicate files must use realistic chart content *(Fix)*; **5.22** bracketed unresolved template token (`[Click to insert]`, `[Med Name: ...]`) *(Fix, strip token keep real value)*; **5.23** external/fax cover notes with junk content + canonical header *(Decide, lean keep)*; **5.24** caps-name line + room number, cannot classify *(Decide, human review — do not auto-swap)*; **5.25** task-answer language in a world/pre-anchor task file *(Fix, rewrite to remove the answer leak, keep facts)*; **5.26** grader/golden contradicts chart canonical *(Fix downstream — edit GR/GG, not chart)*; **5.27** task prompt missing a scope boundary the grader penalizes *(Decide)*.

## 6. Cleanup mistake types (process pitfalls)
M1 don't treat a regex hit as an error without checking its field · M2 don't fix a garbled numeric that's a preserved dose/trap · M3 sweep every slot incl. embedded rows + authorship metadata · M4 classify before swapping · M5 verify each item against actual files · M6 paragraph-level replace for tokens split across runs · **M7 never invent a value where none is derivable** · M8 confirm before changing a catch-all code or real measurement · M9 fix a corrupted cluster as one story or hold the whole family · M10 run both passes, re-sweep after each batch · M11 strip prefix, keep standalone value · M12 re-verify the kept list against the current package · M13 apply dominant chart rule · M14 no over-broad role unification · M15 sweep every credential variant of a patient-as-X error · M16 two-age-field diligence · M17 PAP/physician-at-clinic are known false positives · M18 fix single-letter prefix + fused conjunction together · M19 stripping a token can fuse adjacent fields — verify they still parse · M20 reconcile parallel-track cleaned versions before final · M21 sweep narrative count-words + inventory rows after task renumbering · M22 check actual file counts vs spec inventory · M23 QC tools miss identity-block formats outside their regex · M24 re-verify stale memory rules against current files · M25 pin one date format per field type · M26 audit the FULL trap list against every file for answer leakage · M27 chart cleanup edits chart files; downstream alignment edits spec/golden/grader — default to downstream when either would work.
