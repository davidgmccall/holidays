# Define the __all__ variable
__all__ = [
    "Fader",
    "FadeIn",
    "FadeOut",
    "Random",
    "Decorative",
    "DECORATIVE_NAMES",
    "Distortion",
    "DISTORTION_NAMES",
    "PixelMosaic",
    "PIXEL_MOSAIC_NAMES",
    "Motion",
    "MOTION_NAMES",
    "Reveal",
    "REVEAL_NAMES",
    "Scroller",
    "ScrollInEast",
    "ScrollInWest",
    "ScrollInNorth",
    "ScrollInNorthWest",
    "ScrollInNorthEast",
    "ScrollInSouth",
    "ScrollInSouthWest",
    "ScrollInSouthEast",
    "ScrollOutEast",
    "ScrollOutWest",
    "ScrollOutNorth",
    "ScrollOutNorthWest",
    "ScrollOutNorthEast",
    "ScrollOutSouth",
    "ScrollOutSouthWest",
    "ScrollOutSouthEast",
    "Snow",
    "AutumnLeaves",
    "Hearts",
    "Shamrocks",
    "Petals",
    "Ornaments",
    "Spiral",
    "Transition",
    "Zoomer",
    "ZoomIn",
    "ZoomOut",
    "transIns",
    "transOuts",
]

from global_vars import Vars
from transition.fade_in import FadeIn
from transition.fade_out import FadeOut
from transition.fader import Fader
from transition.random import Random
from transition.decorative import Decorative, DECORATIVE_NAMES
from transition.distortion import Distortion, DISTORTION_NAMES
from transition.pixel_mosaic import PixelMosaic, PIXEL_MOSAIC_NAMES
from transition.motion import Motion, MOTION_NAMES
from transition.reveal import Reveal, REVEAL_NAMES
from transition.scroll_in_east import ScrollInEast
from transition.scroll_in_north import ScrollInNorth
from transition.scroll_in_north_east import ScrollInNorthEast
from transition.scroll_in_north_west import ScrollInNorthWest
from transition.scroll_in_south import ScrollInSouth
from transition.scroll_in_south_east import ScrollInSouthEast
from transition.scroll_in_south_west import ScrollInSouthWest
from transition.scroll_in_west import ScrollInWest
from transition.scroll_out_east import ScrollOutEast
from transition.scroll_out_north import ScrollOutNorth
from transition.scroll_out_north_east import ScrollOutNorthEast
from transition.scroll_out_north_west import ScrollOutNorthWest
from transition.scroll_out_south import ScrollOutSouth
from transition.scroll_out_south_east import ScrollOutSouthEast
from transition.scroll_out_south_west import ScrollOutSouthWest
from transition.scroll_out_west import ScrollOutWest
from transition.scroller import Scroller
from transition.snow import Snow
from transition.autumn_leaves import AutumnLeaves
from transition.seasonal_particles import Hearts, Shamrocks, Petals, Ornaments
from transition.spiral import Spiral
from transition.transition import Transition
from transition.zoom_in import ZoomIn
from transition.zoom_out import ZoomOut
from transition.zoomer import Zoomer

transIns = [
    Transition(name="No In"),
    FadeIn(),
    ZoomIn(),
    ScrollInEast(),
    ScrollInWest(),
    ScrollInNorth(),
    ScrollInSouth(),
    ScrollInNorthWest(),
    ScrollInNorthEast(),
    ScrollInSouthWest(),
    ScrollInSouthEast(),
    Random(direction=Vars.TRANSITION_IN),
    Spiral(
        direction=Vars.TRANSITION_IN,
        spiralDirection=Vars.TRANSITION_IN,
        name="Spiral In",
    ),
    Spiral(
        direction=Vars.TRANSITION_IN,
        spiralDirection=Vars.TRANSITION_OUT,
        name="Spiral Out",
    ),
    Snow(),
    AutumnLeaves(),
    Hearts(),
    Shamrocks(),
    Petals(),
    Ornaments(),
    *(Distortion(name=name) for name in DISTORTION_NAMES),
    *(PixelMosaic(name=name) for name in PIXEL_MOSAIC_NAMES),
    *(Motion(name=name) for name in MOTION_NAMES),
    *(Reveal(name=name) for name in REVEAL_NAMES),
    *(Decorative(name=name) for name in DECORATIVE_NAMES),
]

transOuts = [
    Transition(name="No Out"),
    FadeOut(),
    ZoomOut(),
    ScrollOutWest(),
    ScrollOutEast(),
    ScrollOutSouth(),
    ScrollOutNorth(),
    ScrollOutSouthEast(),
    ScrollOutSouthWest(),
    ScrollOutNorthEast(),
    ScrollOutNorthWest(),
    Random(direction=Vars.TRANSITION_OUT),
    Spiral(
        direction=Vars.TRANSITION_OUT,
        spiralDirection=Vars.TRANSITION_IN,
        name="Spiral In",
    ),
    Spiral(
        direction=Vars.TRANSITION_OUT,
        spiralDirection=Vars.TRANSITION_OUT,
        name="Spiral Out",
    ),
    Snow(),
    AutumnLeaves(direction=Vars.TRANSITION_OUT),
    Hearts(direction=Vars.TRANSITION_OUT),
    Shamrocks(direction=Vars.TRANSITION_OUT),
    Petals(direction=Vars.TRANSITION_OUT),
    Ornaments(direction=Vars.TRANSITION_OUT),
    *(Distortion(name=name, direction=Vars.TRANSITION_OUT) for name in DISTORTION_NAMES),
    *(PixelMosaic(name=name, direction=Vars.TRANSITION_OUT) for name in PIXEL_MOSAIC_NAMES),
    *(Motion(name=name, direction=Vars.TRANSITION_OUT) for name in MOTION_NAMES),
    *(Reveal(name=name, direction=Vars.TRANSITION_OUT) for name in REVEAL_NAMES),
    *(Decorative(name=name, direction=Vars.TRANSITION_OUT) for name in DECORATIVE_NAMES),
]
