#!/usr/bin/python3
import pathlib,json
b=pathlib.Path(__file__).resolve().parent
print(json.dumps({n:(b/n).read_text() for n in ['daemon_vendor_source.py','daemon_system_ownership.py']}))
