"""Describe RPM kernel matches without removing findings or claiming exploitability."""
import re
KERNEL_PACKAGES={'kernel','kernel-core','kernel-modules','kernel-modules-core','kernel-modules-extra','kernel-uek','kernel-uek-core','kernel-uek-modules','kernel-uek-modules-core','kernel-uek-modules-desktop','kernel-uek-modules-extra-netfilter','kernel-uek-modules-usb','kernel-uek-modules-wireless'}
def classify(findings,running_kernel):
 result={'running_kernel_matches':0,'other_installed_kernel_matches':0,'unresolved_kernel_matches':0}
 for f in findings:
  if f.get('PkgName') not in KERNEL_PACKAGES:continue
  version=str(f.get('InstalledVersion',''));version=version.split(':',1)[-1]
  if not re.search(r'\.el\d',version) or not re.search(r'\.el\d',running_kernel):key='unresolved_kernel_matches'
  elif running_kernel==version or running_kernel.startswith(version+'.'):key='running_kernel_matches'
  else:key='other_installed_kernel_matches'
  result[key]+=1
 return result

def describe(result):
 return (' RPM kernel-package matches: '+str(result['running_kernel_matches'])+' matching the running kernel; '+str(result['other_installed_kernel_matches'])+' on other installed kernel versions; '+str(result['unresolved_kernel_matches'])+' unresolved. Retained kernels remain boot-selectable; their findings are not suppressed or treated as fixed.')
