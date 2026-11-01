"""Password authentication with revocable, expiring browser sessions."""
import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
from http.cookies import SimpleCookie, CookieError
from pathlib import Path

CONFIG = Path("/opt/daemon/phoenix/auth.json")
LOCK = threading.Lock()
FAILURES = {}
SESSIONS = {}
TTL = 28800

def config():
    return json.loads(CONFIG.read_text())

def identity(headers):
    try:
        token = SimpleCookie(headers.get("Cookie", ""))["phoenix_session"].value
        if len(token) > 1024: return None
        body, signature = token.split(".")
        expected = hmac.new(bytes.fromhex(config()["session_key"]), body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected): return None
        data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        now = time.time()
        if data["user"] != "admin" or not now < data["expires"] <= now + TTL: return None
        with LOCK:
            if SESSIONS.get(data["nonce"]) != data["expires"]: return None
        return data
    except (OSError, ValueError, KeyError, TypeError, CookieError):
        return None

def authenticated(headers):
    return identity(headers) is not None

def login(payload, address):
    if not isinstance(payload, dict): raise ValueError("Invalid login")
    now = time.time()
    with LOCK:
        for key in list(SESSIONS):
            if SESSIONS[key] <= now: del SESSIONS[key]
        FAILURES.setdefault(address, [])
        FAILURES[address] = [t for t in FAILURES[address] if t > now - 300]
        if len(FAILURES[address]) >= 8: raise PermissionError("Too many attempts. Try again in five minutes.")
    password = payload.get("password", "")
    if not isinstance(password, str) or len(password) > 256: raise ValueError("Invalid login")
    cfg = config()
    derived = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(cfg["salt"]), 310000).hex()
    if payload.get("username") != "admin" or not hmac.compare_digest(derived, cfg["password_hash"]):
        with LOCK: FAILURES[address].append(now)
        raise PermissionError("Invalid username or password")
    nonce, expiry = secrets.token_hex(24), int(now) + TTL
    with LOCK:
        FAILURES.pop(address, None)
        if len(SESSIONS) >= 1024: SESSIONS.pop(next(iter(SESSIONS)))
        SESSIONS[nonce] = expiry
    body = base64.urlsafe_b64encode(json.dumps({"user":"admin", "expires":expiry, "nonce":nonce}).encode()).decode().rstrip("=")
    signature = hmac.new(bytes.fromhex(cfg["session_key"]), body.encode(), hashlib.sha256).hexdigest()
    return f"phoenix_session={body}.{signature}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age={TTL}"

def logout(headers):
    data = identity(headers)
    if data:
        with LOCK: SESSIONS.pop(data["nonce"], None)
    return "phoenix_session=; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=0"
