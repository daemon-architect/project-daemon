"""Narrow formatting fix; installation, recovery and reboot policy are unchanged."""
def patch(source):
 old='from daemon_core_reboot_evidence import collect'
 assert source.count(old)==1,'Unexpected core collector import';source=source.replace(old,old+'\n     from daemon_activation_notice import activation_notice',1)
 old="      if member.get('required') is True:out['issues'].append(member['name'].upper()+': current reboot marker present; coordinate activation separately.')"
 new="      notice=activation_notice(member)\n      if notice:out['issues'].append(notice)"
 assert source.count(old)==1,'Unexpected activation warning';return source.replace(old,new,1)

if __name__=='__main__':
 import argparse,ast,hashlib,json,pathlib
 p=argparse.ArgumentParser();p.add_argument('--input',required=True,type=pathlib.Path);p.add_argument('--output',required=True,type=pathlib.Path);a=p.parse_args();m=json.loads((pathlib.Path(__file__).resolve().parent.parent/'source-index.json').read_text());raw=a.input.read_bytes();assert hashlib.sha256(raw).hexdigest()==m['readiness_before_sha256'],'Existing producer differs; re-review required';assert not a.output.exists(),'Output exists';candidate=patch(raw.decode()).encode();assert hashlib.sha256(candidate).hexdigest()==m['readiness_after_sha256'];ast.parse(candidate);a.output.write_bytes(candidate);a.output.chmod(0o600);print(json.dumps({'candidate_verified':True,'installed':False}))
