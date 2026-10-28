#!/usr/bin/python3
import argparse,json,pathlib
p=argparse.ArgumentParser();p.add_argument('role',choices=['forge','ctrl','model']);a=p.parse_args();b=pathlib.Path(__file__).resolve().parent
if a.role=='model':v={'before_sha256':'697d8695074ff2a84d470e06e737f9890c2cc236e61280ec6959a17cdb9bfcc3','module':(b/'hypervisor_backup_view.py').read_text()}
else:v={'module':(b/'config_archive_coverage.py').read_text(),'workers':json.loads((b/'patch-inputs.json').read_text())[a.role]}
print(json.dumps(v))
