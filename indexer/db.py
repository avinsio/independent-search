"""SQLite FTS5 schema and indexing operations."""
import hashlib
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS documents (
 id INTEGER PRIMARY KEY, original_url TEXT NOT NULL, canonical_url TEXT NOT NULL UNIQUE,
 title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', headings TEXT NOT NULL DEFAULT '',
 body TEXT NOT NULL, language TEXT, content_hash TEXT NOT NULL,
 crawled_at TEXT NOT NULL, indexed_at TEXT NOT NULL, status INTEGER NOT NULL DEFAULT 200
);
CREATE INDEX IF NOT EXISTS idx_documents_hash ON documents(content_hash);
CREATE TABLE IF NOT EXISTS frontier (
 url TEXT PRIMARY KEY, depth INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'pending',
 discovered_at TEXT NOT NULL, last_attempt TEXT, retry_count INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_frontier_state ON frontier(state, depth, discovered_at);
CREATE TABLE IF NOT EXISTS crawl_history (
 id INTEGER PRIMARY KEY, url TEXT NOT NULL, status INTEGER, crawled_at TEXT NOT NULL, error TEXT
);
CREATE TABLE IF NOT EXISTS outgoing_links (
 source_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
 target_url TEXT NOT NULL, PRIMARY KEY(source_id,target_url)
);
CREATE TABLE IF NOT EXISTS indexing_metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS search_statistics (id INTEGER PRIMARY KEY, query_hash TEXT NOT NULL, result_count INTEGER NOT NULL, latency_ms REAL NOT NULL, searched_at TEXT NOT NULL);
CREATE VIRTUAL TABLE IF NOT EXISTS document_fts USING fts5(title, headings, description, body, content='documents', content_rowid='id', tokenize='unicode61 remove_diacritics 2');
CREATE VIRTUAL TABLE IF NOT EXISTS document_vocab USING fts5vocab(document_fts, row);
CREATE TRIGGER IF NOT EXISTS doc_ai AFTER INSERT ON documents BEGIN
 INSERT INTO document_fts(rowid,title,headings,description,body) VALUES(new.id,new.title,new.headings,new.description,new.body);
END;
CREATE TRIGGER IF NOT EXISTS doc_ad AFTER DELETE ON documents BEGIN
 INSERT INTO document_fts(document_fts,rowid,title,headings,description,body) VALUES('delete',old.id,old.title,old.headings,old.description,old.body);
END;
CREATE TRIGGER IF NOT EXISTS doc_au AFTER UPDATE ON documents BEGIN
 INSERT INTO document_fts(document_fts,rowid,title,headings,description,body) VALUES('delete',old.id,old.title,old.headings,old.description,old.body);
 INSERT INTO document_fts(rowid,title,headings,description,body) VALUES(new.id,new.title,new.headings,new.description,new.body);
END;
"""
def connect(path='data/search.db', readonly=False):
 path=str(path)
 if not readonly: Path(path).parent.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(f'file:{Path(path).resolve()}?mode=ro' if readonly else path, uri=readonly, timeout=10, check_same_thread=False)
 db.row_factory=sqlite3.Row
 db.execute('PRAGMA foreign_keys=ON')
 if not readonly: db.executescript(SCHEMA)
 return db

def now(): return datetime.now(timezone.utc).isoformat()

def upsert(db, *, original_url, canonical_url, title, body, description='', headings='', language=None, links=(), status=200, crawled_at=None):
 if not body.strip(): return None
 h=hashlib.sha256(body.strip().encode()).hexdigest()
 existing=db.execute('SELECT id,canonical_url FROM documents WHERE content_hash=? AND canonical_url!=?',(h,canonical_url)).fetchone()
 if existing: return None
 timestamp=now()
 db.execute("""INSERT INTO documents(original_url,canonical_url,title,description,headings,body,language,content_hash,crawled_at,indexed_at,status)
 VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(canonical_url) DO UPDATE SET
 original_url=excluded.original_url,title=excluded.title,description=excluded.description,headings=excluded.headings,
 body=excluded.body,language=excluded.language,content_hash=excluded.content_hash,crawled_at=excluded.crawled_at,
 indexed_at=excluded.indexed_at,status=excluded.status""",
 (original_url,canonical_url,title,description,headings,body,language,h,crawled_at or timestamp,timestamp,status))
 id=db.execute('SELECT id FROM documents WHERE canonical_url=?',(canonical_url,)).fetchone()['id']
 db.execute('DELETE FROM outgoing_links WHERE source_id=?',(id,))
 db.executemany('INSERT OR IGNORE INTO outgoing_links(source_id,target_url) VALUES(?,?)',[(id,x) for x in set(links)])
 db.commit()
 return id

def rebuild(db):
 db.execute("INSERT INTO document_fts(document_fts) VALUES('rebuild')")
 db.commit()

def delete(db,url):
 db.execute('DELETE FROM documents WHERE canonical_url=?',(url,));db.commit()
