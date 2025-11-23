-- SQLite schema for SmartSpends
BEGIN TRANSACTION;
CREATE TABLE IF NOT EXISTS transactions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  date TEXT,
  merchant TEXT,
  description TEXT,
  amount REAL,
  currency TEXT,
  predicted_category TEXT,
  confidence REAL,
  explain_text TEXT,
  user_corrected_category TEXT,
  created_at TEXT
);

CREATE TABLE IF NOT EXISTS feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  transaction_id INTEGER,
  corrected_category TEXT,
  created_at TEXT
);

COMMIT;
