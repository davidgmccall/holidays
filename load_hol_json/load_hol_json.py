import base64
import binascii
import json
from time_utils import calendar_date
from io import BytesIO

from PIL import Image

from element import (
    ImageDisplayElement,
    TestDisplayElement,
    TextDisplayElement,
    UntilDisplayElement,
    VideoDisplayElement,
)
from global_vars import Vars
from print_exception import print_exception
from transition import (
    FadeIn,
    FadeOut,
    Fader,
    Random,
    Reveal, REVEAL_NAMES,
    Decorative, DECORATIVE_NAMES,
    Distortion, DISTORTION_NAMES,
    PixelMosaic, PIXEL_MOSAIC_NAMES,
    Motion, MOTION_NAMES,
    Scroller,
    ScrollInEast,
    ScrollInNorth,
    ScrollInNorthEast,
    ScrollInNorthWest,
    ScrollInSouth,
    ScrollInSouthEast,
    ScrollInSouthWest,
    ScrollInWest,
    ScrollOutEast,
    ScrollOutNorth,
    ScrollOutNorthEast,
    ScrollOutNorthWest,
    ScrollOutSouth,
    ScrollOutSouthEast,
    ScrollOutSouthWest,
    ScrollOutWest,
    Snow,
    AutumnLeaves,
    Hearts, Shamrocks, Petals, Ornaments,
    Spiral,
    Transition,
    Zoomer,
    ZoomIn,
    ZoomOut,
)


def parse_until_date(value):
    """Parse MM/DD dates, retaining compatibility with legacy ISO dates."""
    return calendar_date(value)


