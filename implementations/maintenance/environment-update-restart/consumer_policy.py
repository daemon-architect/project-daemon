"""Local-only consumer selection; never starts a stopped application."""
REQUIRED=('wg-quick@proton-media.service','daemon-proton-policy.service','daemon-proton-guard.service','daemon-usenet-policy.service','daemon-usenet-guard.service')
CLIENTS=('qbittorrent-nox@media-download.service','daemon-sabnzbd.service')
def active_consumers(properties):
 result=[]
 for unit in CLIENTS:
  value=properties(unit)
  if value.get('LoadState')=='not-found':continue
  if value.get('LoadState')!='loaded':raise RuntimeError('Consumer unit cannot be inspected')
  state=value.get('ActiveState')
  if state=='active':result.append(unit)
  elif state!='inactive':raise RuntimeError('Consumer is failed or transitioning')
 return result
