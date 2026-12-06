"""Serve a read-only, two-origin PC/Android preview on loopback only."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
PARENT_CHECK = b"event.origin !== 'https://exsudoporus-ruber.hatenablog.jp'"


def preview_handlers(site, parent_port, child_port):
    # Only the temporary embedded response uses a loopback allowlist. The
    # direct preview and both on-disk copies still serve the original bytes.
    candidate = (site / "assets/gallery.js").read_bytes()
    if candidate != (ROOT / "assets/gallery.js").read_bytes() or candidate.count(PARENT_CHECK) != 1:
        raise ValueError("Preview gallery.js does not match the checked-out source or expected host check.")
    parent_origin = f"http://127.0.0.1:{parent_port}"
    child_origin = f"http://127.0.0.1:{child_port}"
    loopback_gallery = candidate.replace(PARENT_CHECK, f"event.origin !== '{parent_origin}'".encode())
    footer = (ROOT / "hatena/release-2026-10-24/footer-managed.html").read_text(encoding="utf-8")
    handler = footer[footer.rindex("<script>"):]
    lock = (ROOT / "hatena/patches/lightgallery-overlay-scroll-lock-20261108.html").read_text(encoding="utf-8")
    parent_html = f"""<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>キノコ図鑑 Ver.7 埋め込み再確認</title>
<style>html,body{{margin:0}}html{{overflow-y:scroll}}header{{height:300px}}iframe{{width:100%;border:0}}</style>
<header><h1>キノコ図鑑 Ver.7 埋め込み再確認</h1></header>
<section id="kinoko-home-portal">
<iframe id="photoGallery" title="キノコ図鑑" src="{child_origin}/index.html" scrolling="no"
sandbox="allow-scripts allow-same-origin allow-popups allow-forms allow-top-navigation-by-user-activation"></iframe>
</section>{handler}{lock}</html>""".encode()

    class Preview(SimpleHTTPRequestHandler):
        def reply(self, mime, body):
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

    class Parent(Preview):
        def do_GET(self):
            if urlsplit(self.path).path == "/hatena-embed-test.html":
                self.reply("text/html; charset=utf-8", parent_html)
            else:
                super().do_GET()

    class Child(Preview):
        def do_GET(self):
            if urlsplit(self.path).path == "/assets/gallery.js":
                self.reply("text/javascript; charset=utf-8", loopback_gallery)
            else:
                super().do_GET()

    return partial(Parent, directory=site), partial(Child, directory=site)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path, help="Generated after directory from ai_artwork_fixture.py")
    parser.add_argument("--parent-port", type=int, default=8768)
    parser.add_argument("--child-port", type=int, default=8769)
    args = parser.parse_args()
    parent, child = preview_handlers(args.site.resolve(), args.parent_port, args.child_port)
    with ThreadingHTTPServer(("127.0.0.1", args.parent_port), parent) as host, \
            ThreadingHTTPServer(("127.0.0.1", args.child_port), child) as gallery:
        thread = Thread(target=gallery.serve_forever, daemon=True)
        thread.start()
        print(f"Direct: http://127.0.0.1:{args.parent_port}/index.html", flush=True)
        print(f"Embed:  http://127.0.0.1:{args.parent_port}/hatena-embed-test.html", flush=True)
        try:
            host.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            gallery.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
