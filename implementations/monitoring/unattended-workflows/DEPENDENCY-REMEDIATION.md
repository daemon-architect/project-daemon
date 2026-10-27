> **Reconciled 27 October 2026:** Seerr 3.5.1 subsequently passed its remediated build, production audit, isolated runtime and guarded native deployment. [Complete accepted updater source and current verification](../../seerr-guarded-updates/README.md). The staging failures/results below are historical; three media integrity reviews and wider unattended acceptance remain open.

# Isolated application dependency remediation

Status: staging experiment, not a deployed application update. Seerr production remains on its previous version. A clean dependency graph is not build, playback, authentication, database, or security acceptance.

## Verified checkpoint — October 26, 2026

The scheduled updater correctly rejected the upstream Seerr v3.5.1 candidate. A fresh, isolated production-dependency audit reproduced 123 high and 11 critical findings. These are the audit tool's reported counts, not a count of independently exploitable application vulnerabilities.

An isolated remediation graph subsequently reported zero findings at all severities. No audit-ignore flags, registry-error bypass, or vulnerability exceptions were used. Changes include patched dependency resolution, explicit compatible brace-expansion versions, and separation of native compilation tooling from runtime dependencies. The build-tool cache dependency has an upstream advisory with no published patch; excluding it from the runtime graph requires proving it is actually absent after pruning, not just changing a report filter.

A first full build rejected a dependency that required Node 24. The candidate was not deployed. The resolution now pins `@humanfs/node` to patched version `0.16.8`, compatible with the upstream Node 22 engine requirement. The production audit was repeated successfully. Full build and native-runtime acceptance remain pending until recorded separately.

## Reproduce the read-only audit

Prerequisites: an existing unprivileged build account, rootless Podman, the reviewed official release source, and a locally cached official Node image pinned by digest. Review the two input manifests before sending dependency metadata to the public npm registry. Do not include credentials, application settings, database files, registry credentials, or private source URLs in this context.

Run as the unprivileged build account. Set the two placeholders explicitly; do not use a floating image tag.

```bash
SEERR_SOURCE='/path/to/reviewed/seerr-release'
NODE_IMAGE='docker.io/library/node@sha256:REPLACE_WITH_VERIFIED_DIGEST'
umask 077
set -o pipefail

tar -C "$SEERR_SOURCE" -cf - package.json pnpm-lock.yaml |
  podman run --rm --pull=never --memory=512m --cpus=1 --pids-limit=128 \
    --read-only --cap-drop=all --security-opt=no-new-privileges \
    --tmpfs /tmp:rw,size=192m,mode=1777 \
    -e HOME=/tmp -e COREPACK_HOME=/tmp/corepack \
    -e COREPACK_ENABLE_DOWNLOAD_PROMPT=0 -i "$NODE_IMAGE" \
    sh -c 'cd /tmp && tar xf - && corepack pnpm audit --prod --json' \
    > candidate-audit.json
```

A nonzero exit is a failed gate or unavailable audit, not permission to proceed. Inspect structured output. This command audits upstream inputs; a modified candidate also needs its reviewed dependency hook and matching lockfile in the context. Never use an audit exception to make the exit code green.

## Staging and acceptance boundaries

Lockfile resolution ran without install scripts inside an ephemeral rootless container. The first 768 MiB limit stopped resolution; a later 1.5 GiB limit succeeded after verifying more than 2.4 GiB of available host memory. Production services were not restarted. These limits are measured for this experiment, not universal sizing advice.

The full candidate build uses a separate copy of official source, the reviewed manifests, and the scoped dependency hook. It has a 2 GiB memory cap, 1.5 CPU quota, and a bounded runtime. It must pass all of these before deployment is considered:

1. Frozen-lockfile installation with engine checks enforced.
2. Production dependency audit with the high-severity gate retained.
3. Upstream application build and tests.
4. Production pruning, with build tooling absent from the resulting runtime.
5. An in-memory SQLite query and image-processing smoke test.
6. A second audit of the pruned candidate.
7. Malware/signature checks, isolated application startup and functional acceptance.
8. Reviewed update-worker integration, state backup, protected-access checks, deployment and rollback acceptance.

The existing updater and its fail-closed security gate remain authoritative until those checks pass. Staging files are not installed automatically. Delete an unsuccessful staging context through the build account only after confirming its path and that no build is active; never apply cleanup to the running application directory.

## References

- [Seerr v3.5.1 release](https://github.com/seerr-team/seerr/releases/tag/v3.5.1)
- [pnpm audit](https://pnpm.io/cli/audit)
- [pnpm dependency overrides](https://pnpm.io/settings/dependency-resolution)
- [Build-tool cache advisory](https://github.com/advisories/GHSA-ch52-4w7c-c8xp)
