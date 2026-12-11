# Development record

- Implemented in an independent repository on `feat/private-stdio`; no shared
  source branch or existing service configuration was changed.
- Ruling: the user's instruction to start authorizes the already discussed
  read-only Wyse approach. Use the existing reviewed SDK with a new small stdio
  layer rather than retaining the upstream HTTP server and write tools.
- Initial tests failed because implementation modules did not exist. After
  implementation, 19 offline tests passed on Python 3.12. A further actual-SDK
  integration test requires Python 3.14 and is run in Docker, not claimed from
  the Python 3.12 run.
- Independent security reviewer inspected code, Compose and SDK integration
  before the deployment build. No important findings; real-device compatibility
  remains unverified. Follow-up review includes final docs/integration tests.
- Runtime destination checks are application-level; no host firewall changes
  were made. This limitation is explicit in SECURITY.md.
- Working tree and first Git commit were scanned for known private environment
  identifiers; none found. Secret paths are ignored and excluded from Docker.
- Independent review found a race in the TLS test peer (unread POST body before
  closing). Fixed the peer and added a fragmented-request regression.
- Regression: SDK ValueError was classified as a user argument error. Observed
  failing test, introduced ArgumentError for client validation, suite green.
- Target Docker tests initially failed because read-only tests had no writable
  temp directory. Added a test-only RAM `/tmp` mount to documented/CI commands.
  Production Compose still needs no writable mount.
- Final target run: all 26 tests passed on Python 3.14, including the actual SDK
  encrypted handshake, in an offline non-root read-only container with 128 MB
  limit. Runtime image built and `--version` returned 0.1.0.
- Compose smoke with disposable synthetic enrollment passed initialize, tools
  catalog, write rejection, file-secret mounts and EOF cleanup. Its temporary
  project was torn down. No physical-router login was attempted.
- Runtime certificate inspection succeeded and matched a separate OpenSSL
  observation. This verifies reachability, not independent identity enrollment.
- Final independent reviewer found no remaining important issues. Known private
  environment identifiers absent from all Git commits checked.
- Follow-up physical validation used actual MCP stdio calls for reservation
  pagination and traffic. Both tools returned valid pseudonymized output; no
  configuration or data mutations were attempted. Cross-tool comparison remained
  inconclusive because subsequent client/traffic reads intermittently failed.
  Safe diagnostics isolated a 45-second client-list timeout after successful
  login; recent PCIe/Wi-Fi host failures and an SSH timeout were also observed.
  Documented as a connectivity/reliability investigation, not a passing
  sustained-operation test. Detailed live observations remain outside Git.
- Repeated the pending client/traffic correlation after the operator reported
  stable connectivity. The client tool still failed while SSH was usable and no
  new Wi-Fi hardware events were observed in the bounded test window. A
  read-only request-shape probe without the SDK device selector also failed
  after successful login. No production workaround was applied; API/transport
  diagnosis remains open rather than attributing all failures to host Wi-Fi.
- Inspected only public firmware assets over pinned HTTPS: the client-list
  endpoint and default device selector match the SDK. An alternating four-read
  experiment changed only Connection: close; baseline failed twice with resets,
  explicit close succeeded twice. An earlier explicit-close client/traffic pair
  also shared consistent aliases. Added a real TLS-peer regression (observed
  failing assertion before implementation) and the minimal header change.
- The first installed close-header change still failed the stdio client read.
  Compared the exact reference request: it appends Connection after Cookie,
  whereas the first patch placed it before Cookie. The exact reference variant
  passed clients and traffic again. Preserved that header order with a second
  failing-then-passing TLS-peer regression. Do not claim generic HTTP order
  requirements or a proven firmware-internal cause.
- Final Docker Python 3.14 run: all 29 tests passed. The actual installed stdio
  MCP then completed client and traffic reads, preserving address aliases for
  every overlapping device and returning no raw names/IP/MAC. Original image
  retained for rollback. Long-term reliability and traffic measurement units
  remain unverified; no router configuration was changed.

