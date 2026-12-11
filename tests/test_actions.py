"""Individual reboot contract; only synthetic peers and identities."""
import json
import os
import unittest
from unittest.mock import patch

from deco_mcp_local.config import Config, ConfigError
from deco_mcp_local.privacy import Privacy
from deco_mcp_local.router import Router
from deco_mcp_local.router import guard_request
from deco_mcp_local.tools import QueryService, ArgumentError
from deco_mcp_local.server import App
from deco_mcp_local.transport import PinnedTransport, TransportError

SAT = '02-00-00-00-00-02'
MAIN = '02-00-00-00-00-01'


def inventory():
    return [{'mac': MAIN, 'role': 'master', 'nickname': 'Dining',
             'device_model': 'X20', 'group_status': 'connected'},
            {'mac': SAT, 'role': 'slave', 'nickname': 'custom',
             'custom_nickname': 'R2FyYWdl', 'device_model': 'M5',
             'group_status': 'connected', 'inet_status': 'online'}]


class Peer:
    rows = None
    writes = []
    failure = None
    response = {}
    ack = {'error_code': 0, 'result': {}}

    def __init__(self, *args, **kwargs):
        pass

    def login(self):
        pass

    def logout(self):
        pass

    def request(self, path, form, data):
        if data['operation'] == 'read':
            return {'device_list': self.rows}
        self.writes.append((path, form, data))
        self._transport.reboot_response = self.ack
        if self.failure:
            raise self.failure
        return self.response


