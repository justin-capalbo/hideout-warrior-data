"""Gets the current prices from poe.ninja and writes them to one small file for the Hideout Warrior app.

Run: python3 update.py <folder>
The folder gets prices.json, the file the app downloads, and history.json, the last day of prices.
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


def fetch(league, kind):
    url = f"{API}?{urllib.parse.urlencode({'league': league, 'type': kind})}"
    request = urllib.request.Request(url, headers={"User-Agent": "hideout-warrior-data"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return json.load(answer)


def current_prices(config, now):
    div, volume, rates = {}, {}, None
    for kind in config["types"]:
        page = fetch(config["league"], kind)
        if not page.get("lines"):
            sys.exit(f"poe.ninja has no prices for {kind}")
        if kind == "Currency":
            rates = page["core"]["rates"]
        names = {item["id"]: item["name"] for item in page["items"]}
        for line in page["lines"]:
            name = names.get(line["id"])
            if name and line.get("primaryValue"):
                div[name] = line["primaryValue"]
                volume[name] = round(line.get("volumePrimaryValue") or 0)
        time.sleep(1)
    return {
        "taken": now.strftime(TIME),
        "league": config["league"],
        "exalted_per_div": rates["exalted"],
        "chaos_per_div": rates["chaos"],
        "div": div,
        "volume": {name: v for name, v in volume.items() if v},
    }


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


def main():
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True)
    now = datetime.now(timezone.utc)
    prices = current_prices(json.loads(Path("config.json").read_text()), now)
    past = folder / "history.json"
    history = with_day_ago(prices, json.loads(past.read_text()) if past.exists() else [], now)
    past.write_text(json.dumps(history, ensure_ascii=False, separators=(",", ":")))
    (folder / "prices.json").write_text(json.dumps(prices, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(prices['div'])} prices, {len(prices.get('day_ago', {}))} from a day ago")


main()
