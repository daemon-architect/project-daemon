"""Configured local service readiness; never relax certificate verification."""
def grafana_health(config_path='/etc/grafana/grafana.ini',root_ca='/etc/daemon/logging-tls/root-ca.crt'):
 import configparser,http.client,ipaddress,json,pathlib,socket,ssl,urllib.parse
 try:
  cfg=configparser.ConfigParser(interpolation=None);cfg.read(config_path);protocol=cfg.get('server','protocol',fallback='http');port=cfg.getint('server','http_port',fallback=3000);address=cfg.get('server','http_addr',fallback='').strip() or '127.0.0.1'
  if address in ['0.0.0.0','::']:address='127.0.0.1'
  ip=ipaddress.ip_address(address);private=ip.is_loopback or ip.version==4 and any(ip in ipaddress.ip_network(n) for n in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'])
  if not private or protocol not in ['http','https'] or not 1<=port<=65535:return False
  root=cfg.get('server','root_url',fallback='');url=urllib.parse.urlsplit(root) if '%' not in root else None;host=url.hostname if url and url.hostname else cfg.get('server','domain',fallback='localhost');prefix=(url.path.rstrip('/') if url else '') if cfg.getboolean('server','serve_from_sub_path',fallback=False) else ''
  if any(x in prefix for x in ['\r','\n','?','#']) or prefix and not prefix.startswith('/'):return False
  connection=socket.create_connection((address,port),timeout=8)
  if protocol=='https':
   cert=ssl._ssl._test_decode_cert(cfg.get('server','cert_file'));names=[name for kind,name in cert.get('subjectAltName',[]) if kind=='DNS' and '*' not in name]
   if host not in names:
    if not names:connection.close();return False
    host=names[0]
   context=ssl.create_default_context(cafile=root_ca if pathlib.Path(root_ca).is_file() else None);connection=context.wrap_socket(connection,server_hostname=host)
  with connection:
   connection.sendall(('GET '+prefix+'/api/health HTTP/1.1\r\nHost: '+host+'\r\nConnection: close\r\n\r\n').encode());response=http.client.HTTPResponse(connection);response.begin();body=json.loads(response.read(65537));return response.status==200 and body.get('database')=='ok' and isinstance(body.get('version'),str) and bool(body['version'])
 except Exception:return False
