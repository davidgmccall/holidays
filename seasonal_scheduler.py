"""Seasonal maintenance and automatic animation policy, independent of Tkinter."""
import os
import re
import socket
import sys
from time_utils import utc_from_timestamp
from subprocess import call

try:
    import pushover
except ImportError:
    pushover = None
from global_vars import Vars
from print_exception import print_exception


def maintain_season(controller, now, token, showerror):
    """Reload the seasonal playlist or perform scheduled system maintenance."""
    if controller.seasons is not None:
        # set the season file at noon

        diff = now - Vars.START_TIMESTAMP
        if diff.days >= Vars.REBOOT_DAYS and now.hour == Vars.REBOOT_HOUR:
            # only reboot if running on a raspberry pi
            u = os.uname()
            if (
                u.release.find("rpi") >= 0
                and u.version.find("Debian") >= 0
                and u.machine.find("arch") >= 0
                and token
            ):
                if Vars.PUSHOVER_ENABLED and pushover is not None:
                    pushover.pushMessage(
                        f"{socket.gethostname()} Rebooting since up for {Vars.REBOOT_DAYS} days",
                        app_token=token,
                    )
                try:
                    call(["sudo", "reboot"])
                except Exception:
                    print_exception()
                    sys.exit(255)
        elif now.hour == 12 and now.minute <= 1:
            # get the proper .hol file for today and season
            seasonsFileName,seasonsActual = controller.seasons.get_file_name_and_actual(now.date())

            if controller.syncer:
                seasonsFileName = controller.syncer.filename(seasonsFileName)

            diff = Vars.START_TIMESTAMP - utc_from_timestamp(os.path.getmtime(seasonsFileName))
            if seasonsFileName != controller.lastFileOpened or diff.total_seconds() < 0:
                holidays = holiday_summary(controller.seasons, now)

                if token and Vars.PUSHOVER_ENABLED and pushover is not None:
                    pushover.pushMessage(
                        (
                            f"{socket.gethostname()} Loading Seasons File at noon\n"
                            f"{holidays}"
                        ),
                        app_token=token,
                    )
                controller.openFile(seasonsFileName, holActual=seasonsActual)
        else:
            try:
                # first see if the script has changed
                diff = Vars.START_TIMESTAMP - utc_from_timestamp(os.path.getmtime(sys.argv[0]))
                if diff.total_seconds() < 0:
                    if token and Vars.PUSHOVER_ENABLED and pushover is not None:
                        pushover.pushMessage(
                            f"{socket.gethostname()} Restarting since script has changed",
                            app_token=token,
                        )
                    os.execv(sys.executable, [sys.executable] + sys.argv)

                # second see if the seasons.json is new
                diff = Vars.START_TIMESTAMP - utc_from_timestamp(os.path.getmtime(controller.seasons.full_season_path))
                if diff.total_seconds() < 0:
                    if token and Vars.PUSHOVER_ENABLED and pushover is not None:
                        pushover.pushMessage(
                            f"{socket.gethostname()} Restarting since season.json has changed",
                            app_token=token,
                        )
                    os.execv(sys.executable, [sys.executable] + sys.argv)
            except Exception as exc:
                try:
                    print_exception()
                    showerror(
                        "Error",
                        "Restarting\n" + str(exc),
                    )
                except Exception:
                    try:
                        call(["sudo", "reboot"])
                    except Exception:
                        print_exception()
                        sys.exit(255)



def should_animate(now, sunrise, sunset):
    """Preserve inclusive sunrise and sunset boundaries at minute precision."""
    current = (now.hour, now.minute)
    return current >= sunset or current <= sunrise


def update_animation(controller, now, token):
    """Apply automatic sun-time policy through the controller interface."""
    if not controller.autoSunSetRise:
        return
    animate = should_animate(
        now, (controller.sunriseHour, controller.sunriseMinute),
        (controller.sunsetHour, controller.sunsetMinute),
    )
    if animate == controller.animate:
        return
    if token and Vars.PUSHOVER_ENABLED and pushover is not None:
        holidays = holiday_summary(controller.seasons, now)
        pushover.pushMessage(
            f"{socket.gethostname()} Animate={animate}\n{holidays}",
            app_token=token,
        )
    controller.setAnimation(animate)


def holiday_summary(seasons, now):
    if seasons is None:
        return ""
    return re.sub(r'\\n\s+', r'\\n', re.sub(r'^\s+', '', re.sub(
        r':\s+\S+/', ': ', seasons.print(start=now.date(), num=5)), flags=re.MULTILINE))
