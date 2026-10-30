"""Preserve reviewed protocol boundaries when upstream templates expand scope."""
import hashlib

class UnreviewedFallback(ValueError): pass

def select_template(name, candidate, previous, review, validate):
    """Return an in-scope candidate or an exactly recorded, still-valid fallback.

    Publisher signature verification remains mandatory in the calling engine
    before either returned value may be installed.
    """
    try:
        validate(name, candidate)
        return candidate, {'retained':False,'source_commit':None}
    except AssertionError:
        rows=review.get('files',[]) if isinstance(review,dict) else []
        matches=[r for r in rows if r.get('name')==name+'.yaml']
        if len(matches)!=1 or not isinstance(previous,str):
            raise UnreviewedFallback('No unique approved fallback')
        expected=matches[0].get('sha256')
        if hashlib.sha256(previous.encode()).hexdigest()!=expected:
            raise UnreviewedFallback('Retained template differs from approved receipt')
        validate(name,previous)
        source=matches[0].get('source_commit') or review.get('commit')
        if not isinstance(source,str) or len(source)!=40 or any(c not in '0123456789abcdef' for c in source):
            raise UnreviewedFallback('Retained template provenance is unavailable')
        return previous, {'retained':True,'source_commit':source,
                          'reason':'Upstream protocol schema exceeds approved TLS-only scope'}
