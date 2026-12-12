"""Map adapter (M2): the 2D map contracts -> the zones table the night generator reads.

    python -m twin.map_adapter                      # reads contracts/, writes twin/map_zones.csv
    python -m twin.map_adapter --contracts path/to/folder --out twin/map_zones.csv

Input: the map's contracts (PLAN (WIP) -> Contracts): zones.csv, and if present nodes.csv,
links.csv and buildings.csv. The map is the reference: nothing on it is changed. Output: one row
per map zone with
  zone_id, name, map_name, type, area_m2, region, access_walkway, access_how, hosts, walk_m

  zone_id, type, area_m2  copied from the map, never changed.
  name                    the template's name for the stages and entrances ("Nibiru Arena" ->
                          "Arena"), so twin/schedule_template.yaml resolves; the map name otherwise.
  map_name                the name exactly as on the map.
  region                  N, C or S: which third of the line from Entrance NW to Entrance SE the
                          zone's label point sits in. The zone model uses it for walking distance.
  access_walkway          the walkway zone people walk through to reach the zone (and leave by):
                          the nearest walkway along the links ("network"), or, if the zone has no
                          node, the walkway zone with the closest label point ("nearest").
  hosts                   template stages the map draws as a building inside this zone, not as a
                          zone of their own (Eclipse stands on Fashion Street): their sets play here.
  walk_m                  JSON list: walking distance in metres to every zone, in table order, along
                          the links (shortest path); straight line x 1.3 where there is no path.
  via                     JSON {destination zone: {walkway zone: share of the walk}}: the walkway
                          zones the shortest path crosses, so walkers show up on every one of them.

Once twin/map_zones.csv exists, the generator and the tests use it instead of
twin/provisional_zones.csv (see twin.schedule.default_zones).
"""
from __future__ import annotations

import argparse
import heapq
import json
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

from twin.schedule import MAP_ZONES, load_template

ROOT = Path(__file__).resolve().parent.parent
WALKWAY = "walkway"
DESTINATIONS = {"venue", "music_spot", "bar", "food", "shop", "toilets", "fun_sport"}
# Template name -> other spellings on the map (the tracer's ZONE_LIST names first).
ALIASES = {
    "Entrance NW": ["Gate 1 · railway"],
    "Entrance SE": ["Gate 2 · Henri Coandă"],
    "Arena": ["Nibiru Arena", "LOC-A Nibiru Arena"],
    "Central Stage": ["Nibiru Central Stage"],
    "Berăria": ["Berăria Nibiru", "Beraria Nibiru"],
    "Piațeta": ["Piațeta Nibiru", "Piateta Nibiru"],
}
OUT_COLUMNS = ["zone_id", "name", "map_name", "type", "area_m2", "region", "access_walkway", "access_how", "hosts", "walk_m", "via"]
DETOUR = 1.3        # straight line -> walking distance where the map has no path


def norm(name: str) -> str:
    """Compare names without case, extra spaces or the two ways of typing ș and ț."""
    s = unicodedata.normalize("NFC", str(name)).replace("ş", "ș").replace("ţ", "ț").replace("Ş", "Ș").replace("Ţ", "Ț")
    return " ".join(s.casefold().split())


def read_contracts(folder: Path):
    zones = pd.read_csv(folder / "zones.csv", encoding="utf-8-sig", keep_default_na=False, dtype={"zone_id": str})
    for col in ("zone_id", "name", "type", "area_m2", "x_m", "y_m"):
        if col not in zones.columns:
            raise ValueError(f"zones.csv has no '{col}' column (columns: {list(zones.columns)})")
    zones["area_m2"] = pd.to_numeric(zones["area_m2"], errors="raise").astype(float)
    zones[["x_m", "y_m"]] = zones[["x_m", "y_m"]].apply(pd.to_numeric, errors="raise").astype(float)
    nodes = links = None
    if (folder / "nodes.csv").exists() and (folder / "links.csv").exists():
        nodes = pd.read_csv(folder / "nodes.csv", encoding="utf-8-sig", keep_default_na=False, dtype={"zone_id": str})
        links = pd.read_csv(folder / "links.csv", encoding="utf-8-sig", keep_default_na=False,
                            dtype={"link_id": str, "zone_id": str})
    buildings = None
    if (folder / "buildings.csv").exists():
        buildings = pd.read_csv(folder / "buildings.csv", encoding="utf-8-sig", keep_default_na=False, dtype={"zone_id": str})
    return zones, nodes, links, buildings


