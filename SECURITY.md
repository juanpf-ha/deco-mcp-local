# Security model

This is experimental community software, not affiliated with TP-Link.

## Data flow

MCP client -> SSH/stdio -> local container -> configured private router over
certificate-pinned HTTPS. Results return through stdio. Your AI client may send
these results to its provider. Pseudonyms, models, firmware, topology, counts,
traffic and timing can still reveal information. There is no claim of complete
anonymity, and detailed mode deliberately reveals names/MAC/IP.

No listener, telemetry, cloud login or automatic updater exists in the runtime.
Builds download the Python base image and locked dependencies. CI contacts
GitHub and dependency registries. These are separate from router queries.

## Trust and credentials

An operator must verify the observed certificate fingerprint through a trusted
path before enrollment. Inspection alone is trust-on-first-use and cannot prove
the router identity against an attacker already present. Fail closed on pin
change; re-verify after router replacement or firmware certificate regeneration.

Credentials reside in local files and process memory. Root, the Docker daemon,
the host operator and anyone with equivalent privileges can read them. Docker
group membership is effectively root access. File mounts are not an encrypted
secret store. Protect backups, host disk and parent directory permissions.

The HMAC alias key is a separate random secret. Keep it stable for cross-tool
correlation; rotating it changes aliases. Do not publish it or real output.

## Read and optional reboot boundary

Read operations remain limited to device list read, client list read and
reservation getlist. `deco_nodes` deliberately reveals bounded node names as
untrusted data while preserving pseudonyms for addresses. Existing queries keep
their previous privacy behavior.

`DECO_ALLOW_NODE_REBOOT=1` explicitly enables a disruptive, non-idempotent
`deco_reboot_node` action. It resolves one alias against fresh inventory, requires
a connected slave and exactly one distinct master, and rejects ambiguous or
unknown targets. Only `admin/device?form=system`, operation `reboot`, with exactly
one selected MAC in `params.mac_list` is allowed. No factory reset, general
system writes, principal reboot, multi-node list or arbitrary request is exposed.
The SDK guard admits only that exact payload once per action session; the HTTPS
transport permits the system endpoint only during the selected action.

Do not execute the action unless the human requested the actual reboot. These
tool descriptions and MCP annotations inform the client; they are not proof of
human authorization. An authorized MCP client can call the enabled tool.
Do not automatically repeat a command after a lost or malformed acknowledgement.
The server returns `uncertain`, never retries the write, and performs only a
subsequent inventory read. `accepted` means an explicit numeric zero error code
and an absent or empty result, not proof that the AP restarted. The subsequent
connected/disconnected observation is reported with `reboot_verified=false`.
Factory reset and all other new writes remain blocked even when reboot is enabled.

The HTTPS transport separately restricts address and endpoint paths.
Login creates an admin session and can interfere with other
admin logins. SDK logout clears local state without remote session revocation.
Avoid polling or running multiple sessions in parallel.

The transport ignores proxy environment variables, never follows redirects,
caps response size and verifies the pinned certificate before HTTP bytes.
It requires TLS 1.2 or newer; older router firmware may be incompatible.

## Isolation limits

Compose runs non-root with read-only filesystem, no capabilities, no published
ports, no host networking and no Docker socket. It limits CPU, memory and PIDs.
The code restricts its network destinations, but Compose does NOT impose an OS
egress firewall. A compromised dependency could bypass application guards.
For stronger assurance use a dedicated VM/VLAN and firewall permitting only
the router's TCP 443 destination for this workload. Do not change a shared host's
firewall blindly; existing services and Docker rules need individual review.

Dependencies have version/hash locks. The Python base image is pinned by digest;
verify source and security updates before deliberately changing that digest.
We have not audited all Python, OpenSSL or cryptography source or binary wheels.

Report security problems privately to your deployment maintainer or the GitHub
repository's private vulnerability reporting channel, if enabled. Never post
credentials, real outputs or unrestricted diagnostic bundles in an issue.
