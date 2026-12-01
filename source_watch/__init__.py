"""Watch application sources and request orderly process replacement."""
from importlib import metadata
import json
import logging
import os
from pathlib import Path
import socket
import stat
import sys
import time
from urllib.parse import unquote, urlsplit
from tkinter import TclError

from source_monitor import SourceMonitor

from push_notifications import application_token, push_message


# Explicit application scope: do not watch private files or arbitrary root scripts.
ROOT_FILES = (
    'color.py', 'common_factors.py', 'display.py', 'drawing_tools.py',
    'element_editor.py', 'holiday_display.py', 'legacy_import.py',
    'list_button_box.py', 'playback_completion.py', 'playlist_json.py',
    'print_exception.py', 'push_notifications.py', 'regexp.py',
    'seasonal_scheduler.py', 'seasons.py', 'shift_image.py', 'time_utils.py',
    'undo_history.py', 'weather.py',
)
PACKAGES = ('dialog', 'element', 'global_vars', 'load_hol_json', 'source_watch',
            'syncer', 'transition')
INTERVAL_SECONDS = 5
SETTLE_SECONDS = 10


def editable_root(distribution):
    """Return a local PEP 610 editable checkout, never a wheel's install tree."""
    try:
        raw = metadata.distribution(distribution).read_text('direct_url.json')
        if raw is None:
            return None
        info = json.loads(raw)
        if not isinstance(info, dict):
            raise ValueError('invalid direct URL metadata')
        directory = info.get('dir_info', {})
        if not isinstance(directory, dict):
            raise ValueError('invalid directory metadata')
        if directory.get('editable') is not True:
            return None
        url = urlsplit(info['url'])
        if (url.scheme != 'file' or url.netloc not in ('', 'localhost')
                or not url.path.startswith('/') or url.query or url.fragment):
            raise ValueError('expected local editable file URL')
        path = unquote(url.path, errors='strict')
        if '\x00' in path:
            raise ValueError('invalid editable path')
        return Path(path).resolve()
    except metadata.PackageNotFoundError:
        return None
    except (OSError, RuntimeError, KeyError, TypeError, ValueError, AttributeError):
        logging.warning('Unable to read editable source metadata for %s', distribution)
        return None


