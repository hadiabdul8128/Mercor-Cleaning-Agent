# Mercor Cleaning Agent

A drop-in **subagent system** that runs the Project Sanctum / Hypoglossus 3-step
world-package cleaning process — Universal QC (v3) → World QA Audit (v3) →
v5 Categories grade — one step at a time, against any world package.

Any EPM or Writer can clone this repo, point it at a package folder, and get the
chart cleaned and QC-reported before the Writer QC Kit gate.

```
https://github.com/hadiabdul8128/Mercor-Cleaning-Agent.git
```

---

## What it does

The synthetic-generation pipeline produces world files with a corrupted *entity
layer* (scrambled names, glued words, de-id tokens, randomized identifiers/dates,
pipeline metadata) while the *clinical content* is intact. This toolkit cleans the
entity layer **without ever touching preserved clinical content or designed traps**,
then grades the result.

It has two halves that work together, exactly the way an experienced cleaner works:

- **Deterministic scripts** (`scripts/`) do the exhaustive scanning and the *safe*
  auto-fixes (entity glue, de-id tokens, banners, placeholders, metadata).
- **Subagents** (`.claude/agents/`) apply the *judgment* the prompts require —
  classify-before-swap, flag vs fix, preserve-trap protection, "never invent a
  non-derivable value."

Each step writes a report into the package: `QC_Step1of3…`, `QA_Step2of3…`,
`QA_Step3of3…`.

---

## Two ways to run it

### A) As a subagent system (Cowork / Claude Code) — recommended
Clone the repo, open it, and tell the agent:

> "Clean this world package: `/path/to/My_World_Package`"

The `cleaning-orchestrator` subagent runs Step 1 → 2 → 3, pausing between steps so
you can read each report, and calls the three step subagents. It resolves the
judgment calls and finishes by telling you the package is ready for the Writer QC Kit.

*(Subagents live in `.claude/agents/`. In Claude Code they're picked up automatically
when the repo is your working directory.)*

### B) As plain Python (any terminal)
```bash
pip install -r requirements.txt

# gated: runs a step, prints the report path, waits for you to continue
python3 run_cleaning.py /path/to/My_World_Package

# or run everything at once
python3 run_cleaning.py /path/to/My_World_Package --all

# or a single step
python3 run_cleaning.py /path/to/My_World_Package --step 1
```

Individual tools:
```bash
python3 scripts/step1_universal_qc.py   <PKG> --apply   # scan + safe auto-fixes
python3 scripts/step2_world_qa_audit.py <PKG>           # independent audit (read-only)
python3 scripts/step3_v5_grade.py       <PKG>           # v5 grade (read-only)
python3 scripts/remediate_names.py      <PKG>           # identity-drift stripper
python3 scripts/scrub_metadata.py       <PKG>           # blank docx pipeline metadata (5.20)
```

---

## What a package must contain
```
My_World_Package/
├── sot.json                 # REQUIRED - canonical identity + preserve list
├── World_Level_Files/       # REQUIRED - the world files (W###_YYYY-MM-DD_Type.docx)
├── World_Specification.docx  (optional)
├── Patient_Profile.docx      (optional)
└── Tasks/…                   (optional)
```

`sot.json` is the source of truth for the canonical patient — the whole toolkit
reads identity, MRN, DOB, and the preserve list from it, so it is generic across
worlds. Minimal example in `examples/sot.example.json`:

```json
{
  "canonical_identity": { "name": "Jane Doe", "mrn": "V123456", "dob": "01/01/1940", "sex": "Female" },
  "preserve_list": [
    "GENDER/NAME trap: canonical name kept on a mismatched-sex patient - designed.",
    "Cancer primary-site conflict - designed CDI/coding trap - kept."
  ]
}
```

---

## Guardrails (baked into every script and subagent)
- Never alter preserved clinical content or designed discrepancies (SOT `preserve_list`).
- Never invent a value that is not derivable from the chart or SOT — flag instead (pitfall M7).
- Classify every non-canonical name before swapping (patient-leak = swap; provider/facility/pharmacy = keep).
- Two passes: malformed-value **and** cross-occurrence consistency (valid-looking randomization).
- Re-blank docx metadata after any edit pass.

## After cleaning
Run your **Writer QC Kit** (PreScan + `qc_signoff`) to gate the package for delivery.
This toolkit gets the world clean so that gate — and the downstream TaigaQA
EnvLinter / Data-Quality reports — pass cheaply.

---

## Repo layout
```
run_cleaning.py            orchestrator (gated 3-step runner)
scripts/                   deterministic scanners + remediators + shared lib
prompts/                   the 3 canonical QC prompts (v3, v3, v5) as markdown
.claude/agents/            orchestrator + 3 step subagents
examples/                  sample sot.json
requirements.txt
```
