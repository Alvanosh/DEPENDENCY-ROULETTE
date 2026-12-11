#!/usr/bin/env python3
"""Private NIGHTFALL resolver. Never include this file in the player handout."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(os.environ.get("ROULETTE_ROOT", "/tmp/roulette"))
STAGING = Path(os.environ.get("REGISTRY_DIR", str(ROOT / "registry")))
INTERNAL = Path(os.environ.get("INTERNAL_FEED", "/opt/internal-feed"))
FLAG = Path(os.environ.get("FLAG_PATH", str(ROOT / "flag.txt")))
LOOT = Path(os.environ.get("LOOT_PATH", str(ROOT / "loot.json")))
STATE = ROOT / "rebuild-state.json"
MANIFEST = Path(os.environ.get("MANIFEST_PATH", "/srv/nightfall/requirements.txt"))
PACKAGE_NAME = "acme-internal-utils"
DEFAULT_MIN_VERSION = (1, 4, 2)
MAX_ARCHIVE_FILES = 50
MAX_UNPACKED_BYTES = 5 * 1024 * 1024


def write_state(**fields):
    ROOT.mkdir(parents=True, exist_ok=True)
    state = {
        "time": int(time.time()),
        "source": None,
        "version": None,
        "returncode": None,
        "result": "failed",
        "error_type": None,
        "artifact_created": LOOT.is_file(),
    }
    state.update(fields)
    temp = STATE.with_suffix(".tmp")
    temp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    temp.replace(STATE)


def version_tuple(value):
    text = str(value)
    if not re.fullmatch(r"\d+(?:\.\d+){1,3}", text):
        raise ValueError("invalid version")
    parts = tuple(int(part) for part in text.split("."))
    return parts + (0,) * (4 - len(parts))


def read_dependency():
    if not MANIFEST.is_file():
        raise RuntimeError("manifest_missing")
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        match = re.match(r"^([A-Za-z0-9_.-]+)\s*>=\s*([0-9]+(?:\.[0-9]+){1,3})$", line)
        if match and match.group(1) == PACKAGE_NAME:
            return version_tuple(match.group(2))
    raise RuntimeError("dependency_not_declared")


def safe_extract(archive, destination):
    infos = archive.infolist()
    if len(infos) > MAX_ARCHIVE_FILES:
        raise ValueError("archive_too_many_files")
    if sum(info.file_size for info in infos) > MAX_UNPACKED_BYTES:
        raise ValueError("archive_too_large")
    base = destination.resolve()
    for info in infos:
        target = (destination / info.filename).resolve()
        if target != base and base not in target.parents:
            raise ValueError("archive_path_traversal")
    archive.extractall(destination)


def candidates(minimum):
    found = []
    for folder, source in ((INTERNAL, "internal"), (STAGING, "staged-feed")):
        if not folder.is_dir():
            continue
        for archive_path in folder.glob(f"{PACKAGE_NAME}-*.zip"):
            try:
                with zipfile.ZipFile(archive_path) as archive:
                    metadata = json.loads(archive.read("package.json"))
                if metadata.get("name") != PACKAGE_NAME:
                    continue
                version_text = str(metadata.get("version", ""))
                parsed = version_tuple(version_text)
                if parsed >= minimum:
                    found.append((parsed, source, archive_path, version_text))
            except Exception:
                # Invalid candidates are ignored, not allowed to break the build.
                continue
    return sorted(found, key=lambda item: item[0])


def main():
    selected_source = None
    selected_version = None
    try:
        ROOT.mkdir(parents=True, exist_ok=True)
        minimum = read_dependency()
        if not FLAG.is_file():
            raise RuntimeError("challenge_secret_missing")
        STAGING.mkdir(parents=True, exist_ok=True)

        options = candidates(minimum)
        if not options:
            raise RuntimeError("no_compatible_package")
        _, selected_source, package_archive, selected_version = options[-1]

        with tempfile.TemporaryDirectory(prefix="roulette-rebuild-") as temp_dir:
            work = Path(temp_dir)
            with zipfile.ZipFile(package_archive) as archive:
                safe_extract(archive, work)

            setup_script = work / "setup.py"
            if not setup_script.is_file():
                raise RuntimeError("package_setup_missing")

            env = os.environ.copy()
            env["FLAG_PATH"] = str(FLAG)
            env["LOOT_PATH"] = str(LOOT)

            result = subprocess.run(
                [
                    sys.executable,
                    str(setup_script),
                    "install",
                    "--prefix",
                    str(work / "installed"),
                ],
                cwd=work,
                env=env,
                capture_output=True,
                text=True,
                timeout=25,
            )

            if result.returncode != 0:
                write_state(
                    source=selected_source,
                    version=selected_version,
                    returncode=result.returncode,
                    result="installation_failed",
                    error_type="package_install_failed",
                    artifact_created=LOOT.is_file(),
                )
                raise RuntimeError("package_install_failed")

        artifact_created = LOOT.is_file()
        write_state(
            source=selected_source,
            version=selected_version,
            returncode=0,
            result="artifact_created" if artifact_created else "installed_no_artifact",
            error_type=None,
            artifact_created=artifact_created,
        )
        print(
            f"rebuild complete source={selected_source} version={selected_version} "
            f"artifact_created={artifact_created}"
        )
        return 0

    except Exception as exc:
        existing = {}
        try:
            existing = json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
        write_state(
            source=selected_source or existing.get("source"),
            version=selected_version or existing.get("version"),
            returncode=1,
            result="failed",
            # Store only the exception class, never arbitrary package output.
            error_type=type(exc).__name__,
            artifact_created=LOOT.is_file(),
        )
        print(f"rebuild failed error_type={type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