class SourceWatch:
    """Coordinate independent Tk polling across application and dependency roots."""

    def __init__(self, root, project_root, *, on_change=None, season_path=None, clock=None):
        self.root = root
        self.clock = time.monotonic if clock is None else clock
        self.pending = set()
        self.last_change = None
        self.source_roots = {'': Path(project_root).resolve()}
        self.monitor = SourceMonitor(
            self.source_roots[''], root_suffixes=(), extra_files=ROOT_FILES,
            directories=dict.fromkeys(PACKAGES, '.py'),
            exclude_names=('pushover_secrets.py',),
            check_interval=INTERVAL_SECONDS, settle_time=0, clock=self.clock,
        )
        self.season_monitor = None
        self.season_path = None
        if season_path is not None:
            self.season_path = Path(season_path).absolute()
            season = self.season_path.resolve()
            self.source_roots['seasons'] = season.parent
            self.season_monitor = SourceMonitor(
                season.parent, root_suffixes=(), extra_files=(season.name,),
                check_interval=INTERVAL_SECONDS, settle_time=0, clock=self.clock,
            )
        self.dependencies = []
        for name, files, directories in (
            ('dgm-pushover', ('pushover.py',), {}),
            ('dgm-source-monitor', (), {'source_monitor': '.py'}),
        ):
            checkout = editable_root(name)
            if checkout is not None:
                self.source_roots[name] = checkout
                self.dependencies.append((name, SourceMonitor(
                    checkout, root_suffixes=(), extra_files=files,
                    directories=directories, exclude_names=('pushover_secrets.py',),
                    check_interval=INTERVAL_SECONDS, settle_time=0, clock=self.clock,
                )))
        self.on_change = on_change
        self.job = None
        self.active = False

    def __enter__(self):
        self.active = True
        self.pending.clear()
        self.last_change = None
        self.poll()
        return self

    def poll(self):
        self.job = None
        if not self.active:
            return
        monitors = [('', self.monitor)]
        if self.season_monitor is not None:
            monitors.append(('seasons', self.season_monitor))
        monitors.extend(self.dependencies)
        failed = False
        changed = []
        for label, monitor in monitors:
            result = self._poll_monitor(monitor)
            if result is None:
                failed = True
            else:
                changed.extend((label, name) for name in result)
        self.pending.update(changed)
        now = self.clock()
        if failed:
            # No restart until every root has recovered and settled together.
            self.last_change = None
        elif changed or self.last_change is None:
            self.last_change = now
        elif self.pending and now - self.last_change >= SETTLE_SECONDS:
            paths = tuple(sorted(f'{label}: {name}' if label else name
                                 for label, name in self.pending))
            if self.on_change is None:
                self.pending.clear()
                logging.warning('Settled source changes (observation only): %s',
                                ', '.join(paths))
            elif not self._season_available():
                self.last_change = now
                logging.warning('Source restart skipped: active seasons file unavailable')
            elif self._validate_changes():
                self.pending.clear()
                logging.warning('Settled source changes: %s', ', '.join(paths))
                self.on_change(paths)
            else:
                # Retain the entire batch and retry after another quiet interval.
                self.last_change = now
        self.job = self.root.after(INTERVAL_SECONDS * 1000, self.poll)

    def _validate_changes(self):
        """Check syntax without importing code or writing bytecode caches."""
        for label, name in sorted(self.pending):
            path = self.source_roots[label] / name
            try:
                if label == 'seasons':
                    # Validate the actual configured path, including its current target.
                    with self.season_path.open('rb') as stream:
                        if not isinstance(json.load(stream), dict):
                            raise ValueError('expected a seasons object')
                    continue
                try:
                    mode = path.lstat().st_mode
                except FileNotFoundError:
                    # A removed optional nested module can be intentional. Root
                    # scripts and package initializers are conservatively required.
                    if '/' not in name or path.name == '__init__.py':
                        raise
                    continue
                if not stat.S_ISREG(mode) or path.resolve() != path:
                    raise ValueError('not a regular source file')
                compile(path.read_bytes(), str(path), 'exec', dont_inherit=True)
            except (OSError, ValueError, SyntaxError, RuntimeError) as exc:
                logging.warning('Source restart deferred: %s (%s)', path, type(exc).__name__)
                return False
        return True

    def _season_available(self):
        if self.season_path is None:
            return True
        try:
            return self.season_path.is_file()
        except OSError:
            return False

    @staticmethod
    def _poll_monitor(monitor):
        try:
            return monitor.poll()
        except OSError as exc:
            logging.warning('Source monitor scan failed; will retry: %s', exc)
            return None

    def __exit__(self, exc_type, exc_value, traceback):
        self.active = False
        if self.job is not None:
            job, self.job = self.job, None
            try:
                self.root.after_cancel(job)
            except TclError:
                logging.warning('Unable to cancel source monitor callback')


class RestartRequest:
    """Request cleanup once, then replace the process outside the Tk loop."""

    def __init__(self, controller, entrypoint, args):
        self.controller = controller
        self.argv = [sys.executable, str(entrypoint), *args]
        self.pending = ()
        self.failed = False

    def request(self, changed):
        if (self.pending or self.failed
                or getattr(self.controller, '_shutting_down', False)
                or getattr(self.controller, '_shutdown_requested', False)):
            return
        try:
            self.controller.quit()
        except Exception:
            self.failed = True
            logging.exception('Source restart cancelled: display cleanup failed')
        else:
            self.pending = changed

    def finish(self):
        """Called only after normal mainloop return and Tk destruction."""
        if self.failed:
            return 1
        if not self.pending:
            return None
        changed, self.pending = self.pending, ()
        push_message(f'{socket.gethostname()} Restarting since source changed: '
                     + ', '.join(changed), app_token=application_token())
        try:
            # Intentional replacement with the same interpreter and arguments.
            os.execv(self.argv[0], self.argv)  # nosec B606
        except OSError:
            logging.exception('Unable to restart Holiday Display')
            return 1
