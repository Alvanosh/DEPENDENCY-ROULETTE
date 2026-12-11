#!/usr/bin/env python3
"""Internal scheduler worker. Deliberately excluded from the player handout."""
import json, os, re, shutil, subprocess, sys, tempfile, time, zipfile
from pathlib import Path

ROOT=Path(os.environ.get("ROULETTE_ROOT", "/tmp/roulette"))
STAGING=Path(os.environ.get("REGISTRY_DIR", str(ROOT/"registry")))
INTERNAL=Path(os.environ.get("INTERNAL_FEED", "/opt/internal-feed"))
FLAG=Path(os.environ.get("FLAG_PATH", str(ROOT/"flag.txt")))
STATE=ROOT/"rebuild-state.json"
MANIFEST=Path(os.environ.get("MANIFEST_PATH", "/srv/nightfall/requirements.txt"))
NAME="acme-internal-utils"
MIN_VERSION=(1,4,2)

def read_dependency():
    global NAME, MIN_VERSION
    if not MANIFEST.is_file():
        raise RuntimeError("dependency manifest is missing")
    for line in MANIFEST.read_text().splitlines():
        line=line.split("#",1)[0].strip()
        m=re.match(r"^([A-Za-z0-9_.-]+)\s*>=\s*([0-9.]+)$",line)
        if m and m.group(1)==NAME:
            MIN_VERSION=version_tuple(m.group(2))
            return
    raise RuntimeError(f"required dependency {NAME} is not declared in manifest")

def version_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:4])

def safe_extract(zf, dest):
    for info in zf.infolist():
        target=(dest/info.filename).resolve()
        if dest.resolve() not in target.parents and target != dest.resolve():
            raise ValueError("archive path traversal")
    zf.extractall(dest)

def candidates():
    found=[]
    for folder, source in ((INTERNAL,"internal"),(STAGING,"staged-feed")):
        if not folder.exists(): continue
        for archive in folder.glob(f"{NAME}-*.zip"):
            try:
                with zipfile.ZipFile(archive) as z:
                    meta=json.loads(z.read("package.json"))
                if meta.get("name")==NAME and version_tuple(meta.get("version","0")) >= MIN_VERSION:
                    found.append((version_tuple(meta["version"]),source,archive,meta["version"]))
            except Exception:
                continue
    return sorted(found,key=lambda x:x[0])

def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    read_dependency()
    if not FLAG.is_file():
        raise RuntimeError("challenge secret file is missing")
    STAGING.mkdir(parents=True, exist_ok=True)
    options=candidates()
    if not options: raise RuntimeError("no package candidate")
    _,source,archive,version=options[-1]
    with tempfile.TemporaryDirectory(prefix="roulette-rebuild-") as td:
        work=Path(td)
        with zipfile.ZipFile(archive) as z: safe_extract(z,work)
        setup=work/"setup.py"
        if not setup.is_file(): raise RuntimeError("package setup.py missing")
        env=os.environ.copy()
        env.update({"FLAG_PATH":str(FLAG),"LOOT_PATH":os.environ.get("LOOT_PATH", str(ROOT/"loot.json"))})
        # Install hook is the package's code-execution primitive.
        result=subprocess.run([sys.executable,str(setup),"install","--prefix",str(work/"installed")],
                              cwd=work,env=env,capture_output=True,text=True,timeout=25)
        state={"time":int(time.time()),"source":source,"version":version,
               "returncode":result.returncode,"stdout":result.stdout[-1200:],"stderr":result.stderr[-1200:]}
        STATE.write_text(json.dumps(state,indent=2))
        if result.returncode: raise RuntimeError("package installation failed")
    print(f"rebuild complete: {source} {version}")

if __name__=="__main__": main()
