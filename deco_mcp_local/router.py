"""Constrain SDK calls to reads and one explicitly selected satellite reboot."""
import re

from .transport import PinnedTransport, READ_ENDPOINTS
from .actions import NODE_ID_PATTERN, raw_nodes, selected_satellite, mac_target, reboot_acknowledged


def guard_request(path, form, data, reboot_mac=None):
    if (path == 'admin/device' and form == 'system' and reboot_mac
            and mac_target(reboot_mac) == reboot_mac
            and data == {'operation': 'reboot', 'params': {'mac_list': [{'mac': reboot_mac}]}}):
        return
    if (not isinstance(data, dict) or READ_ENDPOINTS.get((path, form)) is None
            or data.get('operation') != READ_ENDPOINTS[(path, form)]):
        raise ValueError('Only supported read operations are permitted')


class Router:
    def __init__(self, cfg):
        self.cfg = cfg

    def call(self, fn):
        return self._call(fn)

    def _call(self, fn):
        from tplink_deco_api import DecoClient

        class ReadClient(DecoClient):
            _allowed_reboot_mac = None
            _reboot_attempted = False

            def request(self, path, form, data):
                guard_request(path, form, data,
                    None if self._reboot_attempted else self._allowed_reboot_mac)
                if path == 'admin/device' and form == 'system':
                    self._reboot_attempted = True
                    response = super().request(path, form, data)
                    session = getattr(self, '_session', None)
                    if not reboot_acknowledged(self._transport.reboot_response, getattr(session, 'keys', None)):
                        raise ValueError('Unverified reboot acknowledgement')
                    return response
                return super().request(path, form, data)

            def request_list(self, path, form, data):
                guard_request(path, form, data)
                return super().request_list(path, form, data)

        client = ReadClient(self.cfg.host, 'admin', self.cfg.password, timeout=self.cfg.timeout)
        # Private SDK integration intentionally pinned to 2.1.1; integration
        # tests verify login + encrypted replies using that actual SDK.
        client._transport = PinnedTransport(self.cfg.host, self.cfg.pin, self.cfg.timeout)
        try:
            client.login()
            return fn(client)
        finally:
            # SDK logout invalidates local state; it does not revoke the router
            # session remotely. Never claim a server-side logout has occurred.
            client.logout()

    def reboot_node(self, target, privacy):
        base = {'node_id': target, 'reboot_verified': False}
        if not self.cfg.allow_node_reboot:
            return base | {'outcome': 'refused', 'reason': 'reboot_disabled'}
        if not isinstance(target, str) or not re.fullmatch(NODE_ID_PATTERN, target):
            return base | {'outcome': 'refused', 'reason': 'invalid_target'}

        def execute(client):
            mac = selected_satellite(raw_nodes(client), target, privacy)
            if mac is None:
                return base | {'outcome': 'refused', 'reason': 'target_not_unique_connected_satellite'}
            client._allowed_reboot_mac = mac
            client._transport.allow_node_reboot = True
            try:
                response = client.request('admin/device', 'system',
                    {'operation': 'reboot', 'params': {'mac_list': [{'mac': mac}]}})
            except Exception:
                return base | {'outcome': 'uncertain', 'reason': 'acknowledgement_unavailable_do_not_retry'}
            finally:
                client._transport.allow_node_reboot = False
            # The raw reply is checked above as well as parsed by the SDK.
            # Only the known empty success result is accepted in this first stage.
            if response != {}:
                return base | {'outcome': 'uncertain', 'reason': 'unexpected_acknowledgement_do_not_retry'}
            return base | {'outcome': 'accepted', 'reason': 'command_acknowledged_observe_node_before_any_further_action'}

        return self._call(execute)
