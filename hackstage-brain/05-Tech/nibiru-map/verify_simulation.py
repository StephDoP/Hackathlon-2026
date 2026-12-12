"""Optional local diagnostic using the team's PedNStream workshop and this map.
Run from the map folder with the hack26 interpreter. Generated network files
are temporary. Does not edit the engine, generate training data or fit a model.
"""
from pathlib import Path
import tempfile
import sys
import csv
import math
import os

os.environ["MPLBACKEND"]="Agg"
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parent
root=next((p for p in base.parents if (p/"params.py").exists() and (p/"third_party").exists()), None)
if len(sys.argv)>1:
    root=Path(sys.argv[1]).resolve()
if not root:
    raise SystemExit("Pass the Hackathlon 2026 project directory as the first argument.")
sys.path[:0]=[str(root),str(root/"third_party/pednstream/src"),str(root/"third_party/pednstream-workshop/src")]
import params
from pednstream_workshop.tools import make_network,run
import numpy as np


def rows(name):
    with (base/name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check():
    ns=rows("nodes.csv")
    es=rows("links.csv")
    terms=[int(r["node_id"]) for r in ns if r["kind"] in {"gate","venue"}]
    gates=[int(r["node_id"]) for r in ns if r["kind"]=="gate"]
    pos={int(r["node_id"]):(float(r["x_m"]),float(r["y_m"])) for r in ns}
    widths={r["link_id"]:float(r["width_m"]) for r in es}
    lengths={r["link_id"]:float(r["length_m"]) for r in es}
    names={int(r["node_id"]):r["name"] for r in ns}
    kwargs=params.network_kwargs()
    kwargs.update(minutes=45,seed=2026)
    with tempfile.TemporaryDirectory() as temp:
        folder=make_network(list(widths),pos,terms,terms,widths=widths,lengths=lengths,
                            names=names,folder=Path(temp)/"test",**kwargs)
        res=run(network_dir=folder,arrivals={g:np.full(30,10) for g in gates})
        n=res.network
        t=res.steps-1
        assert len(n.path_finder.od_paths)==len(terms)*(len(terms)-1)
        assert all(n.path_finder.od_paths[(i,j)] for i in terms for j in terms if i!=j)
        assert set(res.corridors)==set(widths)
        # Workshop stores the measured lengths to the nearest 0.1 m.
        assert all(math.isclose(n.links[tuple(map(int,k.split("_")))].length,d,abs_tol=.050001)
                   for k,d in lengths.items())
        print(f"SIMULATED connectivity check | {len(n.path_finder.od_paths)} OD pairs | {len(res.corridors)} links")
        departures=sum(int(n.nodes[i].virtual_incoming_link.cumulative_outflow[t]) for i in terms)
        arrived={i:int(n.nodes[i].virtual_outgoing_link.cumulative_inflow[t]) for i in terms}
        for i,k in arrived.items():
            print(f"{names[i]:28s} {k} arrivals")
        assert all(v>0 for v in arrived.values())
        on_links=0
        rounded=0
        for link in n.links.values():
            if str(link.link_id).startswith("virtual"):
                continue
            left=int(link.num_pedestrians[t])
            on_links+=left
            if left:
                node=link.end_node
                row=node.incoming_links.index(link)
                sent=link.sending_flow[t-1]
                split=node.turning_fractions.reshape(node.source_num,node.dest_num-1)[row]
                if sent>0 and max(split)*sent<1:
                    rounded+=left
        print(f"{departures} entered, {sum(arrived.values())} arrived, {on_links} on links")
        assert departures==600 and departures==sum(arrived.values())+on_links
        if on_links:
            print("WARNING: Some trips did not finish in 45 simulated minutes.")
            print(f"{rounded} people were on links where every final potential turn was below one person.")
            print("Review junction rounding before using this run for clearance metrics.")


if __name__=="__main__":
    check()
