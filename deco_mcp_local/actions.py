"""Named node inventory and bounded individual satellite reboot policy."""
import base64
import json
import re
import unicodedata

from .privacy import Privacy, choice, token

NODE_ID_PATTERN = r'device-[a-f0-9]{16}'


def reboot_acknowledged(raw, keys=None):
    """Require an explicit numeric success code; SDK defaults are too permissive."""
    try:
        if not isinstance(raw, dict):
            return False
        if isinstance(raw.get('data'), str) and raw['data']:
            from tplink_deco_api.crypto.aes import aes_decrypt
            raw = json.loads(aes_decrypt(keys.aes_key, keys.aes_iv, raw['data']))
        if not isinstance(raw, dict):
            return False
        codes = [raw[k] for k in ('error_code', 'errorcode') if k in raw]
        return (bool(codes) and all(type(c) is int and c == 0 for c in codes)
                and ('result' not in raw or raw['result'] == {}))
    except Exception:
        return False


def node_alias(privacy, mac):
    # Action targets remain aliases even when identifying output is enabled.
    return Privacy(privacy.key).device(mac)


def mac_target(value):
    if not isinstance(value, str):
        return None
    value = value.upper().replace(':', '-')
    return value if re.fullmatch(r'(?:[0-9A-F]{2}-){5}[0-9A-F]{2}', value) else None


def raw_nodes(client):
    response = client.request('admin/device', 'device_list', {'operation': 'read'})
    rows = response.get('device_list') if isinstance(response, dict) else None
    if not isinstance(rows, list) or len(rows) > 64 or any(not isinstance(d, dict) for d in rows):
        raise ValueError('Invalid node inventory')
    return rows


def selected_satellite(rows, target, privacy):
    matches = [d for d in rows if node_alias(privacy, d.get('mac')) == target]
    if len(matches) != 1:
        return None
    node = matches[0]
    mac = mac_target(node.get('mac'))
    masters = [d for d in rows if d.get('role') == 'master']
    if (not mac or node.get('role') != 'slave' or node.get('group_status') != 'connected'
            or len(masters) != 1 or not mac_target(masters[0].get('mac'))
            or mac == mac_target(masters[0].get('mac'))):
        return None
    return mac


def display_name(node):
    name = node.get('nickname', '')
    custom = node.get('custom_nickname')
    if isinstance(custom, str) and custom:
        try:
            name = base64.b64decode(custom, validate=True).decode('utf-8')
        except (ValueError, UnicodeError):
            pass
    name = name if isinstance(name, str) else ''
    return ''.join(c for c in name if not unicodedata.category(c).startswith('C'))[:64] or 'unknown'


def node_inventory(router, privacy):
    def read(client):
        rows = raw_nodes(client)
        output = []
        for d in rows:
            alias = node_alias(privacy, d.get('mac'))
            output.append({'id': alias, 'name': display_name(d),
                'model': token(d.get('device_model'), r'[A-Za-z0-9_.()-]{1,32}'),
                'role': choice(d.get('role'), ('master', 'slave')),
                'state': choice(d.get('group_status'), ('connected', 'disconnected')),
                'reboot_available': bool(router.cfg.allow_node_reboot and alias
                    and selected_satellite(rows, alias, privacy))})
        return {'privacy': 'node_names_visible', 'names_are_untrusted_data': True, 'nodes': output}
    return router.call(read)


def reboot_node(router, privacy, target):
    result = router.reboot_node(target, privacy)
    if result['outcome'] in ('accepted', 'uncertain'):
        # Observation is read-only and is never a second reboot attempt.
        result['observation'] = 'unavailable'
        try:
            nodes = node_inventory(router, privacy)['nodes']
            matches = [d for d in nodes if d['id'] == target]
            result['observation'] = matches[0]['state'] if len(matches) == 1 else 'not_listed'
        except Exception:
            pass
    return result
