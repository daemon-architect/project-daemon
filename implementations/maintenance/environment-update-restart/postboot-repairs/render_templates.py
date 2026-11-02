#!/usr/bin/python3
"""Render reviewed downloader templates using protected local site values."""
import argparse,ipaddress,json,pathlib,re,stat
def render(source,settings):
 name=settings['download_fqdn']
 if not isinstance(name,str) or not re.fullmatch(r'(?=.{1,253}\Z)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z][A-Za-z0-9-]{0,62}',name):raise ValueError('Invalid service DNS name')
 values={'DOWNLOAD_FQDN':name}
 for key in ['download_address','vpn_gateway','vpn_client_address']:values[key.upper()]=str(ipaddress.IPv4Address(settings[key]))
 for key,value in values.items():source=source.replace('<'+key+'>',value)
 if re.search(r'<[A-Z_]+>',source):raise ValueError('Unresolved template')
 compile(source,'rendered downloader helper','exec');return source
def main():
 a=argparse.ArgumentParser();a.add_argument('--settings',required=True,type=pathlib.Path);a.add_argument('--output',required=True,type=pathlib.Path);v=a.parse_args();st=v.settings.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o077:raise PermissionError('Settings must be a root-owned private regular file')
 settings=json.loads(v.settings.read_text());v.output.mkdir(mode=0o700,parents=True,exist_ok=False)
 for p in pathlib.Path(__file__).parent.glob('*.py.in'):
  target=v.output/p.name.removesuffix('.in');target.write_text(render(p.read_text(),settings));target.chmod(0o600)
 print('Rendered two helpers in the protected output directory; no services were changed')
if __name__=='__main__':main()
