# Client details in deco_clients

User approved extending deco_clients and instructed implementation on 2026-12-11.

Expose client names using a separate operator flag without revealing MAC/IP. Preserve stable aliases and existing keys. Add current node name/id, current band, tri-state mesh_enabled, and explicit unavailable preferred_node/preferred_band fields. Names are bounded untrusted data. No changes to router settings or new write endpoints.

Use the existing allowlisted client_list read including device_mac selectors confirmed in public firmware mapClients models/controllers. Read the raw client response to retain client_mesh. Resolve valid access_host MACs directly; otherwise query each known connected node, only accept a unique match after a complete scan. Unknown/offline/ambiguous/partial results must not invent a node. Bound inventory and scan work; do not conflate saved preferences with observations. Firmware web modules expose no supported preference-read contract; mark these unavailable.

Approaches: extending deco_clients was selected over a separate details tool. Keep current Python/SDK/TLS pin and Docker packaging. Tests use synthetic inputs; physical checks are read-only. Deploy 0.3.0 with private backup and previous images retained, enable only client-name exposure. No push/merge.
