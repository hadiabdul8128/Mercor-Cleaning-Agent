#!/usr/bin/env python3
"""Metadata scrub (v5 5.20) - blank docx pipeline signatures across the package.

Blanks dc:creator, cp:lastModifiedBy, dc:description, Application, Company, Manager
in every .docx (world files + task files + authored docs). Run after ANY edit pass,
because saving a docx can re-stamp a generator signature.

Usage:  python3 scripts/scrub_metadata.py <PACKAGE_DIR>
"""
import sys, os, glob
from lib import scrub_metadata_file

def main(pkg):
    n = 0
    for f in glob.glob(os.path.join(pkg, "**", "*.docx"), recursive=True):
        if scrub_metadata_file(f): n += 1
    print(f"scrub_metadata: blanked pipeline signatures in {n} docx")
    return 0

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1])
