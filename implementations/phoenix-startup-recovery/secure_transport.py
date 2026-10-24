"""TLS transport and browser access boundary for Phoenix."""
import ssl
import socket
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

PKI = Path("/etc/daemon/pki/phoenix")

class SecureServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, handler):
        self._tls_lock = threading.Lock()
        self._tls_stamp = None
        self._tls_context = None
        self.context()
        super().__init__(address, handler)

    def context(self):
        cert, key = PKI / "tls.crt", PKI / "tls.key"
        stamp = (cert.stat().st_mtime_ns, key.stat().st_mtime_ns)
        with self._tls_lock:
            if stamp != self._tls_stamp:
                context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                context.minimum_version = ssl.TLSVersion.TLSv1_2
                context.options |= ssl.OP_NO_COMPRESSION
                context.set_alpn_protocols(["http/1.1"])
                context.load_cert_chain(str(cert), str(key))
                self._tls_context, self._tls_stamp = context, stamp
            return self._tls_context

    def process_request_thread(self, request, address):
        try:
            request.settimeout(8)
            first = request.recv(1, socket.MSG_PEEK)
            if first == b"\x16":
                request = self.context().wrap_socket(request, server_side=True)
            request.settimeout(30)
            super().process_request_thread(request, address)
        except (OSError, ssl.SSLError):
            self.shutdown_request(request)
