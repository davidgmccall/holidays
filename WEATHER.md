# Weather configuration

Set OPENWEATHER_API_KEY in the environment of the application (including its
service or autostart launcher). Rotate the previously embedded key if active.
Optional WEATHER_LATITUDE and WEATHER_LONGITUDE retain the previous location
by default. The host timezone determines the displayed sunrise/sunset times.
PUSHOVER_APP_TOKEN is optional for display.py.

Weather refresh is asynchronous, with a 10-second requests timeout, daily
refresh after success and five-minute retry after failure. Results are applied
on the next controller poll. Without a key, no request is sent; the existing
initial sunrise/sunset defaults or last successful values remain in effect.
The daemon worker does not access Tkinter or block application shutdown.
