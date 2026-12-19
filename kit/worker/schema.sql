-- The activation service's tables. All times are epoch ms.
-- kits.free_used_at and codes.used_at hold the lock. installs is the log.
-- The service stores sha256(code) in hex and never the code.

CREATE TABLE IF NOT EXISTS kits (
  id TEXT PRIMARY KEY, key TEXT NOT NULL, label TEXT NOT NULL,
  created_at INTEGER NOT NULL, free_used_at INTEGER
) STRICT;
CREATE TABLE IF NOT EXISTS codes (
  code_hash TEXT PRIMARY KEY, kit TEXT NOT NULL REFERENCES kits(id),
  created_at INTEGER NOT NULL, used_at INTEGER
) STRICT;
CREATE TABLE IF NOT EXISTS installs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, kit TEXT NOT NULL,
  at INTEGER NOT NULL, how TEXT NOT NULL
) STRICT;
