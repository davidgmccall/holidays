"""Optional notifications must never interrupt display maintenance."""
from importlib import import_module
import logging
import os

from global_vars import Vars


def application_token():
    return os.environ.get('PUSHOVER_APP_TOKEN', '')


def push_message(message, *, app_token):
    if not Vars.PUSHOVER_ENABLED or not app_token:
        return None
    try:
        backend = import_module('pushover')
        return backend.pushMessage(message, app_token=app_token,
                                   exit_too_many_duplicates=False)
    except (Exception, SystemExit):
        logging.getLogger(__name__).warning('Unable to send Pushover notification')
        return None