def _lookup(names, ids) -> dict[str, list]:
    out: dict[str, list] = {}
    for i, name in zip(ids, names):
        out.setdefault(norm(name), []).append(i)
    return out


def template_names(zones: pd.DataFrame, tpl: dict, buildings: pd.DataFrame | None = None):
    """Find every template stage and entrance on the map: as a zone (zone_id -> template name), or,
    for stages, as a building inside a zone (zone_id -> [stage names], plus stage -> building node).
    Fails loudly if one is on neither."""
    by_zone = _lookup(zones["name"], zones["zone_id"])
    by_building = {} if buildings is None else _lookup(buildings["name"], buildings.index)
    found, hosts, host_nodes, missing = {}, {}, {}, []
    for want in list(tpl["stages"]) + list(tpl["entrances"]):
        spellings = [want, *ALIASES.get(want, [])]
        hits = sorted({z for n in spellings for z in by_zone.get(norm(n), [])})
        if len(hits) > 1:
            raise ValueError(f"'{want}' matches several map zones: {hits}")
        if hits:
            found[hits[0]] = want
            continue
        rows = sorted({b for n in spellings for b in by_building.get(norm(n), [])})
        if want in tpl["stages"] and len(rows) == 1:
            b = buildings.loc[rows[0]]
            hosts.setdefault(b["zone_id"], []).append(want)
            if str(b.get("node_id", "")).strip():
                host_nodes[want] = int(float(b["node_id"]))
        else:
            missing.append(want)
    if missing:
        raise KeyError(f"map has no zone or building for {missing}; add the map's spelling to ALIASES in "
                       f"twin/map_adapter.py. Map zone names: {sorted(zones['name'])}")
    return found, hosts, host_nodes


def regions(zones: pd.DataFrame, entrance_ids: dict[str, str]) -> list[str]:
    """N, C or S by the label point's position along the line Entrance NW -> Entrance SE (thirds)."""
    xy = zones.set_index("zone_id")[["x_m", "y_m"]]
    a, b = xy.loc[entrance_ids["Entrance NW"]].to_numpy(), xy.loc[entrance_ids["Entrance SE"]].to_numpy()
    axis = b - a
    if not np.any(axis):
        raise ValueError("Entrance NW and Entrance SE have the same position")
    s = ((xy.to_numpy() - a) @ axis) / (axis @ axis)
    return ["N" if v < 1 / 3 else "S" if v > 2 / 3 else "C" for v in s]


def _walk_distances(sources: list[int], adj: dict[int, list[tuple[int, float]]]) -> dict[int, float]:
    """Shortest walking distance in metres from any source node to every reachable node."""
    dist = {s: 0.0 for s in sources}
    heap = [(0.0, s) for s in sources]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist.get(u, np.inf):
            continue
        for v, w in adj.get(u, []):
            if d + w < dist.get(v, np.inf):
                dist[v] = d + w
                heapq.heappush(heap, (d + w, v))
    return dist


def _shortest(sources: list[int], adj: dict) -> tuple[dict, dict]:
    """Dijkstra from a set of nodes; prev[node] = (previous node, link length, link zone)."""
    dist, prev = {s: 0.0 for s in sources}, {}
    heap = [(0.0, s) for s in sources]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist.get(u, np.inf):
            continue
        for v, w, z in adj.get(u, []):
            if d + w < dist.get(v, np.inf):
                dist[v], prev[v] = d + w, (u, w, z)
                heapq.heappush(heap, (d + w, v))
    return dist, prev


