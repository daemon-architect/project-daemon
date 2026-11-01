"""Render the inventory-only service sandbox from a validated peer address."""
from inventory_transport import private_address
def dropin(host=None):
 peer=private_address(host) if host is not None else None
 return '''[Service]
User=phoenix-inventory
Group=phoenix-web
SupplementaryGroups=phoenix-inventory
ProtectHome=yes
ProtectSystem=strict
ReadWritePaths=
ReadWritePaths=/var/lib/phoenix-inventory
UMask=0027
CapabilityBoundingSet=
NoNewPrivileges=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectProc=invisible
RestrictAddressFamilies=AF_INET AF_UNIX
IPAddressAllow=
IPAddressDeny=
IPAddressDeny=any
'''+('IPAddressAllow='+peer+'/32\n' if peer is not None else '')+'''InaccessiblePaths=-/opt/daemon/secrets -/opt/daemon/phoenix/auth.json -/opt/daemon/phoenix/broker-auth -/etc/daemon/pki -/etc/ssh -/etc/shadow -/etc/gshadow -/run/systemd/private -/run/dbus
'''
