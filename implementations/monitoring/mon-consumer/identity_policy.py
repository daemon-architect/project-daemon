"""Only replace the legacy shared service identity; preserve all other unit bytes."""
import re
class Refuse(ValueError):pass
def candidate(text):
 if not isinstance(text,str) or len(text)>65536 or '\r' in text or len(re.findall(r'^User=nobody$',text,re.M))!=1 or len(re.findall(r'^Group=nogroup$',text,re.M))!=1 or re.search(r'^DynamicUser=',text,re.M):raise Refuse('unexpected_identity_source')
 return text.replace('User=nobody\n','User=daemon-alert-syslog\nDynamicUser=yes\n').replace('Group=nogroup\n','Group=daemon-alert-syslog\n')
