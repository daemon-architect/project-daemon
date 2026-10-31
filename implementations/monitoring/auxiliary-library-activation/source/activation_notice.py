"""Describe the actual activation cause without inventing a reboot marker."""
import re

def activation_notice(member):
 name=member.get('name','')
 if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',name):name='CORE'
 name=name.upper()
 if member.get('required') is not True:return None
 if member.get('available') is not True:return name+': activation is required but current evidence is incomplete; coordinate maintenance separately.'
 if member.get('running_kernel_is_newest_installed') is False:
  running=member.get('running_kernel');latest=member.get('newest_installed_kernel')
  if all(isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9.+~_-]{1,100}',x) for x in [running,latest]):return name+': newer installed kernel needs activation (running '+running+'; installed '+latest+'); coordinate reboot separately.'
 if member.get('marker_present') is True:return name+': current reboot marker present; coordinate activation separately.'
 return name+': current evidence requires coordinated activation; no reboot marker is asserted.'
