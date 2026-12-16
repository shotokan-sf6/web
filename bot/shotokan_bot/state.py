"""The bot's own state in STATE_DIR (a mounted volume, /srv/shotokan/bot/state on the server): bot.sqlite.

One row per question: who asked, where, tokens, cache reads and writes, estimated cost, latency, how it ended. It backs
the per-user daily limit (UTC days; failed calls don't count), the monthly budget and /shotokan usage. Nothing from
SHOTOKAN's data is stored here, only the question text (first 500 characters) and the numbers."""
import datetime
import os
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS questions (
  id INTEGER PRIMARY KEY,
  ts TEXT NOT NULL,              -- UTC ISO time the question arrived
  day TEXT NOT NULL,             -- UTC date, for the daily limit
  month TEXT NOT NULL,           -- UTC YYYY-MM, for the budget
  user_id INTEGER NOT NULL,
  channel_id INTEGER,
  thread_id INTEGER,
  question TEXT,
  status TEXT NOT NULL,          -- pending / ok / refusal / max_tokens / error
  model TEXT,
  input_tokens INTEGER DEFAULT 0,
  output_tokens INTEGER DEFAULT 0,
  cache_read INTEGER DEFAULT 0,
  cache_write INTEGER DEFAULT 0,
  calls INTEGER DEFAULT 0,
  tool_calls INTEGER DEFAULT 0,
  cost_usd REAL DEFAULT 0,
  latency_s REAL,
  stop_reason TEXT
);
CREATE INDEX IF NOT EXISTS questions_user_day ON questions(user_id, day);
CREATE INDEX IF NOT EXISTS questions_month ON questions(month);
"""


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


class State:
    def __init__(self, path, clock=utcnow):
        if path != ":memory:":
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.con = sqlite3.connect(path)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(SCHEMA)
        self.clock = clock

    @classmethod
    def in_dir(cls, state_dir, **kw):
        return cls(os.path.join(state_dir, "bot.sqlite"), **kw)

    def start(self, user_id, channel_id=None, thread_id=None, question=""):
        """Record an arriving question (status pending, so it counts toward the limit at once); returns the row id."""
        now = self.clock()
        cur = self.con.execute(
            "INSERT INTO questions(ts, day, month, user_id, channel_id, thread_id, question, status) VALUES (?,?,?,?,?,?,?,?)",
            (now.isoformat(timespec="seconds"), now.date().isoformat(), now.strftime("%Y-%m"), user_id, channel_id,
             thread_id, (question or "")[:500], "pending"))
        self.con.commit()
        return cur.lastrowid

    def finish(self, row_id, status, tally=None, latency_s=None, stop_reason=None, tool_calls=0):
        t = tally
        self.con.execute(
            "UPDATE questions SET status=?, model=?, input_tokens=?, output_tokens=?, cache_read=?, cache_write=?, calls=?,"
            " tool_calls=?, cost_usd=?, latency_s=?, stop_reason=? WHERE id=?",
            (status, ",".join(t.models) if t else None, t.input_tokens if t else 0, t.output_tokens if t else 0,
             t.cache_read if t else 0, t.cache_write if t else 0, t.calls if t else 0, tool_calls,
             round(t.cost_usd, 6) if t else 0, latency_s, stop_reason, row_id))
        self.con.commit()

    def used_today(self, user_id):
        """Questions this user asked today (UTC) that didn't fail on our side or the API's."""
        day = self.clock().date().isoformat()
        return self.con.execute("SELECT COUNT(*) FROM questions WHERE user_id=? AND day=? AND status != 'error'",
                                (user_id, day)).fetchone()[0]

    def spend(self, period="day"):
        """Totals for today or this month (UTC): questions, users, tokens, estimated cost."""
        now = self.clock()
        col, key = ("day", now.date().isoformat()) if period == "day" else ("month", now.strftime("%Y-%m"))
        r = self.con.execute(
            f"SELECT COUNT(*) n, COUNT(DISTINCT user_id) users, COALESCE(SUM(input_tokens),0) input_tokens,"
            f" COALESCE(SUM(output_tokens),0) output_tokens, COALESCE(SUM(cache_read),0) cache_read,"
            f" COALESCE(SUM(cache_write),0) cache_write, COALESCE(SUM(cost_usd),0) cost_usd,"
            f" SUM(status='error') errors, SUM(status='refusal') refusals, AVG(latency_s) latency_s"
            f" FROM questions WHERE {col}=?", (key,)).fetchone()
        return {"period": key, **{k: r[k] for k in r.keys()}}

    def top_users(self, period="day", limit=5):
        now = self.clock()
        col, key = ("day", now.date().isoformat()) if period == "day" else ("month", now.strftime("%Y-%m"))
        return [dict(r) for r in self.con.execute(
            f"SELECT user_id, COUNT(*) n, COALESCE(SUM(cost_usd),0) cost_usd FROM questions WHERE {col}=?"
            f" GROUP BY user_id ORDER BY cost_usd DESC LIMIT ?", (key, limit))]
