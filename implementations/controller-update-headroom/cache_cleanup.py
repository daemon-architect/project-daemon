import pathlib,json,subprocess,os,shutil,time
p=pathlib.Path('/.cache/grype/db');active=pathlib.Path('/opt/daemon/security-review/seerr-v3/db/6/vulnerability.db');assert active.is_file() and active.stat().st_size>3_000_000_000
assert subprocess.run(['pgrep','-x','grype'],capture_output=True).returncode==1
assert p.resolve()==p and not p.is_symlink();assert {str(x.relative_to(p)) for x in p.rglob('*') if x.is_file()}=={'6/import.json','6/last_update_check','6/vulnerability.db'}
assert (p/'6/vulnerability.db').stat().st_size==3211538432
b=pathlib.Path('/var/lib/daemon/security-hardening/legacy-grype-cache');b.mkdir(parents=True,exist_ok=True,mode=0o700);shutil.copy2(p/'6/import.json',b/'import.json');shutil.copy2(p/'6/last_update_check',b/'last_update_check')
before=shutil.disk_usage('/').free;ast=active.stat()
# Only a reproducible vendor database cache; no findings, logs, reports or active cache.
shutil.rmtree(p)
assert active.stat().st_ino==ast.st_ino and active.stat().st_size==ast.st_size
out={'cache_removed':'legacy default Grype vendor database','free_before':before,'free_after':shutil.disk_usage('/').free,'active_database_preserved':True,'logs_deleted':False,'reports_deleted':False,'observed_at':time.time()};assert out['free_after']>6*1024**3
(b/'receipt.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
