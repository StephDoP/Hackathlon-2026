"""Serve the twin playground on this laptop: python -m scripts.serve_playground [--port 8765] [--no-browser]

The page comes from app/playground/, the map from the repo's hackstage-brain/05-Tech/nibiru-map/map.svg
(that file only, as it is) and the nights from HACK_DATA/replays/ (made by scripts.export_replays), at
http://127.0.0.1:8765/. It listens on 127.0.0.1 only, so no other machine can open it. Nothing is
cached, so the page picks up nights as the export finishes them. Ctrl+C stops it.
"""
from __future__ import annotations

import argparse
import http.server
import posixpath
import urllib.parse
import webbrowser
from pathlib import Path

from ml.data import hack_data

REPO = Path(__file__).resolve().parents[1]
PAGE = REPO / "app" / "playground"
FIXED = {"/map.svg": REPO / "hackstage-brain" / "05-Tech" / "nibiru-map" / "map.svg"}   # the team's map
TYPES = {".js": "text/javascript", ".json": "application/json", ".css": "text/css", ".svg": "image/svg+xml",
         ".html": "text/html; charset=utf-8"}   # Windows' registry can map .js to text/plain


def resolve(url_path: str, page: Path, replays: Path, fixed: dict[str, Path] | None = None) -> Path | None:
    """The file a URL path names (a fixed path's own file, /replays/... from the replays folder,
    anything else from the page folder), or None if it would leave its folder."""
    path = posixpath.normpath(urllib.parse.unquote(urllib.parse.urlsplit(url_path).path))
    if fixed and path in fixed:
        return fixed[path]
    base, rel = (replays, path[len("/replays/"):]) if path.startswith("/replays/") else (page, path.lstrip("/"))
    base = base.resolve()
    target = (base / rel).resolve()
    if target != base and base not in target.parents:
        return None
    return target / "index.html" if target.is_dir() else target


def handler(page: Path, replays: Path) -> type:
    class Handler(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **TYPES}

        def translate_path(self, path: str) -> str:
            target = resolve(path, page, replays, FIXED)
            return str(target) if target else str(page / "not-found")

        def end_headers(self) -> None:
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_request(self, code="-", size="-") -> None:
            if isinstance(code, int) and code >= 400:      # only failures; HTTPStatus is an int
                super().log_request(code, size)

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true", help="don't open the page in the browser")
    args = ap.parse_args()
    replays = hack_data() / "replays"
    if not (replays / "manifest.json").exists():
        print(f"no replays in {replays} yet: run python -m scripts.export_replays (the page waits for them)")
    url = f"http://127.0.0.1:{args.port}/"
    with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler(PAGE, replays)) as server:
        print(f"twin playground: {url}   (Ctrl+C stops it)", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("stopped")


if __name__ == "__main__":
    main()
