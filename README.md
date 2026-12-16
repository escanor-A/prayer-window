# prayer-window

Which of today's sessions run into a prayer time, for a city in Egypt.

```bash
python prayer_window.py --city Fayoum --timetable example-timetable.csv
```

```
Fayoum - 16 Dec 2026  (Egyptian General Authority of Survey)

  Fajr     05:12
  Dhuhr    11:52
  Asr      14:42
  Maghrib  17:01
  Isha     18:23

3 session(s) on Wednesday (30 minute prayer window)

  Routing lab               11:00 12:30 Dhuhr at 11:52  window 11:52 12:22  overlap 30 min
  Communication Technology  14:00 15:30 Asr at 14:42  window 14:42 15:12  overlap 30 min
```

## The problem

A lecture or a lab does not care about the prayer time, but the person sitting in it does. In Egypt the times move every few days, a class can sit exactly across one, and the question is concrete: how long do I have, and which sessions do I need to plan around this week?

Prayer apps answer "what time is Asr". This answers the other half: which of my sessions collide with it, and by how many minutes.

## What it does

- Fetches the prayer times for a city and a date from the Aladhan API, using **method 5, the Egyptian General Authority of Survey** calculation, which is the method used in Egypt.
- Reads a timetable CSV of your own sessions (`day,start,end,title`).
- Treats each prayer as a window that starts at the prayer time and lasts `--window` minutes (default 30, the time a person needs to pray).
- Reports every session that overlaps a window, with the prayer, the window, and the overlap in minutes. A session that merely ends at the prayer time does not collide.

## Data source

[Aladhan prayer times API](https://aladhan.com/prayer-times-api), endpoint `/v1/timingsByCity/{DD-MM-YYYY}?city=...&country=Egypt&method=5`. Free, no key, no account. The city name is passed through as you type it, and the API returns the date and calculation method it used, both of which the program prints, so you can see what you got instead of trusting it.

If the API is unreachable the program stops with the HTTP error. It never falls back to a stored time.

## Your timetable

`example-timetable.csv` is a sample, not anyone's real schedule. Copy it and replace the rows:

```csv
day,start,end,title
Wednesday,09:00,10:30,Advanced Networks lecture
Wednesday,14:00,15:30,Communication Technology
Saturday,19:00,21:00,University English
```

- `day` is the English weekday name, matched case-insensitively. `*` means every day.
- `start` and `end` are 24-hour `HH:MM`.
- A row that ends before it starts is rejected rather than silently skipped.

## Options

```bash
python prayer_window.py --city Cairo --date 2026-12-17
python prayer_window.py --city Mansoura --window 40
python prayer_window.py --city Fayoum --timetable my-week.csv --json
```

`--json` prints the same information as data, for use from another program.

## Limits

- The window length is your assumption about how long praying takes, not a fact. Change it with `--window`.
- Times come from a calculation, not from a mosque's announcement. Egypt's method is used, but a local mosque can differ by a few minutes.
- It checks overlap only. It does not know whether a session is optional, or whether you can step out for ten minutes.

## Tests

```bash
python -m unittest -v test_prayer_window
```

The tests cover time parsing, the overlap maths (including a session that ends exactly at the prayer time), a backwards session, and weekday matching. They need no network.

## Layout

```
prayer_window.py        fetch the times, read the timetable, report collisions
test_prayer_window.py   unit tests for the time maths
example-timetable.csv   a sample timetable to copy
```

## Licence

MIT.
