"""Separate workflow execution failures from successfully reported findings."""
def classify(rows):
    workflow=0;security=0;unknown=0
    if not isinstance(rows,list) or not rows:
        return {'workflow_healthy':False,'workflow_issue_count':1,'security_finding_count':0,'unavailable_hosts':0}
    for host in rows:
        if not isinstance(host,dict) or host.get('available') is not True:
            unknown+=1;workflow+=1;continue
        issues=host.get('issues')
        if not isinstance(issues,list):workflow+=1;continue
        if host.get('state') not in ['healthy','attention'] or (host.get('state')=='attention' and not issues):workflow+=1
        for issue in issues:
            if isinstance(issue,dict) and issue.get('kind')=='security_finding':security+=1
            else:workflow+=1
    return {'workflow_healthy':workflow==0,'workflow_issue_count':workflow,'security_finding_count':security,'unavailable_hosts':unknown}
