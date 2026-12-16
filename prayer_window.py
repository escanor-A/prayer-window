"""Which of today's sessions run into a prayer time.

Prayer times come from the Aladhan API using method 5, the Egyptian General
Authority of Survey calculation, which is the method used in Egypt. You give
it a city and a day, and optionally a timetable CSV with your own sessions.

    python prayer_window.py --city Fayoum
    python prayer_window.py --city Fayoum --timetable example-timetable.csv
    python prayer_window.py --city Cairo --date 2026-12-17 --window 40 --json
"""

import argparse
import csv
import json
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

API = "https://api.aladhan.com/v1/timingsByCity/{day}?city={city}&country=Egypt&method=5"
PRAYERS = ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha")


def fetch_json(url, timeout=30):
    """GET a URL and return the decoded JSON body."""
    request = urllib.request.Request(url, headers={"User-Agent": "prayer-window"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def prayer_times(city, day):
    """Prayer times for a city on a date.

    Returns (times, method name, the date as the API reports it), where times
    is a dict of prayer name to a time object.
    """
    url = API.format(day=day.strftime("%d-%m-%Y"), city=urllib.parse.quote(city))
    data = fetch_json(url)
    timings = data["data"]["timings"]
    times = {name: to_time(timings[name]) for name in PRAYERS}
    return times, data["data"]["meta"]["method"]["name"], data["data"]["date"]["readable"]


def to_time(text):
    """'14:42' or '14:42 (EET)' to a time object."""
    return datetime.strptime(text.strip().split()[0], "%H:%M").time()


def read_timetable(path):
    """Read a timetable CSV with the columns day,start,end,title."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        missing = {"day", "start", "end", "title"} - set(row)
        if missing:
            raise ValueError("timetable row is missing columns: {}".format(", ".join(sorted(missing))))
    return rows


def sessions_for(rows, day):
    """The sessions that fall on this weekday, matched case-insensitively.

    A row with day '*' counts every day.
    """
    weekday = day.strftime("%A").lower()
    return [row for row in rows if row["day"].strip().lower() in (weekday, "*")]


def overlap_minutes(start, end, window_start, window_end):
    """How many minutes two time ranges share. Zero when they do not touch."""
    first = max(start, window_start)
    last = min(end, window_end)
    return max(0, int((last - first).total_seconds() // 60))


def collisions(sessions, times, day, window_minutes):
    """Every session that overlaps a prayer window, with the details.

    A prayer window starts at the prayer time and lasts window_minutes, which
    is the time a person needs to pray. A session that merely ends at the
    prayer time does not collide.
    """
    found = []
    for row in sessions:
        start = datetime.combine(day, to_time(row["start"]))
        end = datetime.combine(day, to_time(row["end"]))
        if end <= start:
            raise ValueError("session {} ends before it starts".format(row["title"]))
        for name, at in times.items():
            window_start = datetime.combine(day, at)
            window_end = window_start + timedelta(minutes=window_minutes)
            shared = overlap_minutes(start, end, window_start, window_end)
            if shared:
                found.append(
                    {
                        "title": row["title"].strip(),
                        "session": "{} {}".format(start.strftime("%H:%M"), end.strftime("%H:%M")),
                        "prayer": name,
                        "prayer_time": at.strftime("%H:%M"),
                        "window": "{} {}".format(window_start.strftime("%H:%M"), window_end.strftime("%H:%M")),
                        "overlap_minutes": shared,
                    }
                )
    found.sort(key=lambda item: item["prayer_time"])
    return found


def main():
    parser = argparse.ArgumentParser(description="Check sessions against prayer times in an Egyptian city.")
    parser.add_argument("--city", default="Fayoum", help="city name as Aladhan knows it (default: Fayoum)")
    parser.add_argument("--date", help="YYYY-MM-DD (default: today)")
    parser.add_argument("--timetable", help="CSV with columns day,start,end,title")
    parser.add_argument("--window", type=int, default=30, metavar="MIN", help="minutes a prayer takes (default: 30)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()

    day = datetime.strptime(args.date, "%Y-%m-%d").date() if args.date else date.today()
    times, method, reported = prayer_times(args.city, day)

    result = {
        "city": args.city,
        "date": reported,
        "method": method,
        "window_minutes": args.window,
        "prayers": {name: at.strftime("%H:%M") for name, at in times.items()},
        "collisions": [],
    }

    if args.timetable:
        rows = read_timetable(args.timetable)
        sessions = sessions_for(rows, day)
        result["sessions_checked"] = len(sessions)
        result["collisions"] = collisions(sessions, times, day, args.window)

    if args.json:
        print(json.dumps(result, indent=2))
        return

    print("{} - {}  ({})".format(args.city, reported, method))
    print()
    for name, at in times.items():
        print("  {:<9}{}".format(name, at.strftime("%H:%M")))

    if not args.timetable:
        print()
        print("Add --timetable example-timetable.csv to check your own sessions.")
        return

    print()
    print("{} session(s) on {} ({} minute prayer window)".format(
        result["sessions_checked"], day.strftime("%A"), args.window))
    if not result["collisions"]:
        print("  none of them overlap a prayer time")
        return
    print()
    width = max(len(item["title"]) for item in result["collisions"]) + 2
    for item in result["collisions"]:
        print("  {:<{w}}{:<12}{} at {}  window {}  overlap {} min".format(
            item["title"], item["session"], item["prayer"], item["prayer_time"],
            item["window"], item["overlap_minutes"], w=width))


if __name__ == "__main__":
    main()
