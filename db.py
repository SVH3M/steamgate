"""SQLite persistence: settings, solves, XP, streaks, stats."""

import datetime
import json
import os
import sqlite3
import time

DEFAULT_SETTINGS = {
    "weights": {"math": 70, "leetcode": 20, "logic": 10},
    "math_difficulty": "mixed",  # easy | medium | hard | mixed
    "math_categories": ["arithmetic", "algebra", "geometry",
                        "calculus", "linear_algebra"],
    "lc_username": "",
    "lc_difficulty": ["EASY", "MEDIUM"],
    "lc_topics": [],  # empty = any; slugs like "array", "dynamic-programming"
    "apps": [{"name": "Steam",
              "path": r"C:\Program Files (x86)\Steam\steam.exe",
              "exe": "steam.exe"}],
    "theme": "light",
    "run_on_startup": True,
    "exit_grace_seconds": 30,
}


def _data_dir():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "SteamGate")
    os.makedirs(d, exist_ok=True)
    return d


class Database:
    def __init__(self, path=None):
        self.path = path or os.path.join(_data_dir(), "gate.db")
        with self._conn() as c:
            c.execute("CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT)")
            c.execute("""CREATE TABLE IF NOT EXISTS solves (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL, kind TEXT, category TEXT, difficulty TEXT,
                xp INTEGER, seconds REAL, bonus INTEGER DEFAULT 0)""")

    def _conn(self):
        return sqlite3.connect(self.path)

    # ---------------------------------------------------------- settings --
    def settings(self):
        with self._conn() as c:
            row = c.execute("SELECT v FROM kv WHERE k='settings'").fetchone()
        stored = json.loads(row[0]) if row else {}
        merged = dict(DEFAULT_SETTINGS)
        merged.update(stored)
        return merged

    def save_settings(self, s):
        clean = {k: s[k] for k in DEFAULT_SETTINGS if k in s}
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO kv (k, v) VALUES ('settings', ?)",
                      (json.dumps(clean),))
        return self.settings()

    # ------------------------------------------------------------ solves --
    def record_solve(self, kind, category, difficulty, xp, seconds, bonus=False):
        with self._conn() as c:
            c.execute("INSERT INTO solves (ts, kind, category, difficulty, xp, seconds, bonus) "
                      "VALUES (?,?,?,?,?,?,?)",
                      (time.time(), kind, category or "", difficulty or "",
                       int(xp), float(seconds), 1 if bonus else 0))

    # ------------------------------------------------------------- stats --
    def stats(self):
        with self._conn() as c:
            rows = c.execute(
                "SELECT ts, kind, xp, seconds, bonus FROM solves ORDER BY ts").fetchall()

        total_xp = sum(r[2] for r in rows)
        unlocks = [r for r in rows if not r[4]]
        math_solved = sum(1 for r in rows if r[1] == "math")
        lc_solved = sum(1 for r in rows if r[1] == "leetcode")
        logic_solved = sum(1 for r in rows if r[1] == "logic")
        avg_secs = (sum(r[3] for r in rows) / len(rows)) if rows else 0

        days = {datetime.date.fromtimestamp(r[0]) for r in rows}
        today = datetime.date.today()

        # current streak: consecutive days ending today (or yesterday, so an
        # unopened morning doesn't zero it out)
        cur = 0
        d = today if today in days else today - datetime.timedelta(days=1)
        while d in days:
            cur += 1
            d -= datetime.timedelta(days=1)

        longest = 0
        for day in sorted(days):
            if (day - datetime.timedelta(days=1)) not in days:
                run, d2 = 1, day
                while (d2 + datetime.timedelta(days=1)) in days:
                    run += 1
                    d2 += datetime.timedelta(days=1)
                longest = max(longest, run)

        last7 = []
        for i in range(6, -1, -1):
            day = today - datetime.timedelta(days=i)
            count = sum(1 for r in rows
                        if datetime.date.fromtimestamp(r[0]) == day)
            last7.append({"day": day.strftime("%a"), "count": count})

        return {
            "total_xp": total_xp,
            "total_unlocks": len(unlocks),
            "questions_solved": len(rows),
            "math_solved": math_solved,
            "leetcode_solved": lc_solved,
            "logic_solved": logic_solved,
            "avg_solve_seconds": round(avg_secs),
            "current_streak": cur,
            "longest_streak": longest,
            "last7": last7,
        }
