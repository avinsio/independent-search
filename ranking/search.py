"""SQLite FTS5 BM25 uses negative values: smaller means more relevant."""
import re
import html
import time
from indexer.db import now

TOKEN=re.compile(r'[^\W_]+',re.UNICODE)
def tokens(q): return [t.lower() for t in TOKEN.findall(q)][:12]
def snippet(body,terms,width=190):
 pos=min((m.start() for t in terms for m in [re.search(re.escape(t),body,re.I)] if m),default=0)
 start=max(0,pos-55);end=min(len(body),start+width)
 raw=('…' if start else '')+body[start:end]+('…' if end<len(body) else '')
 # Return plain text only; frontend performs safe text highlighting.
 return raw

def search(db,q,page=1,page_size=10):
 terms=tokens(q)
 if not terms: return {'query':q,'total':0,'results':[],'page':page,'page_size':page_size}
 expression=' OR '.join('"'+t.replace('"','')+'"' for t in terms)
 count=db.execute('SELECT count(*) FROM document_fts WHERE document_fts MATCH ?',(expression,)).fetchone()[0]
 # Weighted BM25: title 5, headings 3, description 2, body 1.
 rows=db.execute("""SELECT d.*,bm25(document_fts,5.0,3.0,2.0,1.0) AS bm
 FROM document_fts JOIN documents d ON d.id=document_fts.rowid
 WHERE document_fts MATCH ? ORDER BY bm LIMIT ? OFFSET ?""",(expression,min(page_size,50), (page-1)*page_size)).fetchall()
 results=[]
 for r in rows:
  title=r['title'].lower(); headings=r['headings'].lower(); body=r['body']
  # Small deterministic additive boosts on top of FTS5 BM25 ordering.
  exact=1 if q.lower() in title else 0
  matches=sum(t in title for t in terms)
  head_matches=sum(t in headings for t in terms)
  score=-float(r['bm']) + 0.25*exact + 0.08*matches + 0.03*head_matches
  results.append({'title':r['title'],'url':r['canonical_url'],'description':r['description'],
   'snippet':snippet(body,terms),'score':round(score,5),'crawled_at':r['crawled_at']})
 results.sort(key=lambda x:(-x['score'],x['url']))
 return {'query':q,'total':count,'results':results,'page':page,'page_size':page_size}

def suggest(db,q,limit=8):
 prefix=tokens(q)
 if not prefix: return []
 # FTS5 vocabulary is an actual indexed term vocabulary, not fabricated suggestions.
 return [r[0] for r in db.execute('SELECT term FROM document_vocab WHERE term LIKE ? ORDER BY doc DESC LIMIT ?', (prefix[-1]+'%',limit)).fetchall()]
