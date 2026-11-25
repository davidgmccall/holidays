"""Nonblocking sunrise/sunset refresh; workers never access Tkinter."""
import logging
import os
from time_utils import utc_from_timestamp
from queue import Empty, Queue
from threading import Thread

import requests


def coordinates():
    return (float(os.environ.get('WEATHER_LATITUDE', '39.5497243')),
            float(os.environ.get('WEATHER_LONGITUDE', '-104.9695655')))


def calculate_sun_times(local_time):
    """Calculate today's solar events offline, using the system timezone."""
    from astral import Observer
    from astral.sun import sunrise, sunset
    from dateutil.tz import tzlocal
    latitude, longitude = coordinates()
    observer = Observer(latitude=latitude, longitude=longitude)
    # Use a DST-aware system timezone for the requested calendar date.
    return tuple(event(observer, date=local_time.date(), tzinfo=tzlocal())
                 .astimezone() for event in (sunrise, sunset))


def fallback_sun_times(local_time):
    try:
        result = calculate_sun_times(local_time)
    except Exception:
        logging.warning('Astral calculation failed; retaining previous sun times')
        return None
    return result


def fetch_sun_times():
    latitude, longitude = coordinates()
    response = requests.get(
        'https://api.openweathermap.org/data/3.0/onecall',
        params={'lat': latitude,
                'lon': longitude,
                'exclude': 'hourly,daily,minutely',
                'appid': os.environ['OPENWEATHER_API_KEY']}, timeout=10)
    response.raise_for_status()
    current = response.json()['current']
    return tuple(utc_from_timestamp(int(current[key])).astimezone()
                 for key in ('sunrise', 'sunset'))


def failure_reason(error):
    """Return safe diagnostics, never exception text or request URLs."""
    if isinstance(error, requests.exceptions.HTTPError):
        status = error.response.status_code if error.response is not None else None
        return {
            401: 'HTTP 401 - unauthorized (check API key and One Call subscription)',
            403: 'HTTP 403 - forbidden',
            429: 'HTTP 429 - rate limit exceeded',
        }.get(status, f'HTTP {status}' if status is not None else 'HTTP request failed')
    if isinstance(error, requests.exceptions.Timeout):
        return 'Connection timed out'
    if isinstance(error, requests.exceptions.ConnectionError):
        return 'Connection failed (network or DNS)'
    if isinstance(error, requests.exceptions.JSONDecodeError):
        return 'Invalid response data'
    if isinstance(error, requests.exceptions.RequestException):
        return 'Request failed'
    if isinstance(error, (ValueError, KeyError, TypeError, OverflowError, OSError)):
        return 'Invalid response data or geographic configuration'
    return 'Unexpected refresh failure'


class WeatherRefresh:
    """One outstanding request; failures retry after five minutes."""
    def __init__(self):
        self.results = Queue()
        self.pending = False
        self.retry_at = 0
        self.failure_reported = None

    def _worker(self):
        try:
            self.results.put((fetch_sun_times(), None))
        except Exception as error:
            self.results.put((None, failure_reason(error)))

    def poll(self, now, last_success):
        """Both timestamps are monotonic seconds, never wall-clock times."""
        if self.pending:
            try:
                result, reason = self.results.get_nowait()
            except Empty:
                return None
            self.pending = False
            if result is None:
                self._report_failure(reason)
                self.retry_at = now + 300
            else:
                self.failure_reported = None
            return result
        if now < self.retry_at or (last_success is not None and now - last_success <= 86400):
            return None
        if not os.environ.get('OPENWEATHER_API_KEY'):
            self._report_failure("API key not defined (OPENWEATHER_API_KEY)")
            self.retry_at = now + 300
            return None
        self.pending = True
        try:
            Thread(target=self._worker, daemon=True).start()
        except RuntimeError:
            self._report_failure("Could not start background request")
            self.pending = False
            self.retry_at = now + 300
        return None

    def _report_failure(self, reason):
        if self.failure_reported != reason:
            print(f"OpenWeather: {reason}; using local fallback or retained sun times", flush=True)
            self.failure_reported = reason
