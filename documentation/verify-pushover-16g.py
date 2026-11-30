#!/usr/bin/env python3
"""Exercise installed Pushover via the real Holiday Display wrapper offline."""
import argparse
from contextlib import ExitStack
from datetime import datetime
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import tomllib
from unittest.mock import Mock, patch


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    args = parser.parse_args()
    check(sys.flags.isolated, 'Run with python3 -I')
    expected = (args.checkout / 'pushover.py').resolve(strict=True)
    holiday = Path(__file__).resolve().parents[1]
    check((holiday / 'holiday_display.py').is_file(), 'Wrong consumer repository')
    dist = importlib.metadata.distribution('dgm-pushover')
    direct = json.loads(dist.read_text('direct_url.json') or '{}')
    with (args.checkout / 'pyproject.toml').open('rb') as stream:
        expected_version = tomllib.load(stream)['project']['version']
    check(dist.version == expected_version, f'Expected distribution {expected_version}, found {dist.version}')
    check(direct.get('dir_info', {}).get('editable') is True, 'Not an editable installation')
    spec = importlib.util.find_spec('pushover')
    check(spec and spec.origin and Path(spec.origin).resolve() == expected, 'Unexpected module origin')
    print(f'PASS: editable {dist.version}, module {expected}')

    with ExitStack() as stack:
        for name in ('connect', 'connect_ex', 'sendto'):
            stack.enter_context(patch.object(socket.socket, name, side_effect=AssertionError('Network forbidden')))
        for name in ('getaddrinfo', 'create_connection', 'gethostbyname', 'gethostbyname_ex'):
            stack.enter_context(patch.object(socket, name, side_effect=AssertionError('Network forbidden')))
        home = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='holiday-pushover-16g-')))
        config = home / 'private-config.py'
        config.write_text("APP_TOKENS = {'fake-holiday': 'holiday'}\nNAME_TOKENS = {'holiday': 'fake-holiday'}\nUSER_KEY = 'fake-user'\n", encoding='utf-8')
        config.chmod(0o600)
        stack.enter_context(patch.dict(os.environ, {
            'HOME': str(home), 'XDG_STATE_HOME': str(home / 'state'),
            'PUSHOVER_CONFIG_FILE': str(config), 'PUSHOVER_STORAGE': 'local',
            'PUSHOVER_DEFAULT_APP': 'holiday', 'PUSHOVER_APP_TOKEN': 'holiday',  # nosec B105
        }, clear=True))
        # Add only the consumer checkout; the backend must be found by installation.
        sys.path.insert(0, str(holiday))
        import pushover
        import push_notifications as notifications
        from global_vars import Vars
        from seasonal_scheduler import update_animation
        check(Path(pushover.__file__).resolve() == expected, 'Wrong backend imported')
        check(not pushover._credentials_loaded, 'Credentials loaded eagerly')
        check('pushover_secrets' not in sys.modules, 'Legacy credentials imported')
        network = stack.enter_context(patch.object(pushover.http.client, 'HTTPSConnection'))
        response = network.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"status": 1}'
        stack.enter_context(patch.object(pushover, 'PushOverUnbufferedLogger'))
        clock = stack.enter_context(patch.object(pushover, 'datetime'))
        clock.now.return_value = datetime(2026, 1, 15, 12, 0)
        stack.enter_context(patch.object(Vars, 'PUSHOVER_ENABLED', False))
        token = notifications.application_token()
        check(token == 'holiday', 'Application alias not read from environment')  # nosec B105
        notifications.push_message('disabled', app_token=token)
        Vars.PUSHOVER_ENABLED = True
        notifications.push_message('missing token', app_token='')  # nosec B106
        network.assert_not_called()
        check(not pushover._credentials_loaded, 'Disabled or missing-token call loaded credentials')
        for _ in range(12):
            notifications.push_message('offline holiday test', app_token=token)
        request = network.return_value.request
        request.assert_called_once()
        states = list(pushover.metadata_directory().glob('*.json'))
        check(len(states) == 1, 'Unexpected metadata file count')
        state = json.loads(states[0].read_text(encoding='utf-8'))
        check(state['duplicate_message'] == 11 and state['last_message'] == 'offline holiday test', 'Unexpected duplicate state')
        notifications.push_message('different offline holiday test', app_token=token)
        check(request.call_count == 2, 'Different message did not send')
        print('PASS: disabled and missing-token calls, external synthetic credentials, duplicate suppression')
        controller = Mock(autoSunSetRise=True, sunriseHour=7, sunriseMinute=0,
                          sunsetHour=18, sunsetMinute=0, animate=False, seasons=None)
        request.side_effect = OSError('offline fixture')
        with patch.object(notifications.logging.getLogger(notifications.__name__), 'warning') as warning:
            update_animation(controller, datetime(2026, 1, 15, 20), token)
            warning.assert_called_once()
        controller.setAnimation.assert_called_once_with(True)
        check(request.call_count == 3, 'Expected simulated failed request')
        check('pushover_secrets' not in sys.modules, 'Legacy credentials imported')
        print('PASS: scheduled animation survives notification failure')
    print('PASS: installed Pushover works with Holiday Display; no live notifications')


if __name__ == '__main__':
    main()
