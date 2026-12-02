"""Offline, reproducible index verification using supplied HTML snapshots."""
import json
from pathlib import Path
from crawler.extract import extract
from indexer.db import connect,upsert,rebuild

def load(db_path='data/search.db'):
 db=connect(db_path)
 records=json.loads((Path(__file__).resolve().parents[1]/'fixtures/pages.json').read_text())
 for item in records:
  data=extract(item['html'],item['url'])
  upsert(db,**data)
 rebuild(db)
 print(f'Indexed {db.execute("SELECT count(*) FROM documents").fetchone()[0]} fixture documents')
 db.close()
if __name__=='__main__':load()
