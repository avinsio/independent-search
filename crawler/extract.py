from bs4 import BeautifulSoup
from urllib.parse import urljoin
from crawler.safety import canonicalize
import re

def extract(html,url):
 soup=BeautifulSoup(html,'html.parser')
 title=soup.title.get_text(' ',strip=True) if soup.title else ''
 meta=soup.find('meta',attrs={'name':re.compile('^description$',re.I)})
 description=meta.get('content','').strip() if meta else ''
 canonical=soup.find('link',rel=lambda v: bool(v) and 'canonical' in v)
 canon=canonicalize(urljoin(url,canonical.get('href',''))) if canonical else None
 # Only accept same-host canonical links; avoid indexing off-site impersonations.
 from urllib.parse import urlsplit
 if not canon or urlsplit(canon).hostname!=urlsplit(url).hostname: canon=canonicalize(url)
 links=[]
 for a in soup.find_all('a',href=True):
  target=canonicalize(urljoin(url,a['href']))
  if target: links.append(target)
 headings=' '.join(x.get_text(' ',strip=True) for x in soup.select('h1,h2,h3'))
 language=soup.html.get('lang') if soup.html else None
 for el in soup.select('script,style,nav,footer,header,aside,form,noscript,svg'): el.decompose()
 main=soup.find('main') or soup.find('article') or soup.body or soup
 body=re.sub(r'\s+',' ',main.get_text(' ',strip=True)).strip()
 return dict(original_url=url,canonical_url=canon,title=title or url,description=description,headings=headings,body=body,language=language,links=links)
