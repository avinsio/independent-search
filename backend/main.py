import os
import time
import hashlib
from contextlib import asynccontextmanager
from fastapi import FastAPI,Query,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from indexer.db import connect,now
from ranking.search import search,suggest
DB=os.environ.get('SEARCH_DB','data/search.db')
@asynccontextmanager
async def lifespan(app):
 db=connect(DB);db.close()
 yield
app=FastAPI(title='Independent Search API',version='0.1.0',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=os.environ.get('CORS_ORIGINS','http://localhost:3000').split(','),allow_methods=['GET'],allow_headers=['*'])
@app.get('/health')
def health():
 try:
  db=connect(DB,readonly=True);db.execute('SELECT 1').fetchone();db.close();return {'status':'ok'}
 except Exception: raise HTTPException(503,'index unavailable')
@app.get('/stats')
def stats():
 db=connect(DB,readonly=True)
 try:
  n=db.execute('SELECT count(*) FROM documents').fetchone()[0]
  last=db.execute('SELECT max(crawled_at) FROM documents').fetchone()[0]
  return {'documents':n,'last_crawl':last}
 finally: db.close()
@app.get('/search')
def query(q:str=Query(min_length=1,max_length=200),page:int=Query(default=1,ge=1,le=1000),page_size:int=Query(default=10,ge=1,le=50)):
 started=time.perf_counter();db=connect(DB,readonly=True)
 try: result=search(db,q,page,page_size)
 finally: db.close()
 result['latency_ms']=round((time.perf_counter()-started)*1000,2)
 return result
@app.get('/suggest')
def suggestions(q:str=Query(min_length=1,max_length=80)):
 db=connect(DB,readonly=True)
 try: return {'suggestions':suggest(db,q)}
 finally: db.close()
