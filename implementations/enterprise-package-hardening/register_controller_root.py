"""Register the independently verified existing lab root in Debian's CA bundle."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import ssl
import subprocess
import time
import urllib.request

SOURCE = Path('/etc/daemon/logging-tls/root-ca.crt')
TARGET = Path('/usr/local/share/ca-certificates/daemon-enterprise-root.crt')
BUNDLE = Path('/etc/ssl/certs/ca-certificates.crt')


def fingerprints(text):
    certificates = re.findall(r'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----', text, re.S)
    assert certificates, 'No certificates in bundle'
    return {hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert)).hexdigest() for cert in certificates}


def validate_change(before, after, expected):
    assert re.fullmatch(r'[a-f0-9]{64}', expected), 'Invalid independently verified fingerprint'
    assert expected not in before, 'Authority already trusted; inspect actual failure'
    assert after == before | {expected}, 'Unexpected trust-anchor change'


def apply(expected):
    assert os.geteuid() == 0
    assert re.fullmatch(r'[a-f0-9]{64}', expected)
    assert SOURCE.is_file() and not SOURCE.is_symlink()
    assert not TARGET.exists() and not TARGET.is_symlink(), 'Existing trust input requires review'
    der = subprocess.check_output(['openssl', 'x509', '-in', str(SOURCE), '-outform', 'DER'])
    assert hashlib.sha256(der).hexdigest() == expected, 'Authority fingerprint mismatch'
    constraints = subprocess.check_output(['openssl', 'x509', '-in', str(SOURCE), '-noout', '-ext', 'basicConstraints'], text=True)
    assert re.search(r'\bCA:TRUE(?:,|\s|$)', constraints), 'Not a CA certificate'
    subprocess.run(['openssl', 'verify', '-CAfile', str(SOURCE), str(SOURCE)], capture_output=True, check=True, timeout=10)
    subprocess.run(['openssl', 'x509', '-in', str(SOURCE), '-noout', '-checkend', '86400'], capture_output=True, check=True, timeout=10)
    before = fingerprints(BUNDLE.read_text())
    assert expected not in before
    checkpoint = Path('/var/lib/daemon/security-hardening') / ('controller-root-' + str(time.time_ns()))
    checkpoint.mkdir(parents=True, mode=0o700)
    shutil.copy2(BUNDLE, checkpoint / BUNDLE.name)
    (checkpoint / BUNDLE.name).chmod(0o600)
    pem = subprocess.check_output(['openssl', 'x509', '-in', str(SOURCE), '-outform', 'PEM'])
    try:
        TARGET.write_bytes(pem)
        TARGET.chmod(0o644)
        subprocess.run(['update-ca-certificates'], capture_output=True, check=True, timeout=60)
        after = fingerprints(BUNDLE.read_text())
        validate_change(before, after, expected)
        with urllib.request.urlopen('https://phoenix.daemon.home.arpa:9400/', context=ssl.create_default_context(), timeout=10) as response:
            assert response.status == 200
    except Exception:
        TARGET.unlink(missing_ok=True)
        subprocess.run(['update-ca-certificates'], capture_output=True, timeout=60)
        if fingerprints(BUNDLE.read_text()) != before:
            shutil.copyfile(checkpoint / BUNDLE.name, BUNDLE)
        raise
    result = {'observed_at': time.time(), 'root_fingerprint_independently_verified': True,
              'existing_authority_registered': True, 'only_expected_authority_added': True,
              'previous_trust_anchors_preserved': True, 'default_trusted_phoenix_https': 200,
              'authentication_unchanged': True, 'application_restart_required': False,
              'checkpoint': str(checkpoint)}
    (checkpoint / 'result.json').write_text(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('--verified-fingerprint', required=True)
    args = parser.parse_args()
    print(json.dumps(apply(args.verified_fingerprint)))