## 2026-12-08 node reboot stage
- Design approved in Home Server chat; execute inline under the user's implementation authorization.
- Task 1: complete. Baseline 29/29, no skips. Physical public UI establishes form=system, operation=reboot, params.mac_list with a single selected MAC.
- Ruling: use observed firmware payload instead of generic device_id documentation — direct public UI evidence — other firmware variants remain unsupported until inspected.
- Ruling: retain one explicit reboot capability flag without a separate alias allowlist — target policy resolves fresh inventory and rejects principal/multiple/unknown nodes — enabling the flag permits all uniquely identified connected satellites.
- Pre-flight: actions, router, transport and MCP share node alias/schema and outcome values; tests cover the shared contracts.
- Task 2: initial suite 39/39. New acknowledgement regression then failed in six malformed-response subcases; strict raw acknowledgement validation added. Full final suite pending.
- Task 2: complete. 42 tests passed offline; includes real SDK encrypted reboot and a generated TLS peer proving the write endpoint sends no HTTP with the wrong certificate pin.
- Clarification: firmware/SDK write callbacks may acknowledge with a bare numeric zero status. Accept absent or empty result only with an explicit zero integer status; malformed/missing status remains uncertain.
- Final review: no confirmed Critical/Important findings. Historical docs/design.md now marked as 0.1 and linked to the approved 0.2 spec. Bare numeric-zero write acknowledgement behavior clarified and explicitly tested.
- 2026-12-08 resumed deployment: final runtime/test images built; 45/45 tests passed offline, no skips. Runtime reports 0.2.0. Previous 0.1.0 image retained.
- Production source updated with reboot disabled first; private backup created; its location is recorded only in the operator Home Server context. Password and alias key hashes unchanged.
- Task 3: deployment protocol checks passed: server version 0.2.0, six tools, reboot_disabled refusal, node inventory and client reads. Configuration enablement applied without sending a reboot.
- Ruling: keep the implementation branch and worktree without push or merge, as specified in the approved deployment plan — integration remains a separate decision.
- Final enabled inventory verified: connected satellites eligible, principal excluded. Task 3 complete; no physical reboot executed. Physical reboot remains intentionally untested until requested.


## 2026-12-11 client details
- User approved extending deco_clients and instructed inline implementation.
- Baseline: Docker image 45/45 offline. Local Python lacks SDK/cryptography; full-suite checks use Docker.
- Public firmware config/models.json and mapClients modules confirm client_list read + params.device_mac and band2_4/band5/band5_2/band6; saved-preference reads are not exposed.
- Task 1: nine tests RED then GREEN, covering projection, strict mesh/band, names, aliases, partial/ambiguous/offline state.
- Task 2: config flag test RED then implemented; final suite pending.
- Decision: preferences unavailable; names separate from identifier visibility. No new write endpoint.

- Fresh independent review: three important findings, no minors. Reproduced malformed unhashable band, invalid skipped node, and direct association to disconnected node as RED tests; corrected conservatively.
- Live staging pre-fix: protocol 0.3.0/six tools, 35 clients, 34 unique resolved nodes and one unknown; names/mesh/band projected, raw IP/MAC absent. Camera garage observed on Garage/2.4GHz/Mesh false. Saved preferences remain unavailable.

- Final: fixed all three review findings with RED->GREEN regression tests. Full final suite 58/58 offline, no skips. No deferred minors. Firmware selector and node-name decoding independently confirmed by controlled live integration.
- Installed 0.3.0 with names-only disclosure; secret file hashes unchanged, private pre-install backup retained with previous0.2.0 image. Standard run-mcp.sh initialize/tools/list/deco_clients passed: 34 named clients, aliases only, Garage camera resolved on Garage/2.4GHz/Meshfalse. No writes/reboots sent.
- Task1 complete; Task2 complete. Retain branch/worktree without push/merge; current Codex connection needs restart to replace its existing0.2 process.
