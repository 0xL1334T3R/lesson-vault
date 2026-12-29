"""Build dist/lesson-vault-<version>.zip, the file to attach to a GitHub release, and print its SHA-256."""

import hashlib
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = re.search(r'^VERSION = "(.+)"', (ROOT / "setup.py").read_text(encoding="utf-8"), re.M).group(1)
PARTS = ["README.md", "SETUP_FOR_AI.md", "setup.py", "LICENSE", "vault", "examples"]

target = ROOT / "dist" / f"lesson-vault-{VERSION}.zip"
target.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
    for part in PARTS:
        base = ROOT / part
        for path in [base] if base.is_file() else sorted(base.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                # A fixed date, so the same files always give the same SHA-256.
                entry = zipfile.ZipInfo(f"lesson-vault-{VERSION}/{path.relative_to(ROOT).as_posix()}", (2026, 1, 1, 0, 0, 0))
                entry.compress_type = zipfile.ZIP_DEFLATED
                entry.external_attr = 0o644 << 16
                archive.writestr(entry, path.read_bytes())
print(target)
print("SHA-256", hashlib.sha256(target.read_bytes()).hexdigest())
