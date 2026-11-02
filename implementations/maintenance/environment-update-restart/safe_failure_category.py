"""Categorize an existing exception without recording its URL or message."""
import socket,ssl,urllib.error
def failure_category(error):
 reason=error.reason if isinstance(error,urllib.error.URLError) else error
 if isinstance(reason,ssl.SSLCertVerificationError):return 'tls_certificate_verification_failed'
 if isinstance(reason,ssl.SSLError):return 'tls_negotiation_failed'
 if isinstance(reason,socket.gaierror):return 'dns_resolution_failed'
 if isinstance(reason,(TimeoutError,socket.timeout)):return 'request_timed_out'
 if isinstance(reason,ConnectionRefusedError):return 'connection_refused'
 if isinstance(reason,PermissionError):return 'local_permission_denied'
 if isinstance(reason,OSError):return 'operating_system_network_error'
 return 'unclassified_error'
