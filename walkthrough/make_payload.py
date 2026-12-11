#!/usr/bin/env python3
"""Build the mock-registry package artifact for the organizer's regression test."""
from pathlib import Path
import json, zipfile
HERE=Path(__file__).resolve().parent/"attacker_package"
OUT=Path(__file__).resolve().parent/"dependency-confusion-payload.zip"
with zipfile.ZipFile(OUT,"w",zipfile.ZIP_DEFLATED) as z:
    for f in HERE.iterdir():
        if f.is_file(): z.write(f,f.name)
print(OUT)
