# Phoenix access policy and documentation reconciliation

[Phoenix guide](../../docs/infrastructure/phoenix.md) · [Startup/authentication recovery](../phoenix-startup-recovery/README.md)

Recovered from the deployed main server, this [access-policy excerpt](access_policy.py) closes an uncertainty left by the standalone TLS helper. The original source hash and extraction boundary are in [provenance](provenance.json). Site addresses use documentation values; the excerpt is not an installable server.

## Observed behavior, precisely scoped

| Request | Decision in the recovered handler |
|---|---|
| Unrecognized Host header | 421 rejection |
| Remote plaintext read | 308 redirect to HTTPS |
| Plaintext mutation, including loopback | 403 rejection |
| Plaintext loopback `/api/` read, excluding `/api/v1/console/` | Accepted by this boundary without a browser session |
| TLS read of the page shell or configured public assets | Public; loading a page shell does not establish an authenticated session |
| Other TLS API read | Session required; absent session produces 401 |
| TLS mutation | Operation header required; supplied Origin must match; ordinary actions additionally require a session |
| TLS mutation with no Origin | Accepted by this boundary when the operation header and valid session are present; do not describe this as mandatory Origin presence |
| Login/logout | Special handling after TLS/header/origin checks; credentials or revocation handled separately |

This is the initial request boundary. Route handlers and privileged workers apply additional checks. Passing this function does not mean a target operation is permitted or completed. The plaintext loopback read exception is real and should remain visible in the trust model; separate console/terminal broker credentials are still required by their own implementations.

## Recovered route references

[Literal route/prefix inventory](route-literals.json) identifies concrete API strings in reviewed deployed modules. It includes comparisons and prefixes; it is not an OpenAPI specification or proof of live reachability. Dynamic routes and feature-side authorization require their own tracing. No HTTP operation or privileged session was triggered to obtain this inventory.

## Offline verification

```sh
python3 -m unittest -v test_access_policy.py
```

The harness replaces TLS identity and session checks, uses documentation hosts and makes no network connections. It checks decisions for plaintext/TLS, loopback, Host, session, operation header and Origin. It does not prove TLS cryptography, firewall isolation or full handler dispatch. See [test receipt](offline-tests.json).

## Documentation gaps corrected by this recovery

- A public static shell is distinct from an authenticated API response.
- TLS support in a transport helper is distinct from enforced access policy in the handler.
- Loopback trust differs between read-only API access and privileged brokers.
- The handler permits an absent Origin when the required header and session pass; wording must not claim otherwise.
- A static route inventory is distinct from tested endpoint coverage.

The prior [startup package](../phoenix-startup-recovery/README.md) remains valid but its handler-policy discovery gap is now closed for this function. Full server/frontend publication, feature dependencies and isolated installation are still incomplete. Deployed application source was recovered into protected local review storage; recovery alone does not authorize exporting unreviewed content.

## Rollback and operating scope

This change publishes documentation and isolated tests. It installs nothing and changes no authentication or production policy. Do not deploy the excerpt in place of `server.py`. A future complete build must preserve the observed policy deliberately or record a separately reviewed policy change with its dependency and access tests.
