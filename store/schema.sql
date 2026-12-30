-- The whole database. No passwords, no email addresses, no visitor addresses.
CREATE TABLE IF NOT EXISTS views (          -- one number for each app and day
  app TEXT NOT NULL, day TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (app, day)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS sessions (       -- signed-in developers, for 7 days
  token TEXT PRIMARY KEY,                   -- only the SHA-256 of the cookie
  github_id INTEGER NOT NULL, login TEXT NOT NULL, expires INTEGER NOT NULL
) WITHOUT ROWID;
