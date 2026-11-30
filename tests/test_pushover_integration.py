"""Offline contract tests against an optional real Pushover checkout."""
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import types
import unittest
from contextlib import ExitStack
from unittest.mock import patch

import push_notifications as notifications
from global_vars import Vars
from seasonal_scheduler import update_animation
from datetime import datetime
from unittest.mock import Mock


class PushoverIntegrationTests(unittest.TestCase):
    def setUp(self):
        source = os.environ.get('PUSHOVER_TEST_SOURCE')
        if not source:
            self.skipTest('Set PUSHOVER_TEST_SOURCE to the v1.0.0 pushover.py')
        stack = ExitStack()
        self.addCleanup(stack.close)
        home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.dict(os.environ, {
            'HOME': str(home), 'XDG_STATE_HOME': str(home / 'state'),
            'PUSHOVER_STORAGE': 'local', 'PUSHOVER_DEFAULT_APP': 'framepi'}, clear=True))
        for name in ('connect', 'connect_ex', 'sendto'):
            stack.enter_context(patch.object(socket.socket, name, side_effect=AssertionError('Network forbidden')))
        stack.enter_context(patch.object(socket, 'getaddrinfo', side_effect=AssertionError('DNS forbidden')))
        secrets = types.ModuleType('pushover_secrets')
        secrets.NAME_TOKENS = {'framepi': 'fake-frame'}
        secrets.APP_TOKENS = {'fake-frame': 'framepi'}
        secrets.USER_KEY = 'fake-user'
        spec = importlib.util.spec_from_file_location('pushover', Path(source).resolve())
        self.backend = importlib.util.module_from_spec(spec)
        stack.enter_context(patch.dict(sys.modules, {'pushover': self.backend, 'pushover_secrets': secrets}))
        spec.loader.exec_module(self.backend)
        stack.enter_context(patch.object(self.backend, 'PushOverUnbufferedLogger'))
        self.network = stack.enter_context(patch.object(self.backend.http.client, 'HTTPSConnection'))
        response = self.network.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"status": 1}'
        stack.enter_context(patch.object(Vars, "PUSHOVER_ENABLED", True))

    def test_success_and_duplicate_threshold(self):
        for _ in range(12):
            notifications.push_message('offline test', app_token='fake-frame')
        self.network.return_value.request.assert_called_once()
        state = json.loads(next(self.backend.metadata_directory().glob('*.json')).read_text())
        self.assertEqual(state['duplicate_message'], 11)
        self.assertEqual(state['last_message'], 'offline test')

    def test_network_failure_and_recovery(self):
        request = self.network.return_value.request
        request.side_effect = OSError('offline')
        with self.assertLogs(notifications.__name__, 'WARNING'):
            notifications.push_message('retry', app_token='fake-frame')
        self.assertFalse(list(self.backend.metadata_directory().glob('*.json')))
        request.side_effect = None
        notifications.push_message('retry', app_token='fake-frame')
        self.assertEqual(request.call_count, 2)
        self.assertTrue(list(self.backend.metadata_directory().glob('*.json')))

    def test_disabled(self):
        Vars.PUSHOVER_ENABLED = False
        notifications.push_message('disabled', app_token='fake-frame')
        self.network.assert_not_called()
        self.assertFalse(self.backend.metadata_directory().exists())

    def test_corrupt_metadata(self):
        directory = self.backend.metadata_directory()
        directory.mkdir(parents=True)
        path = directory / (self.backend.state_stem('fake-frame', 'framepi') + '.json')
        path.write_text('{')
        with self.assertLogs(notifications.__name__, 'WARNING'):
            notifications.push_message('corrupt', app_token='fake-frame')
        self.network.assert_not_called()
        self.assertEqual(path.read_text(), '{')

    def test_missing_token(self):
        notifications.push_message('missing token', app_token='')
        self.network.assert_not_called()
        self.assertFalse(self.backend.metadata_directory().exists())

    def test_animation_survives_backend_failure(self):
        controller = Mock(autoSunSetRise=True, sunriseHour=7, sunriseMinute=0,
                          sunsetHour=18, sunsetMinute=0, animate=False, seasons=None)
        self.network.return_value.request.side_effect = OSError('offline')
        with self.assertLogs(notifications.__name__, 'WARNING'):
            update_animation(controller, datetime(2026, 11, 29, 20), 'fake-frame')
        controller.setAnimation.assert_called_once_with(True)
        self.network.return_value.request.assert_called_once()
