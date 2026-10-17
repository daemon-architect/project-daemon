"""Match provider-profile location hints to a runtime peer; never guess by IP."""
import hashlib,re
COUNTRIES={'US':'United States','CA':'Canada','GB':'United Kingdom','DE':'Germany','FR':'France','NL':'Netherlands','CH':'Switzerland','SE':'Sweden','NO':'Norway','FI':'Finland','DK':'Denmark','IS':'Iceland','IE':'Ireland','ES':'Spain','IT':'Italy','PT':'Portugal','AT':'Austria','BE':'Belgium','PL':'Poland','CZ':'Czechia','AU':'Australia','NZ':'New Zealand','JP':'Japan','SG':'Singapore','HK':'Hong Kong','TW':'Taiwan','KR':'South Korea','IN':'India','BR':'Brazil','MX':'Mexico','ZA':'South Africa','RO':'Romania'}
STATES=dict(x.split(':',1) for x in 'AL:Alabama|AK:Alaska|AZ:Arizona|AR:Arkansas|CA:California|CO:Colorado|CT:Connecticut|DE:Delaware|FL:Florida|GA:Georgia|HI:Hawaii|ID:Idaho|IL:Illinois|IN:Indiana|IA:Iowa|KS:Kansas|KY:Kentucky|LA:Louisiana|ME:Maine|MD:Maryland|MA:Massachusetts|MI:Michigan|MN:Minnesota|MS:Mississippi|MO:Missouri|MT:Montana|NE:Nebraska|NV:Nevada|NH:New Hampshire|NJ:New Jersey|NM:New Mexico|NY:New York|NC:North Carolina|ND:North Dakota|OH:Ohio|OK:Oklahoma|OR:Oregon|PA:Pennsylvania|RI:Rhode Island|SC:South Carolina|SD:South Dakota|TN:Tennessee|TX:Texas|UT:Utah|VT:Vermont|VA:Virginia|WA:Washington|WV:West Virginia|WI:Wisconsin|WY:Wyoming|DC:District of Columbia'.split('|'))
def identity(public_key,endpoint):return hashlib.sha256((public_key+'|'+endpoint).encode()).hexdigest()
def hint(raw):
 names=set(re.findall(r'^\s*#\s*([A-Z]{2}(?:-[A-Z]{2})?#\d+)\s*$',raw,re.M))
 if len(names)!=1:return None
 name=names.pop();parts=name.split('#')[0].split('-');country=parts[-1];label=COUNTRIES.get(country,'Country '+country)
 if len(parts)==2 and parts[0]=='US' and parts[1] in STATES:label=STATES[parts[1]]+', United States'
 elif len(parts)==2:label+=' (via '+COUNTRIES.get(parts[0],parts[0])+')'
 return {'label':label,'server':name,'source':'Proton profile location hint matched to runtime peer'}
def resolve(peer_identity,records):
 if not isinstance(peer_identity,str) or not re.fullmatch('[a-f0-9]{64}',peer_identity):return None
 matches=[r['location'] for r in records if r.get('peer_identity')==peer_identity and isinstance(r.get('location'),dict)]
 if not matches:return None
 if len({(x.get('label'),x.get('server')) for x in matches})!=1:return None
 return matches[0]