def walks(zones, nodes, links, hosts: dict, host_nodes: dict) -> tuple[np.ndarray, list[dict]]:
    """Zone x zone walking distance in metres along the links, and for each pair the walkway
    zones the shortest path crosses (share of its length). A zone is reached at its stage
    building's node if it hosts one, else at its own nodes, else at the ends of its links."""
    zid = zones["zone_id"].tolist()
    ztype = dict(zip(zid, zones["type"]))
    xy = zones[["x_m", "y_m"]].to_numpy()
    out = DETOUR * np.hypot(*(xy[:, None, :] - xy[None, :, :]).transpose(2, 0, 1))
    via: list[dict] = [{} for _ in zid]
    if nodes is None or links is None or not len(links):
        return out.round(1), via
    adj: dict[int, list] = {}
    for u, v, length, z in zip(links["from_node"].astype(int), links["to_node"].astype(int),
                               links["length_m"].astype(float), links["zone_id"]):
        adj.setdefault(u, []).append((v, length, z))
        adj.setdefault(v, []).append((u, length, z))
    anchors = []
    for z in zid:
        a = [host_nodes[s] for s in hosts.get(z, []) if s in host_nodes]
        a = a or nodes.loc[nodes["zone_id"] == z, "node_id"].astype(int).tolist()
        a = a or links.loc[links["zone_id"] == z, ["from_node", "to_node"]].astype(int).stack().tolist()
        anchors.append(sorted(set(a)))
    for i, src in enumerate(anchors):
        if not src:
            continue
        dist, prev = _shortest(src, adj)
        for j, dst in enumerate(anchors):
            if not dst:
                continue
            end = min(dst, key=lambda n: dist.get(n, np.inf))
            if not np.isfinite(dist.get(end, np.inf)):
                continue
            out[i, j] = dist[end]
            on: dict[str, float] = {}
            while end in prev:
                end, w, z = prev[end]
                if ztype.get(z) == WALKWAY:
                    on[z] = on.get(z, 0.0) + w
            total = sum(on.values())
            if i != j and total > 0:
                via[i][zid[j]] = {z: round(length / total, 3) for z, length in on.items()}
    out = np.minimum(out, out.T)          # links are two-way
    np.fill_diagonal(out, 0.0)
    return out.round(1), via


def access_walkways(zones: pd.DataFrame, nodes: pd.DataFrame | None, links: pd.DataFrame | None) -> tuple[list[str], list[str]]:
    """Walkway zone that serves each zone, and how it was found."""
    ztype = dict(zip(zones["zone_id"], zones["type"]))
    walk_zones = [z for z, t in ztype.items() if t == WALKWAY]
    if not walk_zones:
        raise ValueError("the map has no zone of type 'walkway'")
    xy = zones.set_index("zone_id")[["x_m", "y_m"]]
    adj: dict[int, list[tuple[int, float]]] = {}
    walk_links = pd.DataFrame()
    if nodes is not None and links is not None and len(links):
        for u, v, length in zip(links["from_node"].astype(int), links["to_node"].astype(int), links["length_m"].astype(float)):
            adj.setdefault(u, []).append((v, length))
            adj.setdefault(v, []).append((u, length))
        walk_links = links[links["zone_id"].map(ztype) == WALKWAY]
    node_zone = {} if nodes is None else dict(zip(nodes["node_id"].astype(int), nodes["zone_id"]))

    serve, how = [], []
    for zid, t in ztype.items():
        if t == WALKWAY:
            serve.append(""), how.append("")
            continue
        own = [n for n, z in node_zone.items() if z == zid]
        best = None
        if own and len(walk_links):
            dist = _walk_distances(own, adj)
            reach = [(min(dist.get(int(u), np.inf), dist.get(int(v), np.inf)), wz)
                     for u, v, wz in zip(walk_links["from_node"], walk_links["to_node"], walk_links["zone_id"])]
            d, wz = min(reach)
            if np.isfinite(d):
                best = (wz, "network")
        if best is None:
            gaps = np.hypot(*(xy.loc[walk_zones].to_numpy() - xy.loc[zid].to_numpy()).T)
            best = (walk_zones[int(np.argmin(gaps))], "nearest")
        serve.append(best[0]), how.append(best[1])
    return serve, how


