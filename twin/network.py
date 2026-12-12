"""The NIBIRU PedNStream network from the map contracts (M2). SIMULATED.

Reads contracts/nodes.csv, links.csv and zones.csv (identical copies of
hackstage-brain/05-Tech/nibiru-map/) and builds the network with the workshop's
make_network() and the engine settings in params.txt ([[engine-for-the-twin]]).
Gates and venues (nodes 0 to 13) are both origins and destinations.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

import params
from pednstream_workshop.tools import make_network

ROOT = Path(__file__).resolve().parent.parent
CONTRACTS = ROOT / "contracts"


@dataclass
class Site:
    nodes: pd.DataFrame
    links: pd.DataFrame
    gates: list[int]                      # gate nodes (origins of arrivals, destinations of people going home)
    venues: list[int]                     # venue nodes (origins and destinations)
    node_zone: dict[int, str]             # gate or venue node -> its zone
    access: dict[int, tuple[int, int]]    # gate or venue node -> its one walkway (node, neighbour)
    zone_links: dict[str, list[tuple[int, int]]]   # zone -> its walkways, both directions

    @property
    def terminals(self) -> list[int]:
        return self.gates + self.venues


def load_site(folder: Path = CONTRACTS) -> Site:
    nodes = pd.read_csv(folder / "nodes.csv", encoding="utf-8")
    links = pd.read_csv(folder / "links.csv", encoding="utf-8", dtype={"link_id": str, "zone_id": str})
    gates = nodes.loc[nodes.kind == "gate", "node_id"].astype(int).tolist()
    venues = nodes.loc[nodes.kind == "venue", "node_id"].astype(int).tolist()
    terminals = gates + venues
    if sorted(terminals) != list(range(len(terminals))):
        raise ValueError(f"gates and venues must be nodes 0..{len(terminals) - 1}: {sorted(terminals)}")
    access = {}
    for n in terminals:
        own = links[(links.from_node == n) | (links.to_node == n)]
        if len(own) != 1:
            raise ValueError(f"node {n} needs exactly one walkway (has {len(own)})")
        u, v = int(own.from_node.iloc[0]), int(own.to_node.iloc[0])
        access[n] = (n, v if u == n else u)
    zone_links: dict[str, list[tuple[int, int]]] = {}
    for u, v, z in zip(links.from_node.astype(int), links.to_node.astype(int), links.zone_id):
        zone_links.setdefault(z, []).extend([(u, v), (v, u)])
    node_zone = dict(zip(nodes.node_id.astype(int), nodes.zone_id))
    return Site(nodes, links, gates, venues, {n: node_zone[n] for n in terminals}, access, zone_links)


def build(site: Site, folder: Path, sink_capacity: dict[int, float] | None = None, minutes: float | None = None) -> Path:
    """Write the network to `folder` for run(network_dir=...). sink_capacity: venue node -> people per minute."""
    kwargs = params.network_kwargs()
    if minutes is not None:
        kwargs["minutes"] = minutes
    l = site.links
    return make_network(
        list(l.link_id), {int(n): (x, y) for n, x, y in zip(site.nodes.node_id, site.nodes.x_m, site.nodes.y_m)},
        origins=site.terminals, destinations=site.terminals,
        widths=dict(zip(l.link_id, l.width_m.astype(float))), lengths=dict(zip(l.link_id, l.length_m.astype(float))),
        names=dict(zip(site.nodes.node_id.astype(int), site.nodes.name)),
        sink_capacity=sink_capacity or None, folder=folder, **kwargs)
