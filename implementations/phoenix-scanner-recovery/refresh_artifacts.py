"""Refresh approved image SBOMs outside the LAN-only scan worker; never run images."""
import json,subprocess,pathlib,time,os,hashlib
BASE=pathlib.Path('/opt/daemon/phoenix-tools');ROOT=pathlib.Path('/var/lib/phoenix-tools');out={'started_at':time.time(),'state':'running','images':[]}
status=BASE/'artifact-refresh.json'
def save():
 p=status.with_suffix('.tmp');p.write_text(json.dumps(out));p.chmod(0o644);p.replace(status)
save()
try:
 for a in json.loads((BASE/'artifacts.json').read_text()):
  if a['type']!='sbom':continue
  ref=a['image_reference'];assert ref.startswith('registry.community.greenbone.net/community/') and '@sha256:' in ref
  tmp=ROOT/'scratch'/(a['id']+'.sbom.json')
  args=['runuser','-u','phoenix-scanner','--','env','HOME='+str(ROOT/'engine-home'),str(BASE/'engines/trivy'),'--cache-dir',str(ROOT/'trivy-cache'),'image','--image-src','remote','--scanners','vuln','--skip-db-update','--skip-java-db-update','--offline-scan','--timeout','5m','--format','cyclonedx','--output',str(tmp),ref]
  result=subprocess.run(args,capture_output=True,timeout=330);assert result.returncode==0,'Approved image SBOM refresh failed'
  assert 0<tmp.stat().st_size<16*1024*1024;data=tmp.read_bytes();v=json.loads(data);assert v.get('bomFormat')=='CycloneDX'
  target=pathlib.Path(a['reference']);assert target.parent==BASE/'artifacts';target.parent.mkdir(exist_ok=True);target.write_bytes(data);target.chmod(0o644);tmp.unlink();out['images'].append({'id':a['id'],'sha256':hashlib.sha256(data).hexdigest(),'components':len(v.get('components',[])),'observed_at':time.time()});save()
 out.update(state='healthy',completed_at=time.time());save()
except Exception as e:out.update(state='failed',error=type(e).__name__,completed_at=time.time());save();raise
