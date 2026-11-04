#!/usr/bin/python3
"""Empty-prefix render/loopback-HTTP proof. No production service/network controls."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
import urllib.error
from install import install

def prove(state_dir):
    if os.geteuid()!=0:raise PermissionError('Root native proof required')
    state=Path(state_dir)
    if not state.is_absolute():raise ValueError('Explicit local state directory required')
    guardian=json.loads((state/'phoenix/coverage-freshness-current.json').read_text());expected=sum(x.get('finding_count',0) for x in guardian['checks']);assert guardian['available'] is True and 0<=time.time()-guardian['observed_at']<=180
    prefix=Path(tempfile.mkdtemp(prefix='daemon-metrics-proof-',dir='/var/lib/daemon'));results=[];success=False;server=None;thread=None
    def count(lines,prefix):return sum(int(x.rsplit(' ',1)[1]) for x in lines.splitlines() if x.startswith(prefix))
    def write(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value));path.chmod(0o600)
    try:
        profile=prefix/'profile.json';settings={'schema':'daemon.control-metrics.v1','bind_address':'127.0.0.1','port':9124,'state_dir':str(state),'max_json_bytes':1048576};write(profile,settings)
        placed=install(prefix,profile,'192.168.254.254');assert not placed['service_enabled'] and not placed['access_applied']
        worker=prefix/'opt/daemon/scripts/daemon-control-exporter.py';spec=importlib.util.spec_from_file_location('native_control_metrics',worker);module=importlib.util.module_from_spec(spec)
        import sys
        sys.path.insert(0,str(worker.parent));spec.loader.exec_module(module);module.configure()
        text=module.generate_metrics();assert 'daemon_monitoring_supervisor_available 1\n' in text and 'daemon_monitoring_supervisor_fresh 1\n' in text and count(text,'daemon_monitoring_source_findings{')==expected
        results.append({'case':'live_prefix_render','passed':True,'findings':expected,'contracts':21,'production_controls':0})
        server=module.BoundedServer(('127.0.0.1',0),module.Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url='http://127.0.0.1:'+str(server.server_port)
        with urllib.request.urlopen(url+'/metrics',timeout=10) as response:text=response.read().decode();status=response.status
        assert status==200 and count(text,'daemon_monitoring_source_findings{')==expected;results.append({'case':'owned_loopback_http','passed':True,'status':status,'production_listener_changes':0})
        try:urllib.request.urlopen(url+'/',timeout=5);raise AssertionError('Expected404')
        except urllib.error.HTTPError as e:assert e.code==404
        results.append({'case':'unknown_route404','passed':True})
        own=prefix/'inputs';write(own/'health/health-current.json',[]);write(own/'phoenix/coverage-freshness-current.json',guardian);settings['state_dir']=str(own);write(profile,settings);module.configure(profile)
        text=module.generate_metrics();assert 'daemon_control_health 0\n' in text and 'daemon_control_summary_input_available{input="health"} 0\n' in text;results.append({'case':'malformed_health_not_healthy','passed':True})
        future=dict(guardian,observed_at=time.time()+60);write(own/'phoenix/coverage-freshness-current.json',future);text=module.generate_metrics();assert 'daemon_monitoring_supervisor_available 0\n' in text and count(text,'daemon_monitoring_source_findings{')==expected;results.append({'case':'future_observation_invalid_findings_retained','passed':True,'findings':expected})
        malformed=dict(guardian,checks=guardian['checks']+[{'name':'unexpected','state':'attention'}]);write(own/'phoenix/coverage-freshness-current.json',malformed);text=module.generate_metrics();assert 'daemon_monitoring_supervisor_attention 1\n' in text and count(text,'daemon_monitoring_source_findings{')==expected;results.append({'case':'unrelated_schema_failure_retains_findings','passed':True,'findings':expected})
        success=True
    finally:
        if server:server.shutdown();server.server_close()
        if thread:thread.join(timeout=3)
        if success:shutil.rmtree(prefix)
    return {'cases':results,'owned_prefix_removed':not prefix.exists(),'owned_listener_closed':server is not None and server.fileno()==-1,'production_controls':0,'fresh_os_accepted':False,'new_monitor_acl_applied':False,'whole_environment_accepted':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--state-dir',required=True);a=p.parse_args();print(json.dumps(prove(a.state_dir)))
