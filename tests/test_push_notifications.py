import unittest
from unittest.mock import Mock, patch
from global_vars import Vars
from push_notifications import application_token, push_message


class NotificationTests(unittest.TestCase):
    def test_token(self):
        with patch.dict('os.environ', {}, clear=True):
            self.assertEqual(application_token(), '')
        with patch.dict('os.environ', {'PUSHOVER_APP_TOKEN': 'test'}):
            self.assertEqual(application_token(), 'test')

    def test_disabled_or_missing_token(self):
        with patch('push_notifications.import_module') as load:
            for enabled, token in [(False, 'test'), (True, '')]:
                with patch.object(Vars, 'PUSHOVER_ENABLED', enabled):
                    self.assertIsNone(push_message('message', app_token=token))
            load.assert_not_called()

    def test_success_and_failures(self):
        backend = Mock()
        with patch.object(Vars, 'PUSHOVER_ENABLED', True), patch('push_notifications.import_module', return_value=backend) as load:
            self.assertIs(push_message('message', app_token='test'), backend.pushMessage.return_value)
            backend.pushMessage.assert_called_once_with('message', app_token='test', exit_too_many_duplicates=False)
            for error in [OSError('private'), SystemExit(123), SystemExit(213), SystemExit(255)]:
                backend.pushMessage.side_effect = error
                with self.assertLogs('push_notifications', 'WARNING') as logs:
                    self.assertIsNone(push_message('message', app_token='test'))
                self.assertNotIn('private', str(logs.output))
            backend.pushMessage.side_effect = KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                push_message('message', app_token='test')
            load.side_effect = ImportError
            with self.assertLogs('push_notifications', 'WARNING'):
                self.assertIsNone(push_message('message', app_token='test'))
