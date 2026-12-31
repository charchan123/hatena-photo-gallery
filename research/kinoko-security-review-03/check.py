"""Verify the fixed public release locally. No extraction, network or user data."""
from hashlib import sha256
from pathlib import Path
from sys import argv
from zipfile import ZipFile

zip_path = Path(argv[1])
expected = "e7fa0d3beabdbac4206ff38455e6c544ae682f652545c9d63d4bf30f0446769b"
if sha256(zip_path.read_bytes()).hexdigest() != expected:
    raise SystemExit("Different package")
with ZipFile(zip_path) as z:
    names = z.namelist()
    if z.testzip() or len(set(names)) != 1004 or len(names) != 1004:
        raise SystemExit("ZIP mismatch")
    todo = set(names) - {"PACKAGE-SHA256.txt"}
    for row in z.read("PACKAGE-SHA256.txt").decode().splitlines():
        digest, name = row.split(maxsplit=1)
        if name not in todo or digest != sha256(z.read(name)).hexdigest():
            raise SystemExit("Content mismatch")
        todo.remove(name)
    if todo:
        raise SystemExit("Missing hashes")
print("1003 payloads and manifest OK")
