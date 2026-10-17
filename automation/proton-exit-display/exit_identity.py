"""Only publish fresh, peer-matched, route-verified exit measurements locally."""
import ipaddress,json
from pathlib import Path
PATH=Path('/opt/daemon/state/phoenix/proton-exit-measurement.json')
def assess(data,peer,online,now):
 result={'status':'unverified','message':'Awaiting a verified public exit measurement'}
 if not online:return {'status':'unavailable','message':'Tunnel is not verified online'}
 try:
  age=now-float(data['observed_at'])
  if not 0<=age<=90:return {'status':'stale','message':'Public exit measurement is stale'}
  if not peer or data.get('peer_identity')!=peer:return {'status':'unverified','message':'Waiting for a measurement of the selected profile'}
  if data.get('route_interface')!='wg4' or data.get('route_verified') is not True or data.get('status')!='verified':return result
  ip=ipaddress.ip_address(data['address'])
  if ip.version!=4 or not ip.is_global:return result
  return {'status':'verified','address':str(ip),'observed_at':data['observed_at'],'message':'Observed public exit; wg4 route verified'}
 except (ValueError,KeyError,TypeError):return result
def read(peer,online,now):
 try:data=json.loads(PATH.read_text())
 except (OSError,ValueError):data={}
 return assess(data,peer,online,now)
