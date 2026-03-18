from global_vars import Vars
from transition.scroller import Scroller


class ScrollOutSouthEast(Scroller):
    def __init__(
        self,
        duration=20,
        steps=Vars.GRID_X_STEP_WIDTH,
        direction=Vars.TRANSITION_OUT,
        useOther=False,
        xstep=-1,
        ystep=-1,
    ):
        Scroller.__init__(
            self,
            duration=duration,
            steps=steps,
            direction=direction,
            useOther=useOther,
            xstep=xstep,
            ystep=ystep,
            name="South East Out",
        )
