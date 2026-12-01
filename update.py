import os
import json
import math
import datetime
import requests
from pathlib import Path

KEY = os.environ["FOOTBALL_CHARTS_KEY"].strip()
BASE = "https://api.football-charts.com/api/v1"

def get(path):
    r = requests.get(
        BASE + path,
        headers={"Authorization": "Bearer " + KEY},
        timeout=60
    )
    r.raise_for_status()
    return r.json()

def poisson(k, mu):
    return math.exp(-mu) * mu**k / math.factorial(k)

def run():
    leagues = get("/leagues/")["leagues"]
    games = []

    for league in leagues:
        name = league["name"]
        country = league["country"]
        code = league["league"]

        wanted = {
            ("Germany", "Bundesliga"),
            ("Germany", "2. Bundesliga"),
            ("England", "Premier League"),
            ("Spain", "La Liga"),
            ("Spain", "LaLiga"),
            ("Italy", "Serie A"),
            ("France", "Ligue 1"),
            ("Turkey", "Super Lig"),
            ("Turkey", "Süper Lig")
        }

        if (country, name) not in wanted and code not in (
            "germany1", "germany2", "premier",
            "spain1", "italy1", "france1"
        ):
            continue

        data = get(f"/leagues/{code}/fixtures/")

        for m in data["fixtures"]:
            model = m.get("model_predictions") or {}
            dc = model.get("dc_v2") or {}
            h = dc.get("expected_home_goals")
            a = dc.get("expected_away_goals")

            if h is None or a is None:
                continue

            tips = []
            for x in range(11):
                for y in range(11):
                    p = poisson(x, h) * poisson(y, a)
                    tips.append([x, y, p])

            tips.sort(key=lambda t: t[2], reverse=True)

            games.append({
                "league": name,
                "date": m["match_date"],
                "home": m["home_team"],
                "away": m["away_team"],
                "logos": [],
                "tips": tips[:5]
            })

    if not games:
        raise RuntimeError("Keine Prognosen gefunden")

    games.sort(key=lambda g: g["date"])

    data = {
        "demo": False,
        "updated": datetime.datetime.now(
            datetime.timezone.utc
        ).isoformat() + " | Data by football-charts.com",
        "games": games
    }

    tmp = Path("predictions.tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    tmp.replace("predictions.json")
    print(f"{len(games)} Spiele erfolgreich berechnet")

if __name__ == "__main__":
    run()
