PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS schema_version(version INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS users(
 id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
 role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user','admin')),
 disabled INTEGER NOT NULL DEFAULT 0 CHECK(disabled IN (0,1)), lang TEXT NOT NULL DEFAULT 'uz' CHECK(lang IN ('uz','ru')), created_ms INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions(
 token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), expires_ms INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS session_user ON sessions(user_id);
CREATE TABLE IF NOT EXISTS subscription_plans(
 code TEXT PRIMARY KEY CHECK(code IN ('trial','basic','pro')), price INTEGER NOT NULL CHECK(price>=0), duration_ms INTEGER NOT NULL CHECK(duration_ms>0)
);
INSERT OR IGNORE INTO subscription_plans VALUES ('trial',0,86400000),('basic',29000,2592000000),('pro',49000,2592000000);
CREATE TABLE IF NOT EXISTS user_subscriptions(
 user_id TEXT PRIMARY KEY REFERENCES users(id), plan TEXT NOT NULL REFERENCES subscription_plans(code),
 started_ms INTEGER NOT NULL, expires_ms INTEGER NOT NULL CHECK(expires_ms>started_ms), state TEXT NOT NULL CHECK(state IN ('active','suspended','cancelled')),
 version INTEGER NOT NULL CHECK(version>0)
);
CREATE TABLE IF NOT EXISTS trial_history(user_id TEXT PRIMARY KEY REFERENCES users(id), activated_ms INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS payments(
 id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), plan TEXT NOT NULL REFERENCES subscription_plans(code) CHECK(plan!='trial'),
 amount INTEGER NOT NULL CHECK(amount>=0), currency TEXT NOT NULL DEFAULT 'UZS' CHECK(currency='UZS'),
 kind TEXT NOT NULL CHECK(kind IN ('purchase','renew','upgrade')), provider TEXT NOT NULL DEFAULT 'manual',
 status TEXT NOT NULL CHECK(status IN ('Pending','Paid','Rejected','Cancelled','Refunded')),
 request_key TEXT NOT NULL, receipt BLOB NOT NULL, receipt_type TEXT NOT NULL, receipt_hash TEXT NOT NULL,
 quoted_version INTEGER NOT NULL, quoted_expiry INTEGER NOT NULL, created_ms INTEGER NOT NULL, decided_ms INTEGER,
 reason TEXT NOT NULL DEFAULT '', UNIQUE(user_id,request_key)
);
CREATE UNIQUE INDEX IF NOT EXISTS pending_user ON payments(user_id) WHERE status='Pending';
CREATE TABLE IF NOT EXISTS subscription_logs(
 id INTEGER PRIMARY KEY, actor_id TEXT REFERENCES users(id), user_id TEXT REFERENCES users(id),
 action TEXT NOT NULL, detail TEXT NOT NULL, created_ms INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS subscription_notifications(
 id INTEGER PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), event_key TEXT NOT NULL,
 kind TEXT NOT NULL, created_ms INTEGER NOT NULL, read_ms INTEGER, telegram_state TEXT NOT NULL DEFAULT 'new',
 UNIQUE(user_id,event_key)
);
CREATE TABLE IF NOT EXISTS telegram_links(user_id TEXT PRIMARY KEY REFERENCES users(id), chat_id TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS telegram_codes(user_id TEXT PRIMARY KEY REFERENCES users(id), code_hash TEXT NOT NULL UNIQUE, expires_ms INTEGER NOT NULL);
INSERT OR IGNORE INTO schema_version VALUES (1);
CREATE TABLE IF NOT EXISTS payment_quotes(
 id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), plan TEXT NOT NULL REFERENCES subscription_plans(code),
 amount INTEGER NOT NULL CHECK(amount>=0), kind TEXT NOT NULL, version INTEGER NOT NULL, expiry INTEGER NOT NULL,
 valid_until INTEGER NOT NULL
);
INSERT OR IGNORE INTO schema_version VALUES(2);
