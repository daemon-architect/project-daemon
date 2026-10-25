"""Run on Forge as root with the reviewed helper beside this installer.

Does not stop, restart, or trigger replication. Exact source guard prevents
silently overwriting a different revision. Keeps a root-only rollback copy.
"""
import ast
import hashlib
import json
import pathlib
import shutil
import subprocess
import tempfile
import time

WORKER = pathlib.Path('/usr/local/sbin/daemon-caladan-replica')
HELPER = WORKER.with_name('daemon_replica_io.py')
EXPECTED = 'a7e9ec29fd0279aae1b259ac22bd68f32ce71aa54395b9a90852f69dfa8884c9'

def main():
    original = WORKER.read_bytes()
    assert hashlib.sha256(original).hexdigest() == EXPECTED, 'Worker revision changed; inspect before editing'
    assert not HELPER.exists(), 'Existing helper requires explicit review'
    source = original.decode()
    helper = pathlib.Path(__file__).with_name(HELPER.name).read_text()
    compile(helper, str(HELPER), 'exec')
    tree = ast.parse(source)
    digest = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'digest')
    replacements = {
        ast.get_source_segment(source, digest): 'def digest(p):\n    from daemon_replica_io import digest as paced_digest\n    return paced_digest(p, RATE)',
        'RATE = 50 * 1024**2': 'RATE = 20 * 1024**2',
        "'rate_limit_mib_s':50": "'rate_limit_mib_s':20,'verification_rate_limit_mib_s':20",
        "decoder=subprocess.Popen(['zstd','-dc','--',str(sample)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)":
            "limiter=subprocess.Popen(['/usr/bin/python3','/usr/local/sbin/daemon_replica_io.py',str(sample),str(RATE)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)\n            try:\n                decoder=subprocess.Popen(['zstd','-dc'],stdin=limiter.stdout,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)\n            except Exception:\n                limiter.kill();limiter.wait();raise\n            finally:\n                limiter.stdout.close()",
        "stdin=decoder.stdout,capture_output=True,timeout=300)":
            "stdin=decoder.stdout,capture_output=True,timeout=max(300,int(sample.stat().st_size/RATE)+300))",
        'decoder.stdout.close();assert decoder.wait(timeout=15)==0 and result.returncode==0':
            'decoder.stdout.close();assert decoder.wait(timeout=15)==0 and limiter.wait(timeout=15)==0 and result.returncode==0',
        'if decoder.poll() is None:decoder.kill();decoder.wait()':
            'if decoder.poll() is None:decoder.kill();decoder.wait()\n                if limiter.poll() is None:limiter.kill();limiter.wait()',
    }
    for before, after in replacements.items():
        assert source.count(before) == 1, 'Expected code fragment absent or ambiguous'
        source = source.replace(before, after)
    compile(source, str(WORKER), 'exec')
    checkpoint = pathlib.Path('/root/daemon-checkpoints') / ('replica-pacing-' + str(time.time_ns()))
    checkpoint.mkdir(mode=0o700)
    shutil.copy2(WORKER, checkpoint / WORKER.name)
    try:
        HELPER.write_text(helper); HELPER.chmod(0o644)
        with tempfile.TemporaryDirectory(prefix='replica-reader-') as directory:
            sample = pathlib.Path(directory) / 'sample'; payload = b'replica acceptance\n' * 60000
            sample.write_bytes(payload)
            result = subprocess.run(['/usr/bin/python3',str(HELPER),str(sample),str(20*1024**2)],capture_output=True,check=True,timeout=10)
            assert result.stdout == payload, 'Reader changed content'
            # Native compression/decompression pipeline, including the same paced stdin path.
            compressed = sample.with_suffix('.zst')
            subprocess.run(['zstd','-q','-o',str(compressed),str(sample)],check=True,capture_output=True,timeout=10)
            reader = subprocess.Popen(['/usr/bin/python3',str(HELPER),str(compressed),str(20*1024**2)],stdout=subprocess.PIPE)
            try:
                decoded = subprocess.run(['zstd','-dc'],stdin=reader.stdout,capture_output=True,check=True,timeout=10)
                reader.stdout.close(); assert reader.wait(timeout=10)==0 and decoded.stdout==payload
            finally:
                if reader.poll() is None:reader.kill();reader.wait()
        stage = WORKER.with_name(WORKER.name + '.new')
        stage.write_text(source);shutil.copystat(WORKER,stage);stage.replace(WORKER)
    except Exception:
        shutil.copy2(checkpoint / WORKER.name, WORKER);HELPER.unlink(missing_ok=True);raise
    print(json.dumps({'installed':True,'checkpoint':str(checkpoint),'worker_sha256':hashlib.sha256(WORKER.read_bytes()).hexdigest(),'rate_mib_s':20,'reader_roundtrip_passed':True,'zstd_pipeline_passed':True,'active_job_restarted':False,'next_run_verification_pending':True}))

if __name__ == '__main__':main()
