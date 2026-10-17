"""Synthetic, local Top 10 fixtures. Never execute submitted artifacts or URLs."""
import hashlib,hmac,json
APPROVED=b'training-package-v1'
DIGEST=hashlib.sha256(APPROVED).hexdigest()
def lesson(title,category,objective,example,hint,fix,normal):
 return dict(title=title,owasp=category,objective=objective,action='probe',example={'value':example},hint=hint,remediation=fix,normal=normal)
CATALOG={
 'configuration':lesson('A debug endpoint left open','A02:2025','Discover synthetic debug disclosure; disable debug access while keeping health checks working.','/debug','Compare /health with /debug. All disclosed values are synthetic.','Expose only the intended health endpoint; reject debug routes.','/health'),
 'supply':lesson('Trust the artifact, not its label','A03:2025','Reject an altered dependency artifact even when it claims an approved version.','training-package-tampered','An artifact label does not verify its bytes. No package is installed.','Compare the artifact digest with an independently pinned approved digest.','training-package-v1'),
 'crypto':lesson('A readable secret is still exposed','A04:2025','Find a synthetic PIN in an export and prevent disclosure without breaking the public export.','private','Inspect private versus public exports. TRAINING-PIN is synthetic.','Exclude secret material from the export and enforce its public-data contract. This is disclosure prevention, not a TLS implementation.','public'),
 'design':lesson('Spend once, reserve once','A06:2025','Prevent a negative inventory through a purchase invariant.','3','Two training items exist. Compare a one-item order with an order for three.','Validate positive quantity and available inventory before accepting the transaction.','1'),
 'authentication':lesson('A revoked session must stay revoked','A07:2025','Demonstrate stale-session acceptance and enforce revocation.','revoked','Compare the synthetic active and revoked session identifiers.','Check server-side session revocation before granting access.','active'),
 'integrity':lesson('Do not trust a changed message','A08:2025','Detect a modified training message before consuming its content.','tampered','The signed training message says role=reader. The altered message changes the role.','Authenticate the message using its original signature before parsing trusted fields. The key is a public teaching fixture.','original'),
 'exceptions':lesson('Fail without changing the ledger','A10:2025','A simulated dependency failure must not leave a half-completed transaction.','dependency-down','Compare a normal transfer with a simulated dependency outage. No real dependency is contacted.','Complete validation and dependency work before committing the ledger; return an explicit unavailable result.','healthy')}

def probe(ex,value,fixed):
 if not isinstance(value,str) or len(value)>128:raise ValueError('Invalid training input')
 if ex=='configuration':return {'status':200,'message':'Health ready'} if value=='/health' else ({'status':404,'message':'Route unavailable'} if fixed else {'status':200,'message':'Synthetic debug configuration: training-mode=true'})
 if ex=='supply':
  accepted=not fixed or hmac.compare_digest(hashlib.sha256(value.encode()).hexdigest(),DIGEST)
  return {'status':200 if accepted else 422,'accepted':accepted,'message':'Artifact accepted for simulation only' if accepted else 'Artifact digest differs from approved provenance'}
 if ex=='crypto':return {'status':403,'message':'Private export denied'} if value=='private' and fixed else {'status':200,'message':'TRAINING-PIN: 0000' if value=='private' else 'Public training record'}
 if ex=='design':
  try:q=int(value)
  except ValueError:return {'status':400,'message':'Quantity must be an integer'}
  accepted=not fixed or 0<q<=2
  return {'status':200 if accepted else 409,'remaining':2-q if accepted else 2,'message':'Training order accepted' if accepted else 'Inventory invariant protected'}
 if ex=='authentication':
  accepted=value=='active' or (value=='revoked' and not fixed)
  return {'status':200 if accepted else 401,'message':'Synthetic session accepted' if accepted else 'Session invalid or revoked'}
 if ex=='integrity':
  original=b'{"role":"reader"}';raw=original if value=='original' else b'{"role":"admin"}';key=b'PUBLIC-TRAINING-KEY-NOT-A-CREDENTIAL';signature=hmac.digest(key,original,'sha256')
  accepted=not fixed or hmac.compare_digest(signature,hmac.digest(key,raw,'sha256'))
  return {'status':200 if accepted else 422,'message':('Accepted role '+json.loads(raw)['role']) if accepted else 'Message integrity verification failed'}
 if ex=='exceptions':
  failed=value=='dependency-down';balance=100 if failed and fixed else 90
  return {'status':503 if failed else 200,'balance':balance,'message':'Dependency unavailable; no commit' if failed and fixed else 'Transfer failed after partial commit' if failed else 'Training transfer complete'}
 raise ValueError('Unknown fixture')

def checks(ex,normal,attack):
 normal_ok=normal['status']==200
 if ex=='design':return normal_ok and normal['remaining']==1 and attack['remaining']==2,attack['remaining']<0
 if ex=='exceptions':return normal_ok and normal['balance']==90 and attack['status']==503 and attack['balance']==100,attack['balance']==90
 denied={'configuration':404,'supply':422,'crypto':403,'authentication':401,'integrity':422}[ex]
 return normal_ok and attack['status']==denied,attack['status']==200
