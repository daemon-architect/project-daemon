"""Repair only the manager package projection from its preserved Syscollector source.

Operational repair for the verified Wazuh 4.14.9 schema, not a general upgrade tool.
No index, remote agent database, alert history or collector source is deleted.
"""
import pathlib,subprocess,sqlite3,json,time,shutil,hashlib

def apply():
 def run(*args,timeout=120):return subprocess.check_output(args,stderr=subprocess.PIPE,text=True,timeout=timeout).strip()
 assert run('rpm','-q','--qf','%{VERSION}','wazuh-manager')=='4.14.9'
 root=pathlib.Path('/var/ossec');dbpath=root/'queue/db/000.db';source=root/'queue/syscollector/db/local.db'
 assert run('systemctl','is-active','wazuh-manager')=='active'
 assert run('systemctl','is-active','wazuh-indexer')=='active'
 assert shutil.disk_usage(root).free>2*1024**3
 run(str(root/'bin/wazuh-modulesd'),'-t',timeout=30)
 checkpoint=pathlib.Path('/var/lib/daemon/security-hardening')/('manager-package-resync-'+str(time.time_ns()));checkpoint.mkdir(parents=True,mode=0o700)
 stopped=False;changed=False
 try:
  run('systemctl','stop','wazuh-manager');stopped=True
  assert run('systemctl','show','wazuh-manager','--property=ActiveState','--value')=='inactive'
  with sqlite3.connect('file:'+str(source)+'?mode=ro',uri=True) as src, sqlite3.connect(dbpath) as db:
   assert src.execute('pragma quick_check').fetchone()[0]=='ok'
   assert db.execute('pragma quick_check').fetchone()[0]=='ok'
   original=db.execute('select * from sys_programs').fetchall();assert len(original)>0
   assert set(db.execute('select name,version,architecture,format from sys_programs'))==set(src.execute('select name,version,architecture,format from dbsync_packages')),'Package sources differ; review required'
   assert not db.execute("select name from sqlite_master where type='trigger' and tbl_name='sys_programs'").fetchall()
   tables=[x[0] for x in db.execute("select name from sqlite_master where type='table' and name != 'sys_programs'")]
   before={n:db.execute('select count(*) from "'+n+'"').fetchone()[0] for n in tables}
   with sqlite3.connect(checkpoint/'000-before.db') as backup:db.backup(backup)
   shutil.copy2(source,checkpoint/'collector-before.db')
   db.execute('delete from sys_programs')
   assert db.execute("select count(*) from sync_info where component='syscollector-packages'").fetchone()[0]==1
   db.execute("update sync_info set last_manager_checksum='',last_agent_checksum='' where component='syscollector-packages'")
   db.commit();changed=True
   assert before=={n:db.execute('select count(*) from "'+n+'"').fetchone()[0] for n in tables},'Unrelated table changed'
   assert db.execute('pragma quick_check').fetchone()[0]=='ok'
  run('systemctl','start','wazuh-manager');stopped=False
  assert run('systemctl','is-active','wazuh-manager')=='active'
 except Exception:
  if changed:
   if not stopped:run('systemctl','stop','wazuh-manager');stopped=True
   with sqlite3.connect(dbpath) as db,sqlite3.connect('file:'+str(checkpoint/'000-before.db')+'?mode=ro',uri=True) as backup:
    rows=backup.execute('select * from sys_programs').fetchall();db.execute('delete from sys_programs')
    db.executemany('insert into sys_programs values ('+','.join('?' for _ in rows[0])+')',rows)
    sync=backup.execute("select last_manager_checksum,last_agent_checksum from sync_info where component='syscollector-packages'").fetchone()
    db.execute("update sync_info set last_manager_checksum=?,last_agent_checksum=? where component='syscollector-packages'",sync);db.commit()
  if stopped:run('systemctl','start','wazuh-manager')
  raise
 result={'requested_at':time.time(),'source_packages':len(original),'manager_only_projection_reset':True,'collector_cache_preserved':True,'other_table_counts_unchanged':True,'remote_databases_untouched':True,'indexes_deleted':False,'manager_active':True,'checkpoint':str(checkpoint),'acceptance':'pending_resynchronization'}
 (checkpoint/'receipt.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':print(json.dumps(apply()))
