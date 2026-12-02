"""Conservative URL validation; network-bound crawls require public addresses."""
import ipaddress
import socket
from urllib.parse import urlsplit, urlunsplit, urldefrag, parse_qsl, urlencode

BLOCKED_PORTS={21,22,23,25,53,110,143,445,3306,5432,6379,8080,8000,9000}
def canonicalize(url):
 try:
  url=urldefrag(url.strip())[0]
  p=urlsplit(url)
  if p.scheme.lower() not in ('http','https') or not p.hostname or p.username or p.password: return None
  host=p.hostname.lower().rstrip('.')
  if not host or host in ('localhost','localhost.localdomain') or host.endswith(('.local','.internal','.localhost','.test')): return None
  port=p.port
  if port and (port in BLOCKED_PORTS or port not in (80,443)): return None
  netloc=host if ':' not in host else f'[{host}]'
  if port and not ((p.scheme=='http' and port==80) or (p.scheme=='https' and port==443)): netloc+=f':{port}'
  path=p.path or '/'
  query=urlencode(sorted((k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if not k.lower().startswith('utm_')))
  return urlunsplit((p.scheme.lower(),netloc,path,query,''))
 except (ValueError,TypeError): return None

def safe_url(url):
 url=canonicalize(url)
 if not url: return False
 p=urlsplit(url)
 try:
  answers=socket.getaddrinfo(p.hostname,p.port or (443 if p.scheme=='https' else 80),type=socket.SOCK_STREAM)
  if not answers: return False
  for a in answers:
   ip=ipaddress.ip_address(a[4][0].split('%')[0])
   if not ip.is_global: return False
  return True
 except (socket.gaierror,ValueError,OSError): return False
