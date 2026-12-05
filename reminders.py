import re
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo


class Rejected(Exception):
    pass


def configure(path, appointments):
    with closing(sqlite3.connect(path)) as database, database:
        database.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
        for row in appointments:
            identifier, version, starts, zone, consent, canceled, mode = row
            if (not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", identifier) or version < 1
                    or datetime.fromisoformat(starts).tzinfo is None or consent not in (0, 1) or canceled not in (0, 1)
                    or mode not in ("accept", "reject", "lose_reply")):
                raise ValueError("Invalid appointment")
            ZoneInfo(zone)
            database.execute("INSERT INTO appointments VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(id) DO UPDATE "
                             "SET version=excluded.version, starts=excluded.starts, zone=excluded.zone, "
                             "consent=excluded.consent, canceled=excluded.canceled, mode=excluded.mode "
                             "WHERE excluded.version>appointments.version", row)


def classification(row, now):
    starts, zone, consent, canceled = row
    start = datetime.fromisoformat(starts)
    if canceled or not consent or start <= now:
        return "suppressed", "canceled_or_opted_out_or_past"
    if start - now > timedelta(days=1):
        return None, "not_due"
    if not 8 <= now.astimezone(ZoneInfo(zone)).hour < 20:
        return None, "quiet_hours"
    return "pending", "due"


def select(path, now):
    queued = []
    with closing(sqlite3.connect(path)) as database, database:
        database.execute("BEGIN IMMEDIATE")
        for identifier, version, *row in database.execute(
            "SELECT id,version,starts,zone,consent,canceled FROM appointments ORDER BY id"
        ).fetchall():
            state, reason = classification(row, now)
            if state and database.execute("INSERT OR IGNORE INTO reminders VALUES (?, ?, ?, ?)",
                                          (identifier, version, state, reason)).rowcount:
                queued.append(identifier)
    return queued


def local_mail(path, identifier, version, mode):
    if mode == "reject":
        raise Rejected
    with closing(sqlite3.connect(path)) as database, database:
        database.execute("INSERT OR IGNORE INTO capture VALUES (?, ?, ?)",
                         (identifier, version, f"{identifier}@example.test"))
    if mode == "lose_reply":
        raise TimeoutError


def dispatch(path, now, sender=local_mail):
    with closing(sqlite3.connect(path)) as database:
        pending = database.execute("SELECT appointment,version FROM reminders WHERE state='pending' "
                                   "ORDER BY appointment").fetchall()
        attempts = []
        for identifier, version in pending:
            with database:
                database.execute("BEGIN IMMEDIATE")
                job = database.execute("SELECT version,starts,zone,consent,canceled,mode FROM appointments WHERE id=?",
                                       (identifier,)).fetchone()
                if job is None or job[0] != version:
                    state, reason = "suppressed", "obsolete_revision"
                else:
                    state, reason = classification(job[1:5], now)
                if state is None:
                    continue
                result = "sending" if state == "pending" else state
                claimed = database.execute("UPDATE reminders SET state=?,reason=? WHERE appointment=? "
                                           "AND version=? AND state='pending'", (result, reason, identifier, version))
                if claimed.rowcount != 1 or result != "sending":
                    continue
            try:
                sender(path, identifier, version, job[5])
                result, reason = "sent", "provider_accepted"
            except TimeoutError:
                result, reason = "uncertain", "provider_reply_missing"
            except Rejected:
                result, reason = "failed", "provider_rejected"
            with database:
                database.execute("UPDATE reminders SET state=?,reason=? WHERE appointment=? AND version=?",
                                 (result, reason, identifier, version))
            attempts.append(identifier)
    return attempts


def snapshot(path):
    with closing(sqlite3.connect(path)) as database:
        states = dict(database.execute("SELECT appointment,state FROM reminders ORDER BY appointment,version"))
        captured = [identifier for (identifier,) in database.execute("SELECT appointment FROM capture ORDER BY 1")]
    return states, captured
