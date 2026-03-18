import os
import time
from threading import Event, Thread

from global_vars import Vars

try:
    from gpiozero import LED, Button  # pylint: disable=import-error

    Vars.SIMULATE = False
except:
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
        return not (self.leftOrMaster)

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

        # cleanup
        if self.simulate:
            try:
                if self.leftOrMaster:
                    os.rmdir(Vars.SIMULATE_LEFT)
                else:
                    os.rmdir(Vars.SIMULATE_RIGHT)
            except:
                pass  # ignore

    def syncing(self):
        return not (self.__thread is None)

    def synced(self):
        is_synced = self.__synced.is_set()
        if is_synced and self.__thread:
            self.__thread.join()
            self.__thread = None
        return is_synced

    def sync(self):
        if not (self.__thread):
            worker = None
            if self.simulate:
                if self.leftOrMaster:
                    worker = self._syncSimulateLeft
                else:
                    worker = self._syncSimulateRight
            else:
                if self.leftOrMaster:
                    worker = self._syncLeft
                else:
                    worker = self._syncRight

            self.__synced.clear()
            self.__thread = Thread(
                target=worker,
                args=(
                    self.__synced,
                    self.__stop,
                ),
            )
            self.__thread.start()

    def _syncSimulateLeft(self, synced, stop):
        os.makedirs(Vars.SIMULATE_LEFT, exist_ok=True)

        while not os.path.isdir(Vars.SIMULATE_RIGHT):
            if stop.is_set():
                return
            time.sleep(Vars.SIMULATE_WAIT)

        os.rmdir(Vars.SIMULATE_LEFT)

        synced.set()

    def _syncSimulateRight(self, synced, stop):

        while not os.path.isdir(Vars.SIMULATE_LEFT):
            if stop.is_set():
                return
            time.sleep(Vars.SIMULATE_WAIT)

        os.makedirs(Vars.SIMULATE_RIGHT, exist_ok=True)

        while os.path.isdir(Vars.SIMULATE_LEFT):
            if stop.is_set():
                return
            time.sleep(Vars.SIMULATE_WAIT)

        os.rmdir(Vars.SIMULATE_RIGHT)

        synced.set()

    def _syncLeft(self, synced, stop):
        self.outsync.off()  # send sync to right or slave
        # self.insync.wait_for_press() # wait for right or slave
        while not self.insync.is_pressed:  # wait for right or slave
            if stop.is_set():
                return
            time.sleep(Vars.SIMULATE_WAIT)
        self.outsync.on()  # acknowledge right or slave
        synced.set()

    def _syncRight(self, synced, stop):
        # self.insync.wait_for_press()   # wait for left or master
        while not self.insync.is_pressed:  # wait for left or master
            if stop.is_set():
                return
            time.sleep(Vars.SIMULATE_WAIT)
        self.outsync.off()  # acknowledge left or master
        # self.insync.wait_for_release() # wait for acknowledge
        while self.insync.is_pressed:  # wait for acknowledge
            if stop.is_set():
                return
            time.sleep(Vars.SIMULATE_WAIT)
        self.outsync.on()  # reset
        synced.set()
