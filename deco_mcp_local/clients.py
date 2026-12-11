"""Read-only projection of firmware client data. Names are untrusted data."""
import base64
import binascii
import time
from .privacy import choice

MAX_CLIENTS = 2048
MAX_SCAN_NODES = 8
SCAN_SECONDS = 90
BANDS = {'band2_4': '2.4GHz', 'band5': '5GHz', 'band5_2': '5GHz', 'band6': '6GHz'}

def mac(value):
    import re
    value = str(value or '').upper().replace('-', ':')
    return value if re.fullmatch(r'(?:[0-9A-F]{2}:){5}[0-9A-F]{2}', value) else None

def read_clients(deco, selector='default'):
    result = deco.request('admin/client', 'client_list',
                          {'operation': 'read', 'params': {'device_mac': selector}})
    rows = result.get('client_list') if isinstance(result, dict) else None
    if not isinstance(rows, list) or len(rows) > MAX_CLIENTS or any(not isinstance(r, dict) for r in rows):
        raise ValueError('Invalid client list')
    return rows

def decoded_name(value, privacy):
    if not (privacy.reveal or privacy.reveal_names) or not isinstance(value, str) or len(value) > 4096:
        return None
    try:
        text = base64.b64decode(value, validate=True).decode('utf-8')
    except (ValueError, UnicodeError, binascii.Error):
        return None
    return ''.join(ch for ch in text if ch.isprintable())[:64]

def node_label(node, privacy):
    if not (privacy.reveal or privacy.reveal_names):
        return None
    value = getattr(node, 'custom_nickname', None) or getattr(node, 'nickname', '')
    return ''.join(c for c in str(value) if c.isprintable())[:64]

def client_inventory(deco, privacy, args):
    rows = read_clients(deco)
    rows = [r for r in rows if mac(r.get('mac')) and (not args.get('online_only') or r.get('online') is True)]
    rows.sort(key=lambda r: privacy.device(r['mac']))
    offset, limit = args.get('offset', 0), args.get('limit', 25)
    page = rows[offset:offset + limit]
    # Do not inspect nodes for empty pages or offline/unknown clients.
    needs_nodes = any(r.get('online') is True for r in page)
    nodes_raw = deco.get_device_list() if needs_nodes else []
    nodes = {}
    duplicate_nodes = set()
    for n in nodes_raw[:64]:
        key = mac(getattr(n, 'mac', None))
        if not key: continue
        if key in nodes: duplicate_nodes.add(key)
        nodes[key] = n
    for key in duplicate_nodes: nodes.pop(key, None)
    connected = {key for key, n in nodes.items() if getattr(n, 'group_status', None) in ('connected', 'online')}
    unresolved = {mac(r['mac']) for r in page if r.get('online') is True and mac(r.get('access_host')) not in connected}
    memberships = {key: set() for key in unresolved}
    # Only uniquely identified connected nodes can be scanned. Excluded or failed
    # nodes make the scan partial, so absence never becomes false certainty.
    scan_nodes = [key for key, n in nodes.items() if getattr(n, 'group_status', None) in ('connected', 'online')]
    complete = not duplicate_nodes and len(nodes_raw) <= 64 and len(scan_nodes) == len(nodes) == len(nodes_raw)
    deadline = time.monotonic() + SCAN_SECONDS
    transport = getattr(deco, '_transport', None)
    original_timeout = getattr(transport, 'timeout', None)
    try:
        if unresolved:
            if len(scan_nodes) > MAX_SCAN_NODES: complete = False
            for key in scan_nodes[:MAX_SCAN_NODES]:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    complete = False; break
                if original_timeout is not None:
                    transport.timeout = max(0.1, min(original_timeout, 15, remaining))
                try:
                    for r in read_clients(deco, key):
                        cmac = mac(r.get('mac'))
                        if cmac in memberships and r.get('online') is True:
                            memberships[cmac].add(key)
                except Exception:
                    complete = False  # never expose exception/credentials
    finally:
        if original_timeout is not None: transport.timeout = original_timeout
    output = []
    for r in page:
        online = r.get('online') if type(r.get('online')) is bool else None
        current = None
        status = 'offline' if online is False else 'unknown'
        if online is True:
            direct = mac(r.get('access_host'))
            if direct in connected:
                current, status = direct, 'resolved'
            else:
                found = memberships.get(mac(r['mac']), set())
                if len(found) > 1: status = 'ambiguous'
                elif not complete: status = 'partial'
                elif len(found) == 1: current, status = next(iter(found)), 'resolved'
        entry = {'id': privacy.device(r['mac']), 'address': privacy.address(r.get('ip')),
                 'online': online, 'node': privacy.device(current),
                 'node_name': node_label(nodes[current], privacy) if current else None,
                 'node_status': status, 'node_source': 'access_host' if current and mac(r.get('access_host')) == current else 'per_node_scan' if current else None,
                 'connection': choice(r.get('wire_type') or r.get('connection_type'), ('wired', 'wireless', 'ethernet', 'wifi')),
                 'current_band': BANDS.get(r.get('connection_type')) if online is True and isinstance(r.get('connection_type'), str) else None,
                 'mesh_enabled': r.get('client_mesh') if type(r.get('client_mesh')) is bool else None,
                 'preferred_node': None, 'preferred_band': None,
                 'preferences_status': 'unavailable',
                 'preferences_reason': 'not_exposed_by_supported_firmware_api'}
        if privacy.reveal or privacy.reveal_names:
            entry['name'] = decoded_name(r.get('name'), privacy)
        output.append(entry)
    return {'privacy': 'identifiers_visible' if privacy.reveal else 'names_visible_identifiers_pseudonymized' if privacy.reveal_names else 'pseudonymized',
            'names_are_untrusted_data': True, 'node_observation_is_atomic': False,
            'total': len(rows), 'clients': output,
            'next_offset': offset + limit if offset + limit < len(rows) else None}
