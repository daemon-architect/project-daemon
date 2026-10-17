# Verified Proton public exit display

Phoenix Overview shows External IP immediately below Proton VPN in 03 / Primary. The address comes from an explicitly approved HTTPS request to api.ipify.org, not from a configured WireGuard server endpoint. Public-address values remain in local runtime state and the authenticated UI; they are excluded from this repository and verification receipts.

## Measurement and trust
A root oneshot on the controller runs every 60 seconds. It checks the restricted Cerberus observer before and after a TLS-validated IPv4 HTTPS request, with proxy use disabled and bounded response size/time. It chooses an unused probe source port in a bounded range. A fixed-scope, read-only Cerberus helper inspects firewall states. The proof requires the controller source, exact probe port, destination digest, recent state age, management ingress and explicit route-to wg4. Adjacent states cannot contribute evidence. The same live peer must be observed before and after; activation holds refuse measurement.

The collector stores the measured address in a root-only local file. The existing supervisor publishes it only if the proof is valid, current peer matches, the tunnel is online and observation age is at most 90 seconds. UI repeats freshness and online gating. Failure, ISP routing, profile switches and missing/stale evidence hide the address rather than reuse an old result. This proves the measured connection's route, not the route of every network client or IPv6 traffic. ipify sees the request source IP as explicitly approved by the operator.

## Deployment and rollback
Controller files: `/opt/daemon/phoenix/execution/exit_identity.py`, `proton_exit_collector.py` (collector.py here), and the supervisor patch. Apply the reviewed command.js patch to the deployed Phoenix bundle and change its cache version. Install provided units as `/etc/systemd/system/daemon-proton-exit.service` and `.timer`. Use `systemctl daemon-reload`, `systemctl start daemon-proton-exit.service`, then `systemctl enable --now daemon-proton-exit.timer` after external-service authorization.

Cerberus helper: `/usr/local/libexec/daemon-proton-exit-state.py` (route_proof.py), root-only. The existing restricted PHP observer runs that fixed helper using observed_command and exposes decoded proof records under vpn_egress.exit_probe_states. It returns no destination or exit address in those proof records. Validate PHP syntax before replacing the observer. No firewall policy, routes, WG1 configuration or tunnel changes are required.

Local root-only checkpoints preserve prior observer, supervisor and UI. To roll back, disable/stop daemon-proton-exit.timer, stop the oneshot, restore checkpointed observer/supervisor/UI and remove the added helper/units. Reload systemd. Do not reset tunnels or firewall states.

## Verification
Nine tests cover valid proof, wrong source/port/interface, stale states, adjacent TCP/UDP state contamination, profile mismatch, offline/stale measurements, and invalid address values. The approved live probe succeeded with firewall route-to wg4 proof. The periodic timer produced fresh verified data. Authenticated browser verification confirmed an address appears under 03 / Primary with no JavaScript errors. No real addresses or screenshots containing them are exported. External service failure intentionally produces unverified status.
