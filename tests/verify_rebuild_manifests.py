"""Offline current-manifest consistency; never reads site configuration or executes source."""
import hashlib,json,pathlib,sys
ACTIVE=('implementations/phoenix-clean-install/providers/functional/SOURCE-PROVENANCE.json',)
def check(root,manifests=ACTIVE):
 root=pathlib.Path(root).resolve();errors=[];count=0
 for name in manifests:
  manifest=root/name
  try:
   value=json.loads(manifest.read_text());rows=value['files'];assert isinstance(rows,list) and rows
   destinations=set()
   for row in rows:
    count+=1;source=manifest.parent/row['file'];canonical=root/row['canonical'];wanted=row['sha256'];destination=row['destination']
    if not source.resolve().is_relative_to(root) or not canonical.resolve().is_relative_to(root) or source.is_symlink() or canonical.is_symlink():raise ValueError('Unsafe source reference')
    if destination in destinations:raise ValueError('Duplicate installation target')
    destinations.add(destination)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=wanted:errors.append(name+': stale hash for '+row['file'])
    if source.read_bytes()!=canonical.read_bytes():errors.append(name+': canonical copy differs for '+row['file'])
  except (KeyError,ValueError,TypeError,AssertionError,OSError):errors.append(name+': invalid or missing manifest/source')
 return {'manifests_checked':len(manifests),'source_files_checked':count,'errors':errors}
def main():
 result=check(pathlib.Path(__file__).resolve().parents[1]);print(json.dumps(result));raise SystemExit(bool(result['errors']))
if __name__=='__main__':main()
