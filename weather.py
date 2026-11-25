"""Nonblocking sunrise/sunset refresh; workers never access Tkinter."""
import logging
import os
from time_utils import utc_from_timestamp
from queue import Empty, Queue
from threading import Thread

import requests


def fetch_sun_times():
    response = requests.get(
        'https://api.openweathermap.org/data/3.0/onecall',
        params={'lat': float(os.environ.get('WEATHER_LATITUDE', '39.5497243')),
                'lon': float(os.environ.get('WEATHER_LONGITUDE', '-104.9695655')),
                'exclude': 'hourly,daily,minutely',
                'appid': os.environ['OPENWEATHER_API_KEY']}, timeout=10)
    response.raise_for_status()
    current = response.json()['current']
    return tuple(utc_from_timestamp(int(current[key])).astimezone()
                 for key in ('sunrise', 'sunset'))


class WeatherRefresh:
    """One outstanding request; failures retry after five minutes."""
    def __init__(self):
        self.results = Queue()
        self.pending = False
        self.retry_at = 0

    def _worker(self):
        try:
            self.results.put(fetch_sun_times())
        except Exception:
            # Do not log exception URLs, which may contain API credentials.
            logging.warning('Weather refresh failed; retaining previous sun times')
            self.results.put(None)

    def poll(self, now, last_success):
        """Both timestamps are monotonic seconds, never wall-clock times."""
        if self.pending:
            try:
                result = self.results.get_nowait()
            except Empty:
                return None
            self.pending = False
            if result is None:
                self.retry_at = now + 300
            return result
        if now < self.retry_at or (last_success is not None and now - last_success <= 86400):
            return None
        if not os.environ.get('OPENWEATHER_API_KEY'):
            self.retry_at = now + 300
            return None
        self.pending = True
        try:
            Thread(target=self._worker, daemon=True).start()
        except RuntimeError:
            self.pending = False
            self.retry_at = now + 300
        return None
