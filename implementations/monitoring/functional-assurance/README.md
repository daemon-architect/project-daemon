# Functional Enterprise checks

[Phoenix source and installer](../../phoenix-clean-install/README.md) · [Collector supervision](../collector-autonomy/README.md)

The repeating check verifies configured DNS sets, trusted HTTPS response contracts, real local application APIs, correlated Security Onion source markers, current Wazuh collector/drop counters and recent global index activity. It submits no media requests, downloads, imports or playback. A failed host does not discard other hosts' results.

On CTRL, the existing autonomy observer supplies the approved host transports. Its protected target configuration and pinned identities must already exist. Install the source and unit files after filling the explicit local configuration placeholders:

```sh
install -d -m 0700 /var/lib/daemon/functional-assurance
install -m 0755 functional_assurance.py /usr/local/sbin/daemon-functional-assurance
install -D -m 0644 functional_probe.py /usr/local/lib/daemon/functional_probe.py
install -m 0600 configuration.example.json /etc/daemon/functional-assurance.json
# Edit the protected local configuration before starting the service.
install -m 0644 daemon-functional-assurance.service daemon-functional-assurance.timer /etc/systemd/system/
systemd-analyze verify daemon-functional-assurance.service daemon-functional-assurance.timer
systemctl daemon-reload
systemctl enable --now daemon-functional-assurance.timer
systemctl start daemon-functional-assurance.service
install -m 0644 monitoring/monitoring_contracts.py /usr/local/lib/daemon/monitoring_contracts.py
install -m 0755 monitoring/coverage_freshness.py /usr/local/sbin/daemon-coverage-freshness
systemctl restart daemon-control-exporter.service
systemctl start daemon-coverage-freshness.service
systemctl show daemon-functional-assurance.service --property=Result,ExecMainStatus
python3 -m unittest -v test_functional.py
```

The native timer runs every three minutes. Phoenix reads `functional-health-current.json` and invalidates it after six minutes; the existing independent monitoring registry supervises both its schedule and fresh failing results. Recovery refreshes the read-only collector only. It never restarts an application or clears integrity findings.

Application API credentials are read in place from their protected application files and are never returned. The probe returns application identity, software version, HTTP outcome and narrowly selected queue readiness. It returns no library names, titles, tokens or API bodies. SABnzbd uses its configured HTTPS endpoint with the existing enterprise trust root.

Security Onion passes require a matching source identity, complete query and recent verified marker. An outstanding marker inside its 120-second grace remains **pending**. Wazuh's recent global index activity is explicitly not a separate per-agent delivery marker. Historical cumulative drops do not imply drops in the latest interval.

Stop on a wrong trust root, mismatched expected DNS set, inaccessible protected input or incomplete delivery query. For rollback, disable only this new timer, restore its code/configuration checkpoint and remove its two registry rows coherently from recovery and metrics. Preserve dated observations and original integrity findings. Reload the control exporter when changing its cached source registry.
