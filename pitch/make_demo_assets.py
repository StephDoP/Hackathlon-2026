"""Figures and PDF for the preliminary demo (pitch/CROWD_PILOT_Preliminary_Demo.html).

Run from the repo root in the hack26 environment:
    python pitch/make_demo_assets.py              # map overlay and walkway chart -> pitch/assets/
    python pitch/make_demo_assets.py --pdf        # also print the HTML to pitch/CROWD_PILOT_Preliminary_Demo.pdf
    python pitch/make_demo_assets.py --pdf --png <folder>   # and PNG previews of each page (needs pdftoppm)

Input: pitch/assets/demo_night.json, one SIMULATED night cut from M2's generator (see its "label").
To show another moment, replace that file (same keys) and re-run. Edit the words in the HTML.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PITCH = ROOT / "pitch"
ASSETS = PITCH / "assets"
MAP = ROOT / "hackstage-brain" / "05-Tech" / "nibiru-map"
HTML_FILE = PITCH / "CROWD_PILOT_Preliminary_Demo.html"
PDF_FILE = PITCH / "CROWD_PILOT_Preliminary_Demo.pdf"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

AMBER, RED = 4.0, 5.0                              # people/m2, params.txt [density]
GREEN_C, AMBER_C, RED_C = "#22C55E", "#F59E0B", "#EF4444"
NAVY, BLUE, CYAN, INK = "#0B1736", "#2563EB", "#06B6D4", "#0F1B33"
FONT = "'Segoe UI Variable Display','Segoe UI',Inter,Helvetica,Arial,sans-serif"
# the map's class colours -> neutral, so amber and red mean crowding only
RECOLOUR = {"#BF225D": "#A3AEBF", "#FFAC59": "#D5DCE6", "#8250BC": "#D5DCE6", "#65C9F0": "#D5DCE6",
            "#18B493": "#D5DCE6", "#606C80": "#A3AEBF", "#E3F8F3": "#F3F6FA", "#EDF2FF": "#E2EAFF"}
RESTROKE = {"#7DBFAF": "#B8C2D1"}                # the open attraction's green outline -> grey
LABELS = {"Z03": "Nibiru Arena", "Z04": "Central Stage", "Z05": "Berăria", "Z06": "The Fool",
          "Z01": "Gate 1", "Z02": "Gate 2"}


def colour(d: float) -> tuple[str, float]:
    if d >= RED:
        return RED_C, 1.0
    if d >= AMBER:
        return AMBER_C, 1.0
    return GREEN_C, 0.30 + 0.60 * min(d / AMBER, 1.0)


def map_overlay(night: dict) -> str:
    svg = (MAP / "map_clean.svg").read_text(encoding="utf-8")
    meta = json.loads((MAP / "map_meta.json").read_text(encoding="utf-8"))
    inner = svg[svg.index(">", svg.index("<svg")) + 1:svg.rindex("</svg>")]
    inner = re.sub(r"<title[^>]*>.*?</title>", "", inner, flags=re.S)
    for old, new in RECOLOUR.items():
        inner = inner.replace(f'fill="{old}"', f'fill="{new}"')
    for old, new in RESTROKE.items():
        inner = inner.replace(f'stroke="{old}"', f'stroke="{new}"')
    inner = inner.replace('stroke="#334155" stroke-width="0.4875"', 'stroke="#97A3B6" stroke-width="0.45"')
    links = {r["link_id"]: r for r in csv.DictReader(open(ROOT / "contracts" / "links.csv", encoding="utf-8"))}
    zones = {r["zone_id"]: r for r in csv.DictReader(open(ROOT / "contracts" / "zones.csv", encoding="utf-8"))}
    dens = night["density_at_frame"]
    calm, hot = [], []
    for lid, pts in meta["link_paths_m"].items():
        d = dens.get(lid, 0.0)
        c, op = colour(d)
        w = min(max(0.42 * float(links[lid]["width_m"]), 2.4), 6.5) + (1.6 if d >= AMBER else 0.0)
        p = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        (hot if d >= AMBER else calm).append(
            f'<polyline points="{p}" fill="none" stroke="{c}" stroke-opacity="{op:.2f}" stroke-width="{w:.2f}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>')
    pts = meta["link_paths_m"][night["hotspot_link"]]
    cx = (pts[0][0] + pts[-1][0]) / 2
    cy = (pts[0][1] + pts[-1][1]) / 2
    d0 = dens[night["hotspot_link"]]
    both = sum(night["hotspot_people_each_way"])
    bx, by, bw, bh = 150.0, 300.0, 136.0, 44.0         # callout box, metres on the map
    callout = (
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="30" fill="none" stroke="{RED_C}" stroke-width="0.9" stroke-opacity="0.45"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="22" fill="none" stroke="{RED_C}" stroke-width="1.8"/>'
        f'<line x1="{cx - 21:.1f}" y1="{cy + 8:.1f}" x2="{bx + bw:.1f}" y2="{by + 14:.1f}" stroke="{RED_C}" stroke-width="1.2"/>'
        f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="4" fill="#FFFFFF" stroke="{RED_C}" stroke-width="1.1"/>'
        f'<rect x="{bx}" y="{by}" width="4" height="{bh}" rx="2" fill="{RED_C}"/>'
        f'<text x="{bx + 10}" y="{by + 14}" font-size="11" font-weight="700" fill="{INK}">Bar promenade, {night["frame_clock"]}</text>'
        f'<text x="{bx + 10}" y="{by + 27}" font-size="10" font-weight="600" fill="{RED_C}">{d0:.1f} people/m² (red)</text>'
        f'<text x="{bx + 10}" y="{by + 39}" font-size="9.5" fill="#475569">{both:,.0f} people, both directions</text>')
    labels = []
    for z, name in LABELS.items():
        x, y = float(zones[z]["x_m"]), float(zones[z]["y_m"])
        labels.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-size="11.5" font-weight="700" '
                      f'fill="{NAVY}" stroke="#FFFFFF" stroke-width="3" paint-order="stroke">{html.escape(name)}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 619.5 438.375" font-family="{FONT}">'
            f'<title>CROWD PILOT: NIBIRU twin, SIMULATED walkway crowding at {night["frame_clock"]}</title>'
            f'{inner}<g id="crowding">{"".join(calm)}{"".join(hot)}</g>'
            f'<g id="labels">{"".join(labels)}</g><g id="hotspot">{callout}</g></svg>')


def trace_chart(night: dict) -> str:
    y = night["trace"]
    t0 = night["trace_from_min"]
    W, H, L, R, T, B = 400, 262, 22, 392, 10, 230         # the unit (people/m2) is in the HTML title
    n = len(y)

    def px(i: float) -> float:
        return L + (R - L) * i / (n - 1)

    def py(v: float) -> float:
        return B - (B - T) * min(v, 6.0) / 6.0

    def clock(m: int) -> str:
        m += 18 * 60
        return f"{m // 60 % 24:02d}:{m % 60:02d}"

    hit = next(i for i, v in enumerate(y) if v >= AMBER)            # first minute at amber
    set_end = next(s["end_min"] for s in night["arena_sets"] if s["end_min"] <= t0 + hit)
    parts = [f'<rect x="{px(hit - 30):.1f}" y="{T}" width="{px(hit - 10) - px(hit - 30):.1f}" height="{B - T}" fill="{CYAN}" fill-opacity="0.12"/>',
             f'<text x="{(px(hit - 30) + px(hit - 10)) / 2:.1f}" y="{T + 14}" text-anchor="middle" font-size="10" font-weight="700" fill="#0E7490">warning window</text>',
             f'<text x="{(px(hit - 30) + px(hit - 10)) / 2:.1f}" y="{T + 27}" text-anchor="middle" font-size="9.5" fill="#0E7490">10–30 min ahead</text>']
    for v in (0, 2, 6):
        parts.append(f'<line x1="{L}" y1="{py(v):.1f}" x2="{R}" y2="{py(v):.1f}" stroke="#E2E8F0" stroke-width="0.8"/>')
    for v in (0, 2):
        parts.append(f'<text x="{L - 6}" y="{py(v) + 3.5:.1f}" text-anchor="end" font-size="10" fill="#64748B">{v}</text>')
    for v, c, lab in ((AMBER, AMBER_C, "amber 4"), (RED, RED_C, "red 5")):
        parts.append(f'<line x1="{L}" y1="{py(v):.1f}" x2="{R}" y2="{py(v):.1f}" stroke="{c}" stroke-width="1.3" stroke-dasharray="4 3"/>'
                     f'<text x="{R - 2}" y="{py(v) - 4:.1f}" text-anchor="end" font-size="10" font-weight="700" fill="{c}">{lab}</text>')
    xs = px(set_end - t0)
    parts.append(f'<line x1="{xs:.1f}" y1="{T}" x2="{xs:.1f}" y2="{B}" stroke="{NAVY}" stroke-width="1" stroke-dasharray="2 3"/>'
                 f'<text x="{xs - 5:.1f}" y="{T + 62}" text-anchor="end" font-size="10" font-weight="700" fill="{NAVY}">Arena set ends</text>'
                 f'<text x="{xs - 5:.1f}" y="{T + 75}" text-anchor="end" font-size="10" font-weight="700" fill="{NAVY}">{clock(set_end)}</text>')
    line = " ".join(f"{px(i):.1f},{py(v):.1f}" for i, v in enumerate(y))
    parts.append(f'<polygon points="{px(0):.1f},{B} {line} {px(n - 1):.1f},{B}" fill="{BLUE}" fill-opacity="0.10"/>'
                 f'<polyline points="{line}" fill="none" stroke="{BLUE}" stroke-width="2" stroke-linejoin="round"/>')
    peak = max(range(n), key=lambda i: y[i])
    parts.append(f'<circle cx="{px(peak):.1f}" cy="{py(y[peak]):.1f}" r="3.2" fill="{RED_C}"/>'
                 f'<text x="{px(peak) + 6:.1f}" y="{py(y[peak]) - 5:.1f}" font-size="10.5" font-weight="800" fill="{RED_C}">{y[peak]:.1f}</text>')
    for i in range(0, n, 20):
        parts.append(f'<text x="{px(i):.1f}" y="{B + 15}" text-anchor="middle" font-size="10" fill="#64748B">{clock(t0 + i)}</text>')
    parts.append(f'<line x1="{L}" y1="{B}" x2="{R}" y2="{B}" stroke="#94A3B8" stroke-width="1"/>'
                 f'<text x="{R}" y="{H - 1}" text-anchor="end" font-size="9" font-weight="700" letter-spacing="1" fill="#94A3B8">SIMULATED</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{FONT}">'
            f'<title>SIMULATED density on the Bar promenade</title>{"".join(parts)}</svg>')


def words(text: str) -> int:
    return len(re.findall(r"[A-Za-zÀ-ž0-9][^\s|·→↓]*", text))


def count_words() -> int:
    page = HTML_FILE.read_text(encoding="utf-8")
    page = re.sub(r"<!--.*?-->|<style.*?</style>|<script.*?</script>|<title.*?</title>", " ", page, flags=re.S)
    page = re.sub(r"<svg.*?</svg>", " ", page, flags=re.S)                 # inline icons have no words
    total = words(html.unescape(re.sub(r"<[^>]+>", " ", page)))
    for f in ("map_overlay.svg", "trace.svg"):
        svg = (ASSETS / f).read_text(encoding="utf-8")
        svg = re.sub(r"<title.*?</title>|<desc.*?</desc>", " ", svg, flags=re.S)
        total += words(" ".join(re.findall(r"<text[^>]*>([^<]*)</text>", svg)))
    return total


def print_pdf(png_dir: Path | None) -> None:
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={profile}", "--virtual-time-budget=4000",
                        f"--print-to-pdf={PDF_FILE}", HTML_FILE.as_uri()], check=True, timeout=120)
    print(f"PDF -> {PDF_FILE}")
    if png_dir:
        png_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run([shutil.which("pdftoppm") or "pdftoppm", "-r", "110", "-png", str(PDF_FILE),
                        str(png_dir / "page")], check=True, timeout=120)
        print(f"PNG previews -> {png_dir}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pdf", action="store_true", help="print the HTML to the PDF with Microsoft Edge")
    ap.add_argument("--png", type=Path, help="folder for PNG previews of the PDF pages (needs --pdf)")
    args = ap.parse_args()
    night = json.loads((ASSETS / "demo_night.json").read_text(encoding="utf-8"))
    (ASSETS / "map_overlay.svg").write_text(map_overlay(night), encoding="utf-8")
    (ASSETS / "trace.svg").write_text(trace_chart(night), encoding="utf-8")
    print(f"figures -> {ASSETS}; words in the document: {count_words()} (limit 450)")
    if args.pdf:
        print_pdf(args.png)


if __name__ == "__main__":
    main()
