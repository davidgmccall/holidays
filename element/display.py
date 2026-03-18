import copy

from transition import transIns, transOuts


class DisplayElement:
    def __init__(self, data=None, duration=1, transIn=None, transOut=None, source=None):
        self.data = data
        self.duration = duration
        self.transIn = transIn
        self.source = source

        if transIn is None:
            self.transIn = copy.deepcopy(transIns[0])

        self.transIn.reset()

        self.transOut = transOut

        if transOut is None:
            self.transOut = copy.deepcopy(transOuts[0])

        self.transOut.reset(active=False)

    def __getstate__(self):
        pass  # override

    def __setstate__(self, value):
        pass  # override

    def reset(self):
        self.transIn.reset()
        self.transOut.reset(active=False)

    # return an Image until done and then return None
    def display(self, display):  # pylint: disable=unused-argument
        return None  # override -- return None when done

    # sets the button image in setButton
    def setButtonImage(self, width, height):
        pass  # override

    # return a Button representation to display in listbox
    def getButton(self, parent, width, height):  # pylint: disable=unused-argument
        return "Need To Override"  # override

    # override with steps necessary to step forward
    def stepAnimationForward(self):
        pass

    # override with steps necessary to step backward
    def stepAnimationBackward(self):
        pass

    # override
    def setForegroundColor(self, foregroundColor):  # pylint: disable=unused-argument
        pass

    # override
    def setBackgroundColor(self, backgroundColor):  # pylint: disable=unused-argument
        pass

    # override
    def setText(self, text):
        pass

    # override
    def setAdjYText(self, y):
        pass

    # override
    def setAdjHeightText(self, h):
        pass

    def getImage(self, first=True, last=False):  # pylint: disable=unused-argument
        pass  # override

    def getDuration(self):
        if self.transIn.active:
            return self.transIn.duration
        if self.transOut.active and not self.transOut.atBegin:
            return self.transOut.duration
        return self.duration

    def setDuration(self, duration):
        self.duration = duration

    def setTransInDuration(self, duration):
        self.transIn.duration = duration

    def setTransOutDuration(self, duration):
        self.transOut.duration = duration

    def setTransInSteps(self, steps):
        self.transIn.steps = steps

    def setTransOutSteps(self, steps):
        self.transOut.steps = steps

    def setTransOutUseOther(self, useOther):
        self.transOut.useOther = useOther

    def setTransInUseOther(self, useOther):
        self.transIn.useOther = useOther

    def setTransIn(self, transIn):
        self.transIn = copy.deepcopy(transIn)

    def setTransOut(self, transOut):
        self.transOut = copy.deepcopy(transOut)

    def dumpJson(self, file):
        file.write("{}".encode("utf-8"))
