"""Makes the download from this repository: python3 -B tools/build.py -> dist/ARCHIE-Setup.zip"""

from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "core"))
import archie_version  # noqa: E402

(ROOT / "dist").mkdir(exist_ok=True)
with zipfile.ZipFile(ROOT / "core" / archie_version.file_name(), "w", zipfile.ZIP_DEFLATED) as mod:
    for file in sorted((ROOT / "mod").rglob("*")):
        if file.is_file():
            mod.write(file, file.relative_to(ROOT / "mod").as_posix())
subprocess.run([sys.executable, "-B", str(ROOT / "tools/build_package.py"), str(ROOT / "core"),
                str(ROOT / "dist/ARCHIE-Setup.zip")], check=True)
