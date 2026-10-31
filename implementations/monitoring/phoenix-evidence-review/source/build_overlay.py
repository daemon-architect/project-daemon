"""Build a hash-pinned existing-install overlay; does not install or restart anything."""
import argparse,hashlib,json,os,pathlib,subprocess
from patch_review import patch_server,patch_api,patch_script,patch_environment,patch_index,patch_stale_assignments
HERE=pathlib.Path(__file__).resolve().parent

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checks(root):
 env={**os.environ,'PYTHONPATH':str(root/'api'),'PHOENIX_REVIEW_SERVER':str(root/'api/server.py'),'PHOENIX_REVIEW_API':str(root/'web/api.js'),'PHOENIX_REVIEW_SCRIPT':str(root/'web/command.js')}
 for p in root.rglob('*.py'):compile(p.read_text(),str(p),'exec')
 for p in (root/'web').glob('*.js'):
  r=subprocess.run(['node','--input-type=module','--check'],input=p.read_text(),capture_output=True,text=True,timeout=20);assert r.returncode==0,'JavaScript syntax check failed'
 for args in [['python3','-B','-m','unittest','-q','test_evidence_time.py','test_api_contracts.py'],['node','--test','test_ui_helpers.mjs','test_interactions.mjs','test_source_dependencies.mjs','test_bootstrap.mjs']]:
  r=subprocess.run(args,cwd=HERE,env=env,capture_output=True,text=True,timeout=90);assert r.returncode==0,'Candidate contract tests failed'

def build(api,web,out):
 manifest=json.loads((HERE.parent/'overlay-manifest.json').read_text());assert not out.exists(),'Output already exists'
 original={}
 for name,before in manifest['before'].items():
  rel=pathlib.PurePosixPath(name);p=(api if rel.parts[0]=='api' else web)/rel.name
  assert not p.is_symlink(),'Symlink source refused'
  if before is None:assert not p.exists(),'Unexpected existing helper'
  else:assert digest(p)==before,'R69.7 source hash mismatch';original[name]=p.read_text()
 out.mkdir(mode=0o700,parents=True)
 candidate={
 'api/evidence_time.py':(HERE/'evidence_time.py').read_text(),
 'api/server.py':patch_stale_assignments(patch_server(original['api/server.py']),'data',9),
 'api/lab_recovery.py':patch_stale_assignments(original['api/lab_recovery.py'],'value',1),
 'api/alert_details.py':patch_stale_assignments(original['api/alert_details.py'],'lookup',1),
 'web/api.js':patch_api(original['web/api.js'],(HERE/'ui_helpers.js').read_text()),
 'web/command.js':patch_script(original['web/command.js']),
 'web/environment.js':patch_environment(original['web/environment.js']),
 'web/investigation.js':original['web/investigation.js'].replace('api.js?v=environment-20261011','api.js?v=review-R69.8'),
 'web/index.html':patch_index(original['web/index.html'])}
 for name,text in candidate.items():
  p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);p.chmod(0o600);assert digest(p)==manifest['after'][name],'Overlay output differs from reviewed deployment'
 checks(out);print(json.dumps({'state':'built','files':len(candidate),'tests':66,'installed':False}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--api-root',required=True,type=pathlib.Path);p.add_argument('--web-root',required=True,type=pathlib.Path);p.add_argument('--output',required=True,type=pathlib.Path);a=p.parse_args();build(a.api_root.resolve(),a.web_root.resolve(),a.output.resolve())
