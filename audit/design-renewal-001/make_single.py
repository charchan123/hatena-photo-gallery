"""Build a self-contained review HTML from the verified local preview."""
from pathlib import Path
import base64, hashlib, json, re, sys
src = Path(__file__).resolve().parent / "preview"
out = Path(sys.argv[1])
html = (src / "index.html").read_text()
css = (src / "design.css").read_text()
data = (src / "content.js").read_text()
design = (src / "design.js").read_text()
images = {f.stem: "data:image/webp;base64," + base64.b64encode(f.read_bytes()).decode() for f in sorted((src / "photo").glob("*.webp"))}
design = "const inlineImages = " + json.dumps(images) + ";\n" + design.replace("photo/${key}.webp", "${inlineImages[key]}").replace("photo/${k}.webp", "${inlineImages[k]}")
def hash_src(s):
    return "'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'"
policy = "default-src 'none'; img-src data:; style-src " + hash_src(css) + "; script-src " + hash_src(data) + " " + hash_src(design) + "; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"
html = re.sub(r'(<meta http-equiv="Content-Security-Policy" content=")[^"]+(">)', lambda m:m[1]+policy+m[2], html)
assert "</script" not in data.lower() and "</script" not in design.lower()
html = html.replace('<link rel="stylesheet" href="design.css">', '<style>'+css+'</style>')
html = html.replace('<script src="content.js"></script>', '<script>'+data+'</script>')
html = html.replace('<script src="design.js"></script>', '<script>'+design+'</script>')
assert 'src="design.js"' not in html and 'src="content.js"' not in html
out.write_text(html)
