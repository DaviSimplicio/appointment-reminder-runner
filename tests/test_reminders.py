from datetime import timedelta

import reminders
from demo import NOW, expected, fixture, run


def test_known_dispositions_and_ambiguous_acceptance():
    assert run() == expected()


def test_quiet_reminder_becomes_due_in_its_local_morning(tmp_path):
    db = tmp_path / "reminders.db"
    reminders.configure(db, fixture())
    assert "quiet" not in reminders.select(db, NOW)
    assert "quiet" in reminders.select(db, NOW + timedelta(hours=4))


def test_rescheduling_invalidates_a_claim_from_the_old_version(tmp_path):
    db = tmp_path / "reminders.db"
    row = fixture()[0]
    reminders.configure(db, [row])
    assert reminders.select(db, NOW) == ["normal"]
    row[1] = 2
    row[2] = "2027-01-04T08:00:00+00:00"
    reminders.configure(db, [row])
    assert reminders.dispatch(db, NOW) == []
    assert reminders.snapshot(db) == ({"normal": "suppressed"}, [])
