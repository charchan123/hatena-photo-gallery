"""Generate sample.js next to the public base. Copy into the app before distribution."""
from pathlib import Path
from base64 import b64encode
Path('sample.js').write_bytes(b'const SAMPLE="'+b64encode(Path('fuji.kbase').read_bytes())+b'";\n')
