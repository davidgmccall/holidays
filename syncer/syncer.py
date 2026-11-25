import os
from threading import Event, Thread

from global_vars import Vars

try:
    from gpiozero import LED, Button  # pylint: disable=import-error

    Vars.SIMULATE = False
except Exception:
    Vars.SIMULATE = True


class Syncer:
    def __init__(
        self, leftOrMaster, outpin=Vars.OUTPIN, inpin=Vars.INPIN, simulate=Vars.SIMULATE
    ):

        self.leftOrMaster = leftOrMaster
        self.simulate = simulate
        self.__synced = Event()
        self.__synced.clear()
        self.__thread = None
        self.__stop = Event()
        self.__stop.clear()

        if not simulate:
            self.outpin = outpin
            self.outsync = LED(outpin)
            self.outsync.on()

            self.inpin = inpin
            self.insync = Button(inpin)

    def is_left(self):
        return self.leftOrMaster

    def is_right(self):
        return not self.leftOrMaster

    def filename(self, holFileName):
        baseName, _ = os.path.splitext(holFileName)
        if self.leftOrMaster:
            left, _ = os.path.splitext(Vars.SIMULATE_LEFT)
            lrFileName = f"{baseName}.{os.path.basename(left)}"
        else:
            right, _ = os.path.splitext(Vars.SIMULATE_RIGHT)
            lrFileName = f"{baseName}.{os.path.basename(right)}"

        if os.path.isfile(lrFileName):
            return lrFileName

        return holFileName

    def stop(self):
        self.__stop.set()

        # Let the interruptible worker finish before removing its directory.
        if self.__thread is not None:
            self.__thread.join(timeout=0.1)
            if self.__thread.is_alive():
                return  # Do not race a worker that has not stopped yet.
            self.__thread = None

        # cleanup
        if self.simulate:
            try:
                if self.leftOrMaster:
                    os.rmdir(Vars.SIMULATE_LEFT)
                else:
                    os.rmdir(Vars.SIMULATE_RIGHT)
            except OSError:
                pass  # Missing or inaccessible simulation directory.

    def syncing(self):
        return self.__thread is not None

    def synced(self):
        is_synced = self.__synced.is_set()
        if is_synced and self.__thread:
            self.__thread.join()
            self.__thread = None
        return is_synced

    def sync(self):
        if not self.__stop.is_set() and not self.__thread:
            if self.simulate:
                worker = self._syncSimulateLeft if self.leftOrMaster else self._syncSimulateRight
            else:
                worker = self._syncLeft if self.leftOrMaster else self._syncRight

            self.__synced.clear()
            self.__thread = Thread(
                target=worker,
                args=(
                    self.__synced,
                    self.__stop,
                ),
            )
            self.__thread.daemon = True
            self.__thread.start()

    def _syncSimulateLeft(self, synced, stop):
        os.makedirs(Vars.SIMULATE_LEFT, exist_ok=True)

        while not os.path.isdir(Vars.SIMULATE_RIGHT):
            if stop.is_set():
                return
            if stop.wait(Vars.SIMULATE_WAIT):
                return

        os.rmdir(Vars.SIMULATE_LEFT)

        synced.set()

    def _syncSimulateRight(self, synced, stop):

        while not os.path.isdir(Vars.SIMULATE_LEFT):
            if stop.is_set():
                return
            if stop.wait(Vars.SIMULATE_WAIT):
                return

        os.makedirs(Vars.SIMULATE_RIGHT, exist_ok=True)

        while os.path.isdir(Vars.SIMULATE_LEFT):
            if stop.is_set():
                return
            if stop.wait(Vars.SIMULATE_WAIT):
                return

        os.rmdir(Vars.SIMULATE_RIGHT)

        synced.set()

    def _syncLeft(self, synced, stop):
        self.outsync.off()  # send sync to right or slave
        # self.insync.wait_for_press() # wait for right or slave
        while not self.insync.is_pressed:  # wait for right or slave
            if stop.is_set():
                return
            if stop.wait(Vars.SIMULATE_WAIT):
                return
        self.outsync.on()  # acknowledge right or slave
        synced.set()

    def _syncRight(self, synced, stop):
        # self.insync.wait_for_press()   # wait for left or master
        while not self.insync.is_pressed:  # wait for left or master
            if stop.is_set():
                return
            if stop.wait(Vars.SIMULATE_WAIT):
                return
        self.outsync.off()  # acknowledge left or master
        # self.insync.wait_for_release() # wait for acknowledge
        while self.insync.is_pressed:  # wait for acknowledge
            if stop.is_set():
                return
            if stop.wait(Vars.SIMULATE_WAIT):
                return
        self.outsync.on()  # reset
        synced.set()
