#!/usr/bin/python3
"""Generate/check the immutable helper from the reviewed isolated probe."""
import argparse,hashlib,pathlib

def main():
 p=argparse.ArgumentParser();p.add_argument('--probe',type=pathlib.Path,required=True);p.add_argument('--target',type=pathlib.Path,default=pathlib.Path(__file__).with_name('controller_identity_recovery.py'));p.add_argument('--check',action='store_true');a=p.parse_args();source=a.probe.read_text();template=pathlib.Path(__file__).with_name('controller_identity_recovery.py.in').read_text();assert template.count('PROBE_SOURCE_LITERAL')==1;value='# Probe source SHA-256: '+hashlib.sha256(source.encode()).hexdigest()+'\n'+template.replace('PROBE_SOURCE_LITERAL',repr(source));compile(value,str(a.target),'exec')
 if a.check:assert a.target.read_text()==value,'Generated helper drift'
 else:a.target.write_text(value)
 print('Native identity helper matches the reviewed probe.')
if __name__=='__main__':main()
