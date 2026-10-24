"""Preserve the deployed observer and insert only the runtime evidence hook."""
ANCHOR='  # Public vendor/advisory metadata only. Cached to avoid poll-time downloads.'
BLOCK="  # Runtime activation is independent of installed-package version and reboot markers.\n  try:\n   import sys\n   sys.path.insert(0,'/usr/local/libexec')\n   import daemon_library_observer\n   activation=daemon_library_observer.observe(remote,cfg['forge_address'])\n   out['library_activation']=activation\n   out['issues'].extend(daemon_library_observer.notices(activation,time.time()))\n  except Exception:\n   out['issues'].append('Runtime library activation observation unavailable; no clean result inferred.')\n"
def patch(source):
    assert source.count(ANCHOR)==1
    assert "daemon_library_observer.observe" not in source, "Runtime observer already present; review upgrade separately"
    changed=source.replace(ANCHOR,BLOCK+ANCHOR)
    compile(changed,"daemon-internet-update-control","exec")
    assert changed.replace(BLOCK, "")==source
    return changed
