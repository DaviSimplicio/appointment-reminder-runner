CREATE TABLE IF NOT EXISTS appointments (
    id TEXT PRIMARY KEY, version INTEGER NOT NULL, starts TEXT NOT NULL, zone TEXT NOT NULL,
    consent INTEGER NOT NULL, canceled INTEGER NOT NULL, mode TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reminders (
    appointment TEXT NOT NULL, version INTEGER NOT NULL, state TEXT NOT NULL, reason TEXT NOT NULL,
    PRIMARY KEY (appointment,version)
);
CREATE TABLE IF NOT EXISTS capture (
    appointment TEXT NOT NULL, version INTEGER NOT NULL, recipient TEXT NOT NULL, PRIMARY KEY (appointment,version)
);
