"""Local-only Windows helper. Do not upload its output."""
import os
from pathlib import Path
from secrets import token_hex
import subprocess
import sys


if __name__=="__main__":
    previous=input("Phase 2 private review ZIP (full path): ").strip().strip('"')
    cache=input("Previous review or obs cache folder (full path): ").strip().strip('"')
    if not Path(previous).is_file() or not cache or not Path(cache).is_dir():
        sys.exit("Missing ZIP or folder.")
    output=Path(os.environ["LOCALAPPDATA"])/("KinokoReview54-"+token_hex(6))
    subprocess.run([sys.executable,"-X","utf8",str(Path(__file__).with_name("prepare_local_media.py")),
                    str(output),cache,"--review-only","--phase2-zip",previous],check=True)
    os.startfile(str(output/"index.html"))
