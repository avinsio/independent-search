"""Scrapy crawler with persistent SQLite frontier and explicit seed allowlist.
Run: python -m crawler.spider --seeds https://example.org --limit 20
"""
import argparse
import json
from urllib.parse import urlsplit
from datetime import datetime, timezone
from crawler.safety import canonicalize,safe_url
from crawler.extract import extract
from indexer.db import connect,upsert,now

# Import only when crawling, so API can run without Scrapy.
def run(seeds,db_path,limit,depth,allowed_domains=None):
 import scrapy
 from scrapy.crawler import CrawlerProcess
 db=connect(db_path)
 seeds=[canonicalize(x) for x in seeds]
 seeds=[x for x in seeds if x and safe_url(x)]
 domains=set(allowed_domains or [urlsplit(x).hostname for x in seeds])
 if not seeds: raise ValueError('No safe public seeds')
 for url in seeds: db.execute('INSERT OR IGNORE INTO frontier(url,depth,state,discovered_at) VALUES(?,?,?,?)',(url,0,'pending',now()))
 db.commit()
 class Spider(scrapy.Spider):
  name='independent_search'
  custom_settings={'ROBOTSTXT_OBEY':True,'DOWNLOAD_DELAY':1.5,'AUTOTHROTTLE_ENABLED':True,
   'CONCURRENT_REQUESTS_PER_DOMAIN':1,'RETRY_ENABLED':True,'RETRY_TIMES':3,'REDIRECT_ENABLED':False,
   'DOWNLOAD_TIMEOUT':15,'LOG_LEVEL':'INFO','USER_AGENT':'IndependentSearchResearchBot/0.1 (+https://github.com/; educational, contact repository owner)',
   'HTTPERROR_ALLOW_ALL':True,'COOKIES_ENABLED':False}
  def start_requests(self):
   rows=db.execute("SELECT url,depth FROM frontier WHERE state IN ('pending','retry') ORDER BY depth,discovered_at LIMIT ?",(limit,)).fetchall()
   for row in rows:
    if urlsplit(row['url']).hostname in domains and safe_url(row['url']):
     db.execute("UPDATE frontier SET state='active',last_attempt=? WHERE url=?",(now(),row['url']))
     yield scrapy.Request(row['url'],callback=self.parse,errback=self.failed,meta={'depth_level':row['depth'],'handle_httpstatus_all':True},dont_filter=True)
   db.commit()
  def failed(self,failure):
   url=failure.request.url
   db.execute('INSERT INTO crawl_history(url,status,crawled_at,error) VALUES(?,?,?,?)',(url,None,now(),str(failure.value)[:300]))
   db.execute("UPDATE frontier SET state='retry',retry_count=retry_count+1 WHERE url=?",(url,));db.commit()
  def parse(self,response):
   url=response.url; status=response.status; d=response.meta['depth_level']
   db.execute('INSERT INTO crawl_history(url,status,crawled_at) VALUES(?,?,?)',(url,status,now()))
   if status in (301,302,303,307,308):
    target=canonicalize(response.urljoin(response.headers.get('Location',b'').decode(errors='replace')))
    if target and urlsplit(target).hostname in domains and safe_url(target):
     db.execute('INSERT OR IGNORE INTO frontier(url,depth,state,discovered_at) VALUES(?,?,?,?)',(target,d,'pending',now()))
   if status==200 and 'text/html' in response.headers.get('Content-Type',b'').decode().lower():
    record=extract(response.text,url)
    if record['canonical_url'] and record['body']:
     upsert(db,**record,status=status)
     if d<depth:
      for link in record['links']:
       if urlsplit(link).hostname in domains and safe_url(link):
        db.execute('INSERT OR IGNORE INTO frontier(url,depth,state,discovered_at) VALUES(?,?,?,?)',(link,d+1,'pending',now()))
   db.execute("UPDATE frontier SET state='done' WHERE url=?",(url,));db.commit()
 process=CrawlerProcess();process.crawl(Spider);process.start()
 db.close()

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--seeds',nargs='+',required=True);a.add_argument('--db',default='data/search.db');a.add_argument('--limit',type=int,default=20);a.add_argument('--depth',type=int,default=2);args=a.parse_args()
 run(args.seeds,args.db,args.limit,args.depth)
