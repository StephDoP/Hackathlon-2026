"""Deal cards for one night (M2), SIMULATED: python -m scripts.deal_cards --night 101 [--alerts fired_alerts.csv]

The alerts come from the forecaster (--alerts: M1's alert table, columns night_id, zone_id,
t_min, and eta_min if known, as scripts/train_eval.py writes fired_alerts.csv; only
--method's rows if it has a method column, and --seed's if a seed column). Without --alerts,
a stand-in: an alert --lead minutes before each real hotspot of the night. Every deal that fits is tested
in the twin at the three appeal levels (twin/rollout.py) and ranked as twin/recommend.py says
("tested"): by the worst case over the three appeal levels, then the mid level. The top 3
become the card's options, each with its effect, "start by" (the latest of 0, 5 or 10 minutes
after the alert at which it still helps at the mid appeal), the people it draws, and the
messages for the organiser and the attendees. If the alerted zone never goes over the amber
limit in the replay without a deal (a false alert), the card says no action is needed there.
Writes HACK_DATA/deals/cards_night_<id>.json.
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from ml.data import hack_data
from ml.episodes import amber_episodes
from scripts.make_deal_rollouts import NOISE_SEED, SEED, situation
from twin import deals, recommend, rollout
from twin.schedule import clock
from twin.zone_model import WALK_M_PER_MIN

TOP = 3
DELAYS = (0, 5, 10)


def card(job: tuple) -> dict:
    nid, folder, minutes, zone_id, m0, expected, origin, n = job
    folder = Path(folder)
    df = pd.read_parquet(folder / f"night_{nid:04d}.parquet")
    lu = pd.read_csv(folder / "lineups.csv")
    lu = lu[lu.night_id == nid]
    e = pd.Series({"zone_id": zone_id})
    sc, zones, tpl = rollout.night_scenario(nid, folder)
    snap = rollout.snapshots(sc, zones, tpl, [m0])[m0]
    L, name = snap.beh.L, zones.set_index("zone_id")["name"]
    hz = L.zid.index(e.zone_id)
    sit = situation(df, lu, e, m0)
    src = L.zid.index(sit["source_zone"]) if sit["source_zone"] else None
    base = rollout.replay(snap, minutes, seed=SEED)
    noise = abs(rollout.compare(base, rollout.replay(snap, minutes, seed=NOISE_SEED), m0, minutes, hz)["over_pm_cut"])
    heard = deals.audience(snap.beh, hz)
    cat = deals.load_deals()
    opts = []
    for did, d in cat.iterrows():
        z = deals.spot(d, snap.beh, m0, hz, src)
        if z is None or not deals.possible(d, m0):
            continue
        t0 = max(m0, m0 + int(sit["min_to_source_end"])) if d["kind"] == "stay" else m0
        res = {}
        for level in deals.LEVELS:
            w = rollout.replay(snap, minutes, deals.change(d, level, t0, z, heard), seed=SEED)
            res[level] = {**rollout.compare(base, w, m0, minutes, hz), "people_at_spot": w.deals[0]["claimed"], "beh": w}
        opts.append((did, d, z, t0, res))
    worst = lambda r: min(x["over_pm_cut"] for x in r.values())
    opts.sort(key=lambda o: (worst(o[4]) > noise, worst(o[4]), o[4]["mid"]["over_pm_cut"]), reverse=True)

    def start_by(d, z, t0) -> str:
        if d["kind"] == "stay":
            return clock(t0)
        ok = [dl for dl in DELAYS if rollout.compare(base, rollout.replay(snap, minutes, deals.change(d, "mid", m0 + dl, z, heard), seed=SEED),
                                                     m0, minutes, hz)["over_pm_cut"] > noise]
        return clock(m0 + max(ok)) if ok else "now (not enough even then)"

    walk_from = src if src is not None else hz
    options = []
    for rank, (did, d, z, t0, res) in enumerate(opts[:TOP], 1):
        fill = {"n": n, "spot": name[L.zid[z]], "start": clock(t0), "end": clock(t0 + int(d["duration_min"])),
                "source": name[sit["source_zone"]] if sit["source_zone"] else "the stage",
                "walk": max(1, round(L.dist[walk_from, z] / WALK_M_PER_MIN))}
        options.append({
            "rank": rank, "deal_id": did, "deal": d["deal"], "kind": d["kind"], "spot": fill["spot"], "start": fill["start"],
            "end": fill["end"], "start_by": start_by(d, z, t0), "who_acts": d["who_acts"], "risks": d["risks"],
            "organiser": d["organiser_text"].format(**fill), "attendee": d["attendee_text"].format(**fill),
            "effect": {lv: {"people_minutes_over_amber_removed": round(r["over_pm_cut"]),
                            "verdict": recommend.verdict(pd.Series([r["over_pm_cut"]]), pd.Series([noise]))[0],
                            "peak_with": round(r["peak_deal"], 2), "amber_minutes_with": r["amber_min_deal"],
                            "people_at_spot": round(r["people_at_spot"]), "new_hotspots": [name[x] for x in r["new_hot"].split(",") if x]}
                       for lv, r in res.items()},
        })
    first = opts[0][4]["mid"] if opts else None
    without = rollout.measures(base, m0, minutes, hz)
    t = list(range(max(m0 - 30, 0), m0 + minutes))
    before = df[(df.zone_id == e.zone_id) & df.t_min.between(t[0], m0 - 1)].sort_values("t_min").density.round(3).tolist()
    series = lambda b: before + (b.out["people"][hz, m0:m0 + minutes] / L.area[hz]).round(3).tolist()
    return {
        "action_needed": bool(without["zone_over_pm"] > 0),
        "hotspot": {"zone_id": e.zone_id, "name": name[e.zone_id], "alert_from": origin, "alert_at": clock(m0),
                    "amber_expected_at": clock(expected) if expected is not None else None,
                    "density_at_alert": sit["density_now"], "peak_without": round(without["peak"], 2),
                    "amber_minutes_without": without["amber_min"],
                    "zone_people_minutes_over_amber_without": round(without["zone_over_pm"]),
                    "site_people_minutes_over_amber_without": round(without["over_pm"]),
                    "chance_variation": round(noise),
                    "source": {"zone": name[sit["source_zone"]], "set_ends_in_min": sit["min_to_source_end"]} if sit["source_zone"] else None},
        "options": options,
        "series": {"clock": [clock(m) for m in t], "density_without": series(base),
                   "density_with_top_option_mid": series(first["beh"]) if first else None,
                   "alert_index": t.index(m0)},
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--night", type=int, default=101, help="night id (101 = the demo night)")
    ap.add_argument("--nights", default=None, help="dataset folder (default HACK_DATA/nights)")
    ap.add_argument("--alerts", default=None, help="the forecaster's alerts (csv); default: the stand-in")
    ap.add_argument("--method", default="lightgbm", help="with --alerts: rows of this method, if the table has a method column")
    ap.add_argument("--seed", type=int, default=0, help="with --alerts: rows of this seed, if the table has a seed column")
    ap.add_argument("--lead", type=int, default=15, help="stand-in alerts: minutes before each real hotspot")
    ap.add_argument("--minutes", type=int, default=40)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=None, help="output file (default HACK_DATA/deals/cards_night_<id>.json)")
    ap.add_argument("--only-first", action="store_true", help="just the night's first hotspot (a quick check)")
    args = ap.parse_args()
    folder = Path(args.nights or hack_data() / "nights").expanduser().resolve()
    if args.alerts:
        al = pd.read_csv(args.alerts)
        al = al[(al.night_id == args.night) & (al.t_min >= 1)]
        if "method" in al:
            al = al[al.method == args.method]
        if "seed" in al:
            al = al[al.seed == args.seed]
        eta = al["eta_min"] if "eta_min" in al else pd.Series(float("nan"), index=al.index)
        alerts = [(z, int(t), None if pd.isna(h) else int(t + h), "forecaster") for z, t, h in zip(al.zone_id, al.t_min, eta)]
    else:
        eps = amber_episodes(pd.read_parquet(folder / f"night_{args.night:04d}.parquet"))
        eps = eps[eps.start - args.lead >= 11]
        alerts = [(z, int(s) - args.lead, int(s), f"stand-in: {args.lead} min before the real hotspot")
                  for z, s in zip(eps.zone_id, eps.start)]
    alerts.sort(key=lambda a: a[1])
    if args.only_first:
        alerts = alerts[:1]
    jobs = [(args.night, str(folder), args.minutes, z, m0, exp, origin, n) for n, (z, m0, exp, origin) in enumerate(alerts, 1)]
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        cards = list(ex.map(card, jobs))
    out = Path(args.out) if args.out else hack_data() / "deals" / f"cards_night_{args.night:04d}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "label": "SIMULATED: deal effects tested in the twin; appeal values are assumptions (twin/deals.csv)",
        "night_id": args.night, "alerts": args.alerts or "stand-in", "replay_min": args.minutes, "cards": cards,
    }, indent=2, ensure_ascii=False, default=float), encoding="utf-8")
    print(f"{len(cards)} cards -> {out}")


if __name__ == "__main__":
    main()
