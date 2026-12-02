import time,statistics,os
from indexer.db import connect
from ranking.search import search
DB=os.getenv('SEARCH_DB','data/search.db')
with connect(DB,readonly=True) as db:
 samples=['machine learning','inverted index','search ranking','pasta']
 times=[]
 for q in samples:
  t=time.perf_counter();r=search(db,q);times.append((time.perf_counter()-t)*1000)
  print(q,'=>',r['total'],'hits; first:',r['results'][0]['title'] if r['results'] else '-')
 print('Mean latency ms:',round(statistics.mean(times),3),'p95 ms:',round(sorted(times)[-1],3))
 print('Index bytes:',os.path.getsize(DB))