def loadTransJson(transJson, direction):
    if transJson is None:
        if direction == Vars.TRANSITION_IN:
            return Transition(name="No In")
        if direction == Vars.TRANSITION_OUT:
            return Transition(name="No Out")
        return Transition()

    direction = (
        Vars.TRANSITION_OUT if transJson["direction"] == "out" else Vars.TRANSITION_IN
    )
    match transJson["name"]:
        case "No Transition":
            return Transition()
        case "Snow" | "Autumn Leaves" | "Hearts" | "Shamrocks" | "Flower Petals" | "Christmas Ornaments":
            return ({"Snow": Snow, "Autumn Leaves": AutumnLeaves, "Hearts": Hearts, "Shamrocks": Shamrocks, "Flower Petals": Petals, "Christmas Ornaments": Ornaments}[transJson["name"]])(
                duration=transJson["duration"],
                steps=transJson["steps"],
                useOther=transJson["useOther"],
                direction=direction,
            )
        case name if name in DECORATIVE_NAMES:
            return Decorative(name=name, duration=transJson["duration"],
                              steps=transJson["steps"], direction=direction,
                              useOther=transJson["useOther"])
        case name if name in DISTORTION_NAMES:
            return Distortion(name=name, duration=transJson["duration"],
                              steps=transJson["steps"], direction=direction,
                              useOther=transJson["useOther"])
        case name if name in PIXEL_MOSAIC_NAMES:
            return PixelMosaic(name=name, duration=transJson["duration"],
                               steps=transJson["steps"], direction=direction,
                               useOther=transJson["useOther"])
        case name if name in MOTION_NAMES:
            return Motion(name=name, duration=transJson["duration"],
                          steps=transJson["steps"], direction=direction,
                          useOther=transJson["useOther"])
        case name if name in REVEAL_NAMES:
            return Reveal(
                name=transJson["name"],
                duration=transJson["duration"],
                steps=transJson["steps"],
                useOther=transJson["useOther"],
                direction=direction,
            )
        case "Random":
            return Random(
                duration=transJson["duration"],
                steps=transJson["steps"],
                useOther=transJson["useOther"],
                direction=direction,
            )
        case "Spiral":
            return Spiral(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                spiralDirection=(
                    Vars.TRANSITION_OUT
                    if transJson["spiralDirection"] == "out"
                    else Vars.TRANSITION_IN
                ),
            )
        case "Spiral In":
            return Spiral(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                spiralDirection=(
                    Vars.TRANSITION_OUT
                    if transJson["spiralDirection"] == "out"
                    else Vars.TRANSITION_IN
                ),
                name="Spiral In",
            )
        case "Spiral Out":
            return Spiral(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                spiralDirection=(
                    Vars.TRANSITION_OUT
                    if transJson["spiralDirection"] == "out"
                    else Vars.TRANSITION_OUT
                ),
                name="Spiral Out",
            )
        case "Fader":
            return Fader(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
            )
        case "Fade In":
            return FadeIn(
                duration=transJson["duration"],
                steps=transJson["steps"],
                useOther=transJson["useOther"],
            )
        case "Fade Out":
            return FadeOut(
                duration=transJson["duration"],
                steps=transJson["steps"],
                useOther=transJson["useOther"],
            )
        case "Zoomer":
            return Zoomer(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
            )
        case "Zoom In":
            return ZoomIn(
                duration=transJson["duration"],
                steps=transJson["steps"],
                useOther=transJson["useOther"],
            )
        case "Zoom Out":
            return ZoomOut(
                duration=transJson["duration"],
                steps=transJson["steps"],
                useOther=transJson["useOther"],
            )
        case "Scroller":
            return Scroller(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "East In":
            return ScrollInEast(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "West In":
            return ScrollInWest(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "North In":
            return ScrollInNorth(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "North West In":
            return ScrollInNorthWest(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "North East In":
            return ScrollInNorthEast(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "South In":
            return ScrollInSouth(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "South West In":
            return ScrollInSouthWest(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "South East In":
            return ScrollInSouthEast(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "East Out":
            return ScrollOutEast(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "West Out":
            return ScrollOutWest(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "North Out":
            return ScrollOutNorth(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "North West Out":
            return ScrollOutNorthWest(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "North East Out":
            return ScrollOutNorthEast(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "South Out":
            return ScrollOutSouth(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "South West Out":
            return ScrollOutSouthWest(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )
        case "South East Out":
            return ScrollOutSouthEast(
                duration=transJson["duration"],
                steps=transJson["steps"],
                direction=direction,
                useOther=transJson["useOther"],
                xstep=transJson["xstep"],
                ystep=transJson["ystep"],
            )

    return Transition()



def _validate_transition_parameters(transition):
    """Validate settings before constructing a transition for playback."""
    if transition["name"] == "No Transition":
        return  # This transition has no timing or movement parameters.

    duration = transition.get("duration")
    if type(duration) is not int or duration < 0:
        raise ValueError("transition duration must be a nonnegative integer")

    steps = transition.get("steps")
    if type(steps) is not int:
        raise ValueError("transition steps must be an integer")

    if transition.get("direction") not in ("in", "out"):
        raise ValueError("transition direction must be 'in' or 'out'")

    if type(transition.get("useOther")) is not bool:
        raise ValueError("transition useOther must be a boolean")

    if transition["name"] in ("Spiral", "Spiral In", "Spiral Out"):
        if transition.get("spiralDirection") not in ("in", "out"):
            raise ValueError("spiralDirection must be 'in' or 'out'")

    if transition["name"] in _SCROLL_TRANSITION_NAMES:
        for key in ("xstep", "ystep"):
            value = transition.get(key)
            if type(value) is not int:
                raise ValueError(f"{key} must be an integer")


_SCROLL_TRANSITION_NAMES = frozenset((
    "Scroller", "East In", "West In", "North In", "North West In",
    "North East In", "South In", "South West In", "South East In",
    "East Out", "West Out", "North Out", "North West Out",
    "North East Out", "South Out", "South West Out", "South East Out",
))


def _load_element_transition(element, key, direction, element_index):
    """Ignore a malformed transition without discarding its playlist element."""
    if key not in element:
        return None
    try:
        transition = element[key]
        if transition is not None:
            if not isinstance(transition, dict):
                raise TypeError("transition must be an object or null")
            if "name" not in transition or not isinstance(transition["name"], str):
                raise ValueError("transition name must be a string")
            if transition["name"] not in _KNOWN_TRANSITION_NAMES:
                raise ValueError(f"unknown transition name: {transition['name']!r}")
            _validate_transition_parameters(transition)
        return loadTransJson(transition, direction)
    except (KeyError, TypeError, ValueError, IndexError, AttributeError) as exc:
        print(f"Unable to load {key} for element {element_index}: {exc}; using no transition")
        return None


_KNOWN_TRANSITION_NAMES = frozenset((
    *DECORATIVE_NAMES,
    *DISTORTION_NAMES,
    *PIXEL_MOSAIC_NAMES,
    *MOTION_NAMES,
    *REVEAL_NAMES,
    "No Transition", "Snow", "Autumn Leaves", "Hearts", "Shamrocks", "Flower Petals", "Christmas Ornaments", "Random", "Spiral", "Spiral In", "Spiral Out",
    "Fader", "Fade In", "Fade Out", "Zoomer", "Zoom In", "Zoom Out",
    "Scroller", "East In", "West In", "North In", "North West In",
    "North East In", "South In", "South West In", "South East In",
    "East Out", "West Out", "North Out", "North West Out",
    "North East Out", "South Out", "South West Out", "South East Out",
))


def load_hol_json(file, holActual=None):
    displayElements = []
    try:
        displayElementsJson = json.load(file)

        if not isinstance(displayElementsJson, list):
            raise ValueError("playlist must be a JSON array")

        for element_index, dej in enumerate(displayElementsJson, start=1):
            if not isinstance(dej, dict):
                print(f"Unable to load element {element_index}: expected an object")
                continue
            if not isinstance(dej.get("type"), str):
                print(f"Unable to load element {element_index}: missing or invalid type")
                continue

            transOut = _load_element_transition(
                dej, "transOut", Vars.TRANSITION_OUT, element_index
            )
            transIn = _load_element_transition(
                dej, "transIn", Vars.TRANSITION_IN, element_index
            )

            match dej["type"]:
                case "ImageDisplayElement":
                    try:
                        encoded_image = dej["img"]
                        if not isinstance(encoded_image, str):
                            raise TypeError("img must be a Base64 string")
                        contents = base64.b64decode(encoded_image, validate=True)
                        if not contents:
                            raise ValueError("image data is empty")
                        with BytesIO(contents) as buffer, Image.open(buffer) as source_image:
                            if source_image.size != (
                                Vars.PREFERRED_IMAGE_X_WIDTH,
                                Vars.PREFERRED_IMAGE_Y_HEIGHT,
                            ):
                                img = source_image.resize(
                                    (
                                        Vars.PREFERRED_IMAGE_X_WIDTH,
                                        Vars.PREFERRED_IMAGE_Y_HEIGHT,
                                    ),
                                    Image.NEAREST,  # pylint: disable=no-member
                                )
                            else:
                                img = source_image.copy()

                        displayElements.append(
                            ImageDisplayElement(
                                data=img,
                                duration=dej["duration"],
                                foregroundColor=dej["foregroundColor"],
                                backgroundColor=dej["backgroundColor"],
                                transIn=transIn,
                                transOut=transOut,
                                source=(
                                    dej["source"]
                                    if "source" in dej and dej["source"] is not None
                                    else None
                                ),
                            )
                        )
                    except (KeyError, TypeError, ValueError, OSError, binascii.Error, Image.UnidentifiedImageError) as exc:
                        source = dej.get("source") or "<embedded image>"
                        print(
                            f"Unable to load image element {element_index} "
                            f"({source}): {exc}"
                        )
                case "VideoDisplayElement":
                    try:
                        # Validate embedded data before constructing the decoder.
                        # The strict decoder rejects truncated/non-Base64 strings.
                        encoded_video = dej["video"]
                        if not isinstance(encoded_video, str):
                            raise TypeError("video must be a Base64 string")
                        contents = base64.b64decode(encoded_video, validate=True)
                        if not contents:
                            raise ValueError("video data is empty")
                        displayElements.append(
                            VideoDisplayElement(
                                data=contents,
                                duration=dej["duration"],
                                repeat=dej["repeat"] if "repeat" in dej else 1,
                                sampling=dej["sampling"],
                                startIndex=dej["videoStart"],
                                stopIndex=dej["videoStop"],
                                cropTop=dej["videoCropTop"] if "videoCropTop" in dej else 0,
                                cropBottom=(
                                    dej["videoCropBottom"]
                                    if "videoCropBottom" in dej
                                    else 0
                                ),
                                cropLeft=(
                                    dej["videoCropLeft"] if "videoCropLeft" in dej else 0
                                ),
                                cropRight=(
                                    dej["videoCropRight"] if "videoCropRight" in dej else 0
                                ),
                                topColor=dej["topColor"],
                                bottomColor=dej["bottomColor"],
                                transIn=transIn,
                                transOut=transOut,
                                source=(
                                    dej["source"]
                                    if "source" in dej and dej["source"] is not None
                                    else None
                                ),
                            )
                        )
                    except (KeyError, TypeError, ValueError, OSError, binascii.Error) as exc:
                        source = dej.get("source") or "<embedded video>"
                        print(
                            f"Unable to load video element {element_index} "
                            f"({source}): {exc}"
                        )

                case "TextDisplayElement":
                    try:
                        font_index = dej["fontIndex"]
                        if type(font_index) is not int or not 0 <= font_index < len(Vars.fonts):
                            raise ValueError(f"invalid fontIndex: {font_index!r}")
                        displayElements.append(
                            TextDisplayElement(
                                duration=dej["duration"],
                                data=dej["text"],
                                foregroundColor=dej["foregroundColor"],
                                backgroundColor=dej["backgroundColor"],
                                adjYText=dej["adjYText"],
                                adjHeightText=dej["adjHeightText"],
                                wordsPerLine=dej.get("wordsPerLine", False),
                                animationSpeed=dej.get("animationSpeed", TextDisplayElement.DROP_FRAME_DURATION),
                                fontPath=Vars.fonts[font_index],
                                antiAliasing=dej["antiAliasing"],
                                transIn=transIn,
                                transOut=transOut,
                            )
                        )
                    except (KeyError, TypeError, ValueError, IndexError, OSError) as exc:
                        print(f"Unable to load text element {element_index}: {exc}")

                case "UntilDisplayElement":
                    try:
                        font_index = dej["fontIndex"]
                        if type(font_index) is not int or not 0 <= font_index < len(Vars.fonts):
                            raise ValueError(f"invalid fontIndex: {font_index!r}")
                        date = parse_until_date(holActual if holActual is not None else dej["date"])
                        displayElements.append(
                            UntilDisplayElement(
                                duration=dej["duration"],
                                data=date,
                                foregroundColor=dej["foregroundColor"],
                                backgroundColor=dej["backgroundColor"],
                                adjYText=dej["adjYText"],
                                fontPath=Vars.fonts[font_index],
                                antiAliasing=dej["antiAliasing"],
                                transIn=transIn,
                                transOut=transOut,
                                holidayName=dej.get("holidayName", "holiday"),
                            )
                        )
                    except (KeyError, TypeError, ValueError, IndexError, OverflowError, OSError) as exc:
                        print(f"Unable to load countdown element {element_index}: {exc}")

                case "TestDisplayElement":
                    try:
                        displayElements.append(TestDisplayElement(duration=dej["duration"]))
                    except (KeyError, TypeError, ValueError) as exc:
                        print(f"Unable to load test element {element_index}: {exc}")
                case unsupported_type:
                    print(
                        f"Unable to load element {element_index}: "
                        f"unsupported element type {unsupported_type!r}"
                    )

    except Exception:
        print_exception()

    if len(displayElements) == 0:
        displayElements = [TestDisplayElement()]

    return displayElements