class ActionTests(unittest.TestCase):
    def setUp(self):
        Peer.rows, Peer.writes, Peer.failure, Peer.response = inventory(), [], None, {}
        Peer.ack = {'error_code': 0, 'result': {}}
        self.privacy = Privacy(b'a' * 32)
        self.alias = self.privacy.device(SAT)
        self.cfg = Config('10.23.4.1', 'a' * 64, 'secret', b'a' * 32)
        self.sdk = patch('tplink_deco_api.DecoClient', Peer)
        self.sdk.start()
        self.addCleanup(self.sdk.stop)

    def service(self, enabled=True):
        from dataclasses import replace
        router = Router(replace(self.cfg, allow_node_reboot=enabled))
        return QueryService(router, self.privacy)

    def test_nodes_have_names_stable_aliases_and_no_addresses(self):
        result = self.service().call('deco_nodes', {})
        node = next(n for n in result['nodes'] if n['id'] == self.alias)
        self.assertEqual(node['name'], 'Garage')
        self.assertTrue(node['reboot_available'])
        self.assertFalse(next(n for n in result['nodes'] if n['role'] == 'master')['reboot_available'])
        for sensitive in [SAT, MAIN, '10.23.', 'secret', 'custom_nickname']:
            self.assertNotIn(sensitive, json.dumps(result))

    def test_single_satellite_uses_firmware_payload_and_reports_only_acceptance(self):
        result = self.service().call('deco_reboot_node', {'node_id': self.alias})
        self.assertEqual(Peer.writes, [('admin/device', 'system',
            {'operation': 'reboot', 'params': {'mac_list': [{'mac': SAT}]}})])
        self.assertEqual(result['outcome'], 'accepted')
        self.assertEqual(result['node_id'], self.alias)
        self.assertFalse(result['reboot_verified'])
        self.assertEqual(result['observation'], 'connected')
        self.assertNotIn(SAT, json.dumps(result))

    def test_disabled_reboot_does_not_login(self):
        with patch.object(Peer, 'login') as login:
            result = self.service(False).call('deco_reboot_node', {'node_id': self.alias})
        self.assertEqual(result['outcome'], 'refused')
        login.assert_not_called()
        self.assertEqual(Peer.writes, [])

    def test_missing_unknown_main_duplicate_role_and_offline_are_refused(self):
        cases = [([], self.alias), (inventory(), 'device-' + '0' * 16),
                 (inventory(), self.privacy.device(MAIN)),
                 (inventory() + [inventory()[1]], self.alias),
                 ([inventory()[1] | {'role': 'unknown'}], self.alias),
                 ([inventory()[1] | {'group_status': 'disconnected'}], self.alias)]
        for rows, target in cases:
            with self.subTest(rows=rows, target=target):
                Peer.rows, Peer.writes = rows, []
                result = self.service().call('deco_reboot_node', {'node_id': target})
                self.assertEqual(result['outcome'], 'refused')
                self.assertEqual(Peer.writes, [])

    def test_invalid_targets_and_extra_arguments_never_login(self):
        cases = [{}, {'node_id': ''}, {'node_id': 'all'}, {'node_id': 'default'},
                 {'node_id': SAT}, {'node_id': [self.alias]},
                 {'node_id': self.alias, 'force': True}]
        with patch.object(Peer, 'login') as login:
            for args in cases:
                with self.subTest(args=args), self.assertRaises(ArgumentError):
                    self.service().call('deco_reboot_node', args)
        login.assert_not_called()

    def test_timeout_and_unexpected_ack_are_uncertain_without_retry(self):
        for failure, response in [(TimeoutError('secret'), {}), (None, {'unexpected': True})]:
            with self.subTest(failure=failure):
                Peer.failure, Peer.response, Peer.writes = failure, response, []
                result = self.service().call('deco_reboot_node', {'node_id': self.alias})
                self.assertEqual(result['outcome'], 'uncertain')
                self.assertEqual(len(Peer.writes), 1)
                self.assertFalse(result['reboot_verified'])
                self.assertNotIn('secret', json.dumps(result))

    def test_node_names_are_bounded_untrusted_data(self):
        Peer.rows[1]['custom_nickname'] = ''
        Peer.rows[1]['nickname'] = 'Garage\x00\n' + 'x' * 100
        result = self.service().call('deco_nodes', {})
        name = next(n for n in result['nodes'] if n['id'] == self.alias)['name']
        self.assertLessEqual(len(name), 64)
        self.assertNotIn('\x00', name)
        self.assertNotIn('\n', name)

    def test_catalog_marks_reboot_as_write_and_requires_target(self):
        app = App(self.service())
        tools = app.handle({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'})['result']['tools']
        reboot = next(t for t in tools if t['name'] == 'deco_reboot_node')
        self.assertFalse(reboot['annotations']['readOnlyHint'])
        self.assertFalse(reboot['annotations']['idempotentHint'])
        self.assertTrue(reboot['annotations']['destructiveHint'])
        self.assertEqual(reboot['inputSchema']['required'], ['node_id'])
        app = App(self.service(False))
        r = app.handle({'jsonrpc':'2.0','id':2,'method':'tools/call',
            'params':{'name':'deco_reboot_node','arguments':{'node_id':self.alias}}})
        self.assertTrue(r['result']['isError'])

    def test_transport_system_endpoint_requires_explicit_capability(self):
        url = 'https://10.23.4.1/cgi-bin/luci/;stok=aabb/admin/device?form=system'
        t = PinnedTransport('10.23.4.1', 'a' * 64)
        with self.assertRaises(TransportError):
            t._path(url)
        t.allow_node_reboot = True
        self.assertIn('form=system', t._path(url))
        for form in ['factory', 'reboot', 'system&form=factory']:
            with self.assertRaises(TransportError):
                t._path(url.replace('form=system', 'form=' + form))

    def test_guard_accepts_only_exact_single_target_and_no_other_operation(self):
        payload = {'operation': 'reboot', 'params': {'mac_list': [{'mac': SAT}]}}
        guard_request('admin/device', 'system', payload, SAT)
        bad = [payload | {'operation': 'write'}, payload | {'operation': 'factory'},
               payload | {'extra': True},
               {'operation': 'reboot', 'params': {}},
               {'operation': 'reboot', 'params': {'mac_list': []}},
               {'operation': 'reboot', 'params': {'mac_list': [{'mac': MAIN}]}},
               {'operation': 'reboot', 'params': {'mac_list': [{'mac': SAT}, {'mac': MAIN}]}}]
        for request in bad:
            with self.subTest(request=request), self.assertRaises(ValueError):
                guard_request('admin/device', 'system', request, SAT)
        with self.assertRaises(ValueError):
            guard_request('admin/device', 'system', payload)

    def test_missing_malformed_or_error_ack_is_not_claimed_as_accepted(self):
        for ack in [{}, {'result': {}}, {'error_code': False}, {'error_code': '0'},
                    {'error_code': 1}, {'error_code': 0, 'result': []}]:
            with self.subTest(ack=ack):
                Peer.ack, Peer.writes = ack, []
                result = self.service().call('deco_reboot_node', {'node_id': self.alias})
                self.assertEqual(result['outcome'], 'uncertain')
                self.assertEqual(len(Peer.writes), 1)

    def test_bare_explicit_zero_status_is_a_supported_write_ack(self):
        Peer.ack = {'error_code': 0}
        result = self.service().call('deco_reboot_node', {'node_id': self.alias})
        self.assertEqual(result['outcome'], 'accepted')
        self.assertEqual(len(Peer.writes), 1)
        self.assertFalse(result['reboot_verified'])

    def test_failed_followup_does_not_mask_acknowledgement_or_repeat_write(self):
        with patch('deco_mcp_local.actions.node_inventory', side_effect=TimeoutError('private')):
            result = self.service().call('deco_reboot_node', {'node_id': self.alias})
        self.assertEqual(result['outcome'], 'accepted')
        self.assertEqual(result['observation'], 'unavailable')
        self.assertEqual(len(Peer.writes), 1)
        self.assertNotIn('private', json.dumps(result))

    def test_sdk_guard_rejects_a_second_write_in_the_same_session(self):
        def attempt(client):
            client._allowed_reboot_mac = SAT
            payload = {'operation': 'reboot', 'params': {'mac_list': [{'mac': SAT}]}}
            client.request('admin/device', 'system', payload)
            with self.assertRaises(ValueError):
                client.request('admin/device', 'system', payload)
        self.service().router.call(attempt)
        self.assertEqual(len(Peer.writes), 1)


if __name__ == '__main__':
    unittest.main()
