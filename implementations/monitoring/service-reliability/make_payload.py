#!/usr/bin/python3
import argparse,json,pathlib,sys
p=argparse.ArgumentParser();p.add_argument('role',choices=['plex','argus','bridge']);p.add_argument('--rendered-bridge');p.add_argument('--before-sha256');a=p.parse_args();b=pathlib.Path(__file__).resolve().parent;read=lambda n:(b/n).read_text()
if a.role=='plex':v={'worker':read('plex-media-watch.py'),'module':read('watch_state.py'),'calendar':read('watch-calendar.conf')}
elif a.role=='argus':v={'worker':read('argus-normalizer.py'),'module':read('argus_paging.py'),'calendar':read('normalizer-calendar.conf')}
else:
 if not a.rendered_bridge or not a.before_sha256:p.error('Bridge needs a reviewed local render and pre-change source SHA-256')
 source=pathlib.Path(a.rendered_bridge).read_text()
 if '<ARGUS_ADDRESS>' in source:p.error('Unrendered address placeholder')
 v={'source':source,'before_sha256':a.before_sha256}
json.dump(v,sys.stdout)
