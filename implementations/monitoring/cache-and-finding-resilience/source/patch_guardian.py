"""Keep fresh security findings visible alongside workflow/schedule failures."""
import ast

def patch(source):
 old='import datetime,fcntl,json,pathlib,subprocess,time';assert source.count(old)==1;source=source.replace(old,'import datetime,fcntl,json,math,pathlib,subprocess,time',1)
 tree=ast.parse(source);n=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='epoch');lines=source.splitlines(keepends=True)
 replacement='''def epoch(v):
 try:
  if isinstance(v,bool):return 0
  at=float(v) if isinstance(v,(float,int)) else datetime.datetime.fromisoformat(str(v).replace('Z','+00:00')).timestamp()
  return at if math.isfinite(at) and at>0 else 0
 except (ValueError,TypeError,OverflowError,OSError):return 0
'''
 lines[n.lineno-1:n.end_lineno]=[replacement];source=''.join(lines)
 old='   issues=problems(d,ttl,nested,now)';assert source.count(old)==1;source=source.replace(old,old+'\n   source_current=not issues',1)
 old="   if name=='automation' and not issues and workflow_result['workflow_healthy'] and workflow_result['security_finding_count']:";assert source.count(old)==1;source=source.replace(old,"   if name=='automation' and source_current:row['finding_count']=workflow_result['security_finding_count']\n"+old,1)
 ast.parse(source);return source
