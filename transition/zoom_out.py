from global_vars import Vars
from transition.zoomer import Zoomer


class ZoomOut(Zoomer):
    def __init__(self, duration=20, useOther=False, steps=Vars.GRID_X_STEP_WIDTH):
        Zoomer.__init__(
            self,
            duration=duration,
            steps=steps,
            direction=Vars.TRANSITION_OUT,
            useOther=useOther,
            name="Zoom Out",
        )
