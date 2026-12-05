import json
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import reminders
from local_http import serve

DATA = Path(__file__).with_name("data")
NOW = datetime.fromisoformat("2027-01-01T14:00:00+00:00")


def fixture():
    return json.loads((DATA / "appointments.json").read_text(encoding="utf-8"))


def expected():
    return json.loads((DATA / "expected.json").read_text(encoding="utf-8"))


def run():
    with TemporaryDirectory() as folder:
        db = Path(folder) / "reminders.db"
        reminders.configure(db, fixture())
        reminders.select(db, NOW)
        reminders.dispatch(db, NOW)
        reminders.select(db, NOW)
        repeat = reminders.dispatch(db, NOW)
        states, captured = reminders.snapshot(db)
        return {"states": states, "captured": captured, "quiet_pending": "quiet" not in states, "repeat": repeat}


def workflow_demo(execute):
    with TemporaryDirectory() as folder:
        db = Path(folder) / "reminders.db"
        reminders.configure(db, fixture())

        def handler(method, path, _):
            if method == "POST" and path == "/select":
                return 200, {"selected": reminders.select(db, NOW)}
            if method == "POST" and path == "/deliver":
                return 200, {"attempts": reminders.dispatch(db, NOW)}
            return 404, {}

        with serve(handler, "0.0.0.0", 8716):
            execute()
            execute()
        states, captured = reminders.snapshot(db)
        if states != expected()["states"] or captured != expected()["captured"]:
            raise ValueError("Workflow delivery state differed")
        return {"states": states, "accepted_ids": captured}


if __name__ == "__main__":
    observed = run()
    print(json.dumps(observed, indent=2))
    if observed != expected():
        raise SystemExit("Reminder run did not match the expected dispositions")
