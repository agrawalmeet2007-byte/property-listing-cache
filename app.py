import argparse
import json
import sqlite3
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from listings import Catalogue, encode

ROOT = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True

    def log_message(self, *_):
        pass

    def reply(self, status, body, cache="NONE", mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Cache", cache)
        self.end_headers()
        self.wfile.write(body)

    def handle_route(self):
        target = urlsplit(self.path)
        store = self.server.store
        if self.command == "PATCH":
            self.close_connection = True
            if self.headers.get_content_type() != "application/json":
                raise ValueError("Expected application/json")
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 2048:
                raise ValueError("Invalid body size")
            if not target.path.startswith("/listings/"):
                raise LookupError("Unknown route")
            fields = json.loads(self.rfile.read(length))
            return self.reply(200, store.edit(int(target.path[10:]), fields))
        if target.path == "/":
            return self.reply(200, (ROOT/"index.html").read_bytes(), mime="text/html")
        if target.path == "/metrics":
            return self.reply(200, encode(store.cache.stats()))
        if target.path == "/overview":
            return self.reply(200, *store.overview())
        if target.path == "/listings":
            pairs = parse_qsl(target.query, keep_blank_values=True, strict_parsing=True, max_num_fields=3)
            q = dict(pairs)
            if len(q) != len(pairs) or q.keys() - {"city", "kind", "page"}:
                raise ValueError("Invalid or duplicate filter")
            return self.reply(200, *store.search(q.get("city","Pune"), q.get("kind","rent"), int(q.get("page",1))))
        if target.path.startswith("/listings/"):
            return self.reply(200, *store.detail(int(target.path[10:])))
        raise LookupError("Unknown route")

    def do_GET(self):
        try:
            self.handle_route()
        except (ValueError, OverflowError, RecursionError):
            self.reply(400, encode({"error":"Invalid listing, filters or edit"}))
        except LookupError as exc:
            self.reply(404, encode({"error":str(exc)}))
        except sqlite3.Error:
            self.reply(503, encode({"error":"Database unavailable"}))

    do_PATCH = do_GET


def server(path, port, enabled=True):
    store = Catalogue(path, enabled=enabled)
    http = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    http.store = store
    return http


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=ROOT/"properties.sqlite3")
    parser.add_argument("--port", type=int, default=8095)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with server(args.db, args.port, not args.no_cache) as http:
        url = f"http://127.0.0.1:{http.server_port}/"
        print("Property desk", url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
