#!/usr/bin/env python3
"""Shared helpers for the Mercor world-package cleaning toolkit.

All step scripts import from here. Everything reads the package's own sot.json
so the toolkit is generic across worlds (never hard-coded to one patient).
"""
import os, re, glob, json, sys, zipfile, shutil, tempfile
try:
    from docx import Document
except ImportError:
    sys.stderr.write("Missing dependency: run  pip install -r requirements.txt\n")
    raise

# ---------------------------------------------------------------- SOT / canonical
def load_sot(pkg):
    """Return the parsed sot.json for a package dir, or {} if absent."""
    p = os.path.join(pkg, "sot.json")
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    # fallback: any *sot*.json
    for c in glob.glob(os.path.join(pkg, "**", "*sot*.json"), recursive=True):
        with open(c, encoding="utf-8") as fh:
            return json.load(fh)
    return {}

def canonical(pkg):
    """Return dict: name, first, last, mrn, dob, sex, preserve[] from the SOT.
    Raises SystemExit with a clear message if identity cannot be resolved."""
    sot = load_sot(pkg)
    ci = sot.get("canonical_identity") or {}
    name = ci.get("name") or sot.get("patient_name") or sot.get("name")
    if not name:
        sys.exit("ERROR: no canonical patient name in sot.json. "
                 "Add sot.json with canonical_identity.name/mrn/dob before cleaning.")
    parts = name.split()
    return {
        "name": name,
        "first": parts[0],
        "last": parts[-1],
        "mrn": ci.get("mrn") or sot.get("mrn") or "",
        "dob": ci.get("dob") or sot.get("dob") or "",
        "sex": ci.get("sex") or sot.get("sex") or "",
        "preserve": sot.get("preserve_list") or sot.get("preserve_designed") or [],
        "sot": sot,
    }

# ---------------------------------------------------------------- world files
def world_files(pkg):
    """Sorted list of world-file docx paths."""
    d = os.path.join(pkg, "World_Level_Files")
    if not os.path.isdir(d):
        # some packages keep world files at top level
        return sorted(glob.glob(os.path.join(pkg, "W[0-9]*.docx")))
    return sorted(glob.glob(os.path.join(d, "*.docx")))

def read_text(path):
    return "\n".join(p.text for p in Document(path).paragraphs)

def world_text(pkg):
    """dict basename -> full text, for every world file."""
    return {os.path.basename(f): read_text(f) for f in world_files(pkg)}

def edit_docx(path, fn):
    """Apply fn(str)->str to every paragraph (body + tables). Returns True if changed.
    Uses paragraph-level replace so tokens split across runs are still caught (pitfall M6)."""
    doc = Document(path); changed = False
    def do(par):
        nonlocal changed
        ns = fn(par.text)
        if ns != par.text:
            for r in par.runs: r.text = ""
            if par.runs: par.runs[0].text = ns
            else: par.add_run(ns)
            changed = True
    for p in doc.paragraphs: do(p)
    for tb in doc.tables:
        for row in tb.rows:
            for cell in row.cells:
                for p in cell.paragraphs: do(p)
    if changed: doc.save(path)
    return changed

# ---------------------------------------------------------------- shared vocab
# Medical ALL-CAPS words that must never be treated as a leaked name.
MED_CAPS = set("""PATIENT CHEST PAIN BLOOD HEART RATE PHYSICAL EXAM HISTORY MEDICAL CHIEF
COMPLAINT REVIEW SYSTEMS SOCIAL FAMILY SUBJECTIVE OBJECTIVE ASSESSMENT PLAN VITAL SIGNS
GENERAL DENIES REPORTS STATES NORMAL ALERT PRESSURE PRESENT ILLNESS SURGICAL PAST
PERTINENT RESULTS IMPRESSION FINDINGS ALLERGIES MEDICATIONS NECK LUNGS ABDOMEN
EXTREMITIES NEGATIVE POSITIVE WITHIN LIMITS NO ACUTE CARDIAC RENAL ORDERS""".split())

# Lowercase words that are never a patient name (narrative stop-words / roles).
NARR_STOP = set("""patient pt mother father daughter son husband wife spouse nurse doctor
provider he she they mom dad family caregiver parent child sister brother veteran client
member resident none today this otherwise also currently now then additionally however
initially recently overall per reportedly meanwhile subsequently negative positive denies
reports states admits presents furthermore moreover consequently yesterday previously since
both neither either who which that there here note impression assessment plan subjective
objective review general constitutional other optional unknown male female yes no explicitly
results""".split())

