# Loopback console, terminal and staging transports

[Fresh controller](README.md) · [Actual source](SOURCE-INDEX.md)

`install_brokers.py` installs three real local transports on an already accepted read-only candidate. It generates unique console/terminal tokens, creates an empty provider map, starts the two loopback HTTP processes and installs a peer-checked Unix socket. It does not enable web operations or configure an outbound SSH identity.

The deployed console runtime is Debian's `python3-aiohttp` 3.11.16. The captured terminal assets exactly match `@xterm/xterm` 6.0.0 and `@xterm/addon-fit` 0.11.0 from the official registry; archive integrity and all three deployed browser files were compared. Their fixed digests are in [the lock file](console-assets.lock.json). The helper extracts only named members, checks both archive and member hashes, preserves licenses and executes no package code.

On a fresh candidate after the base installation:

```sh
apt-get install --yes python3-aiohttp
python3 fetch_console_assets.py --destination /opt/daemon/phoenix/web/assets --cache /root/phoenix-provision/vendor-cache
python3 install_brokers.py --empty-provider-map
systemctl is-active phoenix-console.service phoenix-terminal.service phoenix-staging.socket
```

Root owns source, tokens and provider configuration. The web identity can read only its service tokens, while SSH identities remain in the protected broker context. HTTP listeners bind only loopback. The Unix socket uses mode 0660 for root/the web group and verifies the connecting process UID independently.

Before enabling a provider, verify wrong-token denial, valid-token/invalid-operation rejection, unrelated OS-identity denial at the socket and no unintended outbound query. The source includes explicit payload bounds, current-host acceptance, live guest-name/owner checks and strict SSH host verification. The [fresh-host transport test](verification-git-current.json) passed nine actual checks. That result does not establish a real guest console or arbitrary operational-action acceptance.

Copy the edited approved node map from `templates/console-nodes.example.json` only after the provider identity and strict host-key pin are provisioned. Keep the API read-only until actual bounded console/terminal session checks, result/audit ownership and the intended operation workers pass. Extra execution workers in `payload` are source inputs, not automatically enabled authority.

Rollback applies only to the new candidate: stop its three transports, remove only their owned new units/socket and newly generated tokens/map, then restore the candidate checkpoint or remove the owned candidate guest gracefully. Do not use that cleanup on the established production controller. No production broker key, password or network path is changed by this fresh-host installer.
