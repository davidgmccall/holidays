from global_vars import Vars
from transition.fader import Fader


class FadeIn(Fader):
    def __init__(self, duration=20, useOther=False, steps=Vars.GRID_X_STEP_WIDTH):
        Fader.__init__(
            self,
            duration=duration,
            steps=steps,
            direction=Vars.TRANSITION_IN,
            useOther=useOther,
            name="Fade In",
        )