FAC = re.compile(r"(?i)hospital|center|clinic|county|medical|health|memorial|regional|"
                 r"university|institute|hospice|pharmacy|labs?\b|imaging")

# Stray de-id name pool (mirrors Writer QC Kit STRAY_NAMES).
STRAY_NAMES = ["Marland Kitchen","Hermina Barters","Derrill Memo","Kevan Rosebush","Leretha Dykes",
 "Cristopher Peru","Ricke Hey","Jamelle Hari","Adolm Joseph","Jennifer Herter","Wetzel Bjornstad",
 "Jorene Minors","Jacob Moores","Gerrit Friends","Horace Porteous","Carwinate","Quadarius",
 "Trayvion","Nemaha"]

PLACEHOLDER = re.compile(r"\b(?:99999\d*|0001\d+|XX\d{4,}|A999\d+|Q000\d+Q)\b")
BANNERS = re.compile(r"PROJECT SANCTUM|FOR AI EVALUATION|python-docx|de-?identif|obfuscat|"
                     r"\bsynthetic\b|anonymiz|training data|internal use only", re.I)

# ---------------------------------------------------------------- metadata scrub (v5 5.20)
def scrub_metadata_file(path):
    """Blank pipeline signatures in docx core.xml / app.xml."""
    tmp = tempfile.mkdtemp()
    try:
        with zipfile.ZipFile(path) as z: z.extractall(tmp)
        changed = False
        for rel, pats in [
            ("docProps/core.xml", [
                (r"<dc:creator>.*?</dc:creator>", "<dc:creator></dc:creator>"),
                (r"<cp:lastModifiedBy>.*?</cp:lastModifiedBy>", "<cp:lastModifiedBy></cp:lastModifiedBy>"),
                (r"<dc:description>.*?</dc:description>", "<dc:description></dc:description>"),
            ]),
            ("docProps/app.xml", [
                (r"<Application>.*?</Application>", "<Application></Application>"),
                (r"<Company>.*?</Company>", "<Company></Company>"),
                (r"<Manager>.*?</Manager>", "<Manager></Manager>"),
            ]),
        ]:
            fp = os.path.join(tmp, rel)
            if os.path.isfile(fp):
                s = open(fp, encoding="utf-8").read()
                for a, b in pats:
                    s2 = re.sub(a, b, s, flags=re.S)
                    if s2 != s: s, changed = s2, True
                open(fp, "w", encoding="utf-8").write(s)
        if changed:
            newzip = path + ".tmp"
            with zipfile.ZipFile(newzip, "w", zipfile.ZIP_DEFLATED) as z:
                for root, _, files in os.walk(tmp):
                    for f in files:
                        full = os.path.join(root, f)
                        z.write(full, os.path.relpath(full, tmp))
            shutil.move(newzip, path)
        return changed
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

_PRESERVE_STOP = set("""designed trap kept canonical associated inconsistency conflict coding
clinical anchor primary site versus designed-trap patient with from that this over into
about under while when where which whose value values field slot note reads pattern intent
keep kept preserve preserved discrepancy label labels term terms token tokens name names
female-associated male-associated""".split())

def preserve_ok(pkg):
    """Return (ok, report) confirming SOT preserve-list terms still present chart-wide.
    Heuristic spot-check: extract the distinctive clinical words from each preserve item
    and confirm a majority still appear in the corpus. A human should still eyeball it."""
    c = canonical(pkg)
    corpus = "\n".join(world_text(pkg).values()).lower()
    out = []
    for item in c["preserve"]:
        words = [w for w in re.findall(r"[A-Za-z'/]{4,}", item)
                 if w.lower() not in _PRESERVE_STOP]
        distinctive = [w for w in words if not w.isupper() or len(w) > 4]
        if not distinctive:
            out.append((item[:70], True)); continue
        hits = [w for w in distinctive if w.lower().strip("/'") in corpus]
        # present if at least half the distinctive terms (min 1) still appear
        present = len(hits) >= max(1, (len(distinctive) + 1) // 2)
        out.append((item[:70], present))
    return all(p for _, p in out), out
