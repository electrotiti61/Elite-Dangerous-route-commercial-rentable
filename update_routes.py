#!/usr/bin/env python3
"""Calcule les routes commerciales les plus rentables vers chaque système de vente
choisi (données Spansh, alimentées par EDDN comme Inara) et écrit docs/data.json.

Lancement : python update_routes.py        (ajouter --debug pour voir la réponse brute de Spansh)
"""
import datetime as dt
import json
import pathlib
import sys
import time

import requests

# ============================ RÉGLAGES ============================
SELL_SYSTEMS = ["Cubeo"]      # systèmes de vente proposés dans la page (ajoutez-en autant que voulu)
MAX_BUY_DISTANCE_LY = 40      # distance maximale du système d'achat
MIN_PROFIT_PER_T = 10000      # profit minimum par tonne pour garder une route
MIN_SUPPLY = 200              # stock minimum à la station d'achat (t)
MIN_DEMAND = 200              # demande minimum à la station de vente (t)
MAX_BUY_STATION_LS = 5000     # distance maximale de la station d'achat à son étoile
MAX_AGE_HOURS = 72            # ignore les prix plus vieux que ça
TOP_N = 15                    # nombre de routes gardées par système de vente
MAX_PER_COMMODITY = 2         # routes gardées par marchandise
EXCLUDE_CARRIERS = True       # les porte-vaisseaux ont souvent des prix faussés
PAGES = 3                     # pages de 100 stations lues par marchandise
MAX_COMMODITIES = 40          # marchandises testées par système de vente
# ==================================================================

API = "https://spansh.co.uk/api/stations/search"
HEADERS = {"User-Agent": "cubeo-trade-tool (outil perso Elite Dangerous)"}
OUT = pathlib.Path(__file__).parent / "docs" / "data.json"
DEBUG = "--debug" in sys.argv
_first = [True]


def search(filters, reference, page):
    payload = {
        "filters": filters,
        "sort": [{"distance": {"direction": "asc"}}],
        "size": 100,
        "page": page,
        "reference_system": reference,
    }
    for attempt in range(3):
        try:
            r = requests.post(API, json=payload, headers=HEADERS, timeout=60)
            r.raise_for_status()
            data = r.json()
            if DEBUG and _first[0]:
                _first[0] = False
                print("--- réponse brute (extrait) ---")
                print(json.dumps(data, ensure_ascii=False)[:1800])
            time.sleep(1)  # politesse envers l'API
            return data.get("results", [])
        except Exception as e:  # noqa: BLE001
            print(f"  essai {attempt + 1}/3 échoué : {e}")
            time.sleep(3 * (attempt + 1))
    raise SystemExit("Spansh ne répond pas ou le format de requête a changé (relancez avec --debug).")


def age_hours(station):
    ts = station.get("market_updated_at") or station.get("updated_at")
    if not ts:
        return None
    try:
        t = dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00").replace(" ", "T"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=dt.timezone.utc)
        return (dt.datetime.now(dt.timezone.utc) - t).total_seconds() / 3600
    except ValueError:
        return None


def fresh(station):
    a = age_hours(station)
    return a is None or a <= MAX_AGE_HOURS


def is_carrier(station):
    return "carrier" in str(station.get("type", "")).lower()


def market(station):
    return {m.get("commodity"): m for m in station.get("market", []) if m.get("commodity")}


def best_sell_prices(system):
    """Meilleure demande par marchandise dans les stations du système de vente."""
    best = {}
    for st in search({}, system, 0):
        if str(st.get("system_name", "")).lower() != system.lower() or not fresh(st):
            continue
        for name, m in market(st).items():
            price, demand = m.get("sell_price") or 0, m.get("demand") or 0
            if demand >= MIN_DEMAND and price >= MIN_PROFIT_PER_T:
                if name not in best or price > best[name]["price"]:
                    best[name] = {"price": price, "demand": demand, "station": st.get("name"),
                                  "ls": st.get("distance_to_arrival") or 0, "age": age_hours(st)}
    return best


def routes_for(system):
    print(f"== {system}")
    sells = best_sell_prices(system)
    print(f"  {len(sells)} marchandise(s) achetée(s) assez cher")
    wanted = sorted(sells, key=lambda n: -sells[n]["price"])[:MAX_COMMODITIES]
    found = []
    for name in wanted:
        sell = sells[name]
        flt = {"market": [{"name": name, "supply": {"comparison": "<=>", "value": [MIN_SUPPLY, 1000000000]}}]}
        cands = []
        for page in range(PAGES):
            batch = search(flt, system, page)
            if not batch:
                break
            for st in batch:
                dist = st.get("distance")
                if dist is not None and dist > MAX_BUY_DISTANCE_LY:
                    batch = None
                    break
                m = market(st).get(name)
                if not m or not fresh(st) or (EXCLUDE_CARRIERS and is_carrier(st)):
                    continue
                if (st.get("distance_to_arrival") or 0) > MAX_BUY_STATION_LS:
                    continue
                buy, supply = m.get("buy_price") or 0, m.get("supply") or 0
                if buy <= 0 or supply < MIN_SUPPLY:
                    continue
                profit = sell["price"] - buy
                if profit >= MIN_PROFIT_PER_T:
                    cands.append({
                        "commodity": name, "ly": round(dist or 0, 2), "profit_per_t": profit,
                        "from": {"system": st.get("system_name"), "station": st.get("name"),
                                 "ls": st.get("distance_to_arrival") or 0, "price": buy, "supply": supply,
                                 "age": age_hours(st)},
                        "to": {"system": system, "station": sell["station"], "ls": sell["ls"],
                               "price": sell["price"], "demand": sell["demand"], "age": sell["age"]},
                    })
            if batch is None:
                break
        cands.sort(key=lambda r: -r["profit_per_t"])
        found += cands[:MAX_PER_COMMODITY]
    found.sort(key=lambda r: -r["profit_per_t"])
    print(f"  {len(found)} route(s) rentable(s)")
    return found[:TOP_N]


def main():
    data = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "settings": {"max_buy_distance_ly": MAX_BUY_DISTANCE_LY, "min_profit_per_t": MIN_PROFIT_PER_T,
                         "min_supply": MIN_SUPPLY, "max_age_hours": MAX_AGE_HOURS},
            "systems": {}}
    for s in SELL_SYSTEMS:
        data["systems"][s] = routes_for(s)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Écrit : {OUT}")


if __name__ == "__main__":
    main()