def adapt(folder: Path, tpl: dict | None = None) -> pd.DataFrame:
    """Read the map contracts in `folder` and return the generator's zones table."""
    tpl = tpl or load_template()
    zones, nodes, links, buildings = read_contracts(folder)
    if not zones["zone_id"].is_unique:
        raise ValueError("duplicate zone ids in zones.csv")
    if (zones["area_m2"] <= 0).any():
        raise ValueError(f"zones with no walkable area: {list(zones.loc[zones.area_m2 <= 0, 'zone_id'])}")
    named, hosts, host_nodes = template_names(zones, tpl, buildings)
    entrance_ids = {name: zid for zid, name in named.items() if name in tpl["entrances"]}
    out = pd.DataFrame({
        "zone_id": zones["zone_id"],
        "name": [named.get(z, n) for z, n in zip(zones["zone_id"], zones["name"])],
        "map_name": zones["name"],
        "type": zones["type"],
        "area_m2": zones["area_m2"],
        "region": regions(zones, entrance_ids),
    })
    out["access_walkway"], out["access_how"] = access_walkways(zones, nodes, links)
    out["hosts"] = [";".join(hosts.get(z, [])) for z in zones["zone_id"]]
    dist, via = walks(zones, nodes, links, hosts, host_nodes)
    out["walk_m"], out["via"] = [row.tolist() for row in dist], via
    return out[OUT_COLUMNS]


def save(z: pd.DataFrame, path: Path) -> None:
    """Write the zones table; walk_m and via as JSON so twin.schedule.load_zones reads them back."""
    z.assign(walk_m=z.walk_m.map(json.dumps), via=z.via.map(lambda v: json.dumps(v, ensure_ascii=False))).to_csv(
        path, index=False, encoding="utf-8")


def report(z: pd.DataFrame, tpl: dict) -> str:
    """Plain-text summary to read before regenerating the nights."""
    lines = [z.assign(amber_people=(4 * z.area_m2).round().astype(int))
              .to_string(index=False, columns=["zone_id", "map_name", "name", "type", "area_m2", "amber_people", "region", "access_walkway", "access_how"])]
    arena = z.loc[z.name == "Arena", "area_m2"]
    if len(arena) and 5.5 * arena.iloc[0] < 30_000:
        lines.append(f"NOTE: Arena holds at most {5.5 * arena.iloc[0]:,.0f} people at 5.5/m2 (about 30,000 expected); the rest will queue.")
    nearest = z.loc[z.access_how == "nearest", "zone_id"].tolist()
    if nearest:
        lines.append(f"NOTE: no walking path found for {nearest}; walkway chosen by nearest label point.")
    for zid, mname, h in zip(z.zone_id, z.map_name, z.hosts):
        if h:
            lines.append(f"stage building on the map: {h} -> plays in {zid} {mname}")
    walk = np.array([json.loads(w) if isinstance(w, str) else w for w in z.walk_m])
    crossed = {w for v in z.via for shares in v.values() for w in shares}
    unused = sorted(set(z.loc[z.type == WALKWAY, "zone_id"]) - crossed)
    lines.append(f"walkways on some shortest path: {len(crossed)} of {(z.type == WALKWAY).sum()}" + (f" (never: {unused})" if unused else ""))
    lines.append(f"walking distances: median {np.median(walk[walk > 0]):.0f} m, longest {walk.max():.0f} m")
    lines.append("regions: " + ", ".join(f"{r} {n}" for r, n in z.region.value_counts().sort_index().items()))
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="2D map contracts -> zones table for the night generator")
    ap.add_argument("--contracts", default=str(ROOT / "contracts"), help="folder with zones.csv (+ nodes.csv, links.csv)")
    ap.add_argument("--out", default=str(MAP_ZONES))
    args = ap.parse_args()
    tpl = load_template()
    z = adapt(Path(args.contracts), tpl)
    from twin.validate import check_zones                      # late import: validate imports the zone model
    check_zones(z, tpl)
    save(z, Path(args.out))
    print(report(z, tpl))
    print(f"\n{len(z)} zones -> {args.out}")


if __name__ == "__main__":
    main()
