"""Gets the current prices from poe.ninja and writes them to one small file for the Hideout Warrior app.

Run: python3 update.py <folder>
The folder gets prices.json, the file the app downloads, and history.json, the last day of prices.
It also gets market.json for the market dashboard: the last runs with every line, its id and 7 day change.
If anything looks wrong, the script stops before it writes, so the last good file stays up.
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://poe.ninja/poe2/api/economy/exchange/current/overview"
TIME = "%Y-%m-%dT%H:%M:%SZ"
DAY = timedelta(hours=24)
RUNS_KEPT = 6


def fetch(league, kind):
    url = f"{API}?{urllib.parse.urlencode({'league': league, 'type': kind})}"
    request = urllib.request.Request(url, headers={"User-Agent": "hideout-warrior-data"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return json.load(answer)


def current_prices(config, now):
    """Returns the prices for the app, and the same answers in the dashboard's shape."""
    div, volume, items, rates = {}, {}, {}, None
    for kind in config["types"]:
        page = fetch(config["league"], kind)
        if not page.get("lines"):
            sys.exit(f"poe.ninja has no prices for {kind}")
        if kind == "Currency":
            rates = page["core"]["rates"]
        names = {item["id"]: item["name"] for item in page["items"]}
        for line in page["lines"]:
            name = names.get(line["id"])
            change = (line.get("sparkline") or {}).get("totalChange")
            items[f"{kind}:{line['id']}"] = [
                kind, name or line["id"], line["primaryValue"], line.get("volumePrimaryValue") or 0, change,
            ]
            if name and line.get("primaryValue"):
                div[name] = line["primaryValue"]
                volume[name] = round(line.get("volumePrimaryValue") or 0)
        time.sleep(1)
    run = {"taken": now.strftime(TIME), "exalted_per_div": rates["exalted"], "chaos_per_div": rates["chaos"]}
    prices = {
        **run,
        "league": config["league"],
        "div": div,
        "volume": {name: v for name, v in volume.items() if v},
    }
    return prices, {**run, "items": items}


def with_day_ago(prices, history, now):
    """Adds the prices from about 24 hours ago, if there are any, and this run to the history."""
    age = lambda entry: now - datetime.strptime(entry["taken"], TIME).replace(tzinfo=timezone.utc)
    history = [e for e in history if e["league"] == prices["league"] and age(e) < DAY + timedelta(hours=2)]
    if history:
        nearest = min(history, key=lambda e: abs(age(e) - DAY))
        if abs(age(nearest) - DAY) < timedelta(hours=2):
            prices["day_ago"] = nearest["div"]
    history.append({key: prices[key] for key in ("taken", "league", "div")})
    return history


def read(path, otherwise):
    return json.loads(path.read_text()) if path.exists() else otherwise


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))


def main():
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True)
    now = datetime.now(timezone.utc)
    config = read(Path("config.json"), None)
    prices, run = current_prices(config, now)

    history = with_day_ago(prices, read(folder / "history.json", []), now)
    market = read(folder / "market.json", {})
    # A new league starts with an empty list.
    runs = market.get("runs", []) if market.get("league") == config["league"] else []

    write(folder / "history.json", history)
    write(folder / "market.json", {"league": config["league"], "runs": [*runs, run][-RUNS_KEPT:]})
    write(folder / "prices.json", prices)
    print(f"{len(prices['div'])} prices, {len(prices.get('day_ago', {}))} from a day ago")


main()
