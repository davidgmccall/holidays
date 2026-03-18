import base64
import json
from io import BytesIO

from PIL import Image

from element import (
    ImageDisplayElement,
    TestDisplayElement,
    TextDisplayElement,
    VideoDisplayElement,
)
from global_vars import Vars
from print_exception import print_exception
from transition import (
    FadeIn,
    FadeOut,
    Fader,
    Random,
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
    Spiral,
    Transition,
    Zoomer,
    ZoomIn,
    ZoomOut,
)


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
        case "Snow":
            return Snow(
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


def load_hol_json(file):
    displayElements = []
    try:
        displayElementsJson = json.load(file)

        for dej in displayElementsJson:
            transOut = (
                loadTransJson(dej["transOut"], Vars.TRANSITION_OUT)
                if "transOut" in dej
                else None
            )
            transIn = (
                loadTransJson(dej["transIn"], Vars.TRANSITION_IN)
                if "transIn" in dej
                else None
            )

            match dej["type"]:
                case "ImageDisplayElement":
                    contents = base64.b64decode(dej["img"].encode("utf-8"))
                    img = Image.open(BytesIO(contents))
                    img.load()

                    if img.size != (
                        Vars.PREFERRED_IMAGE_X_WIDTH,
                        Vars.PREFERRED_IMAGE_Y_HEIGHT,
                    ):
                        img = img.resize(
                            (
                                Vars.PREFERRED_IMAGE_X_WIDTH,
                                Vars.PREFERRED_IMAGE_Y_HEIGHT,
                            ),
                            Image.NEAREST,  # pylint: disable=no-member
                        )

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
                case "VideoDisplayElement":
                    contents = base64.b64decode(dej["video"].encode("utf-8"))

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
                case "TextDisplayElement":
                    displayElements.append(
                        TextDisplayElement(
                            duration=dej["duration"],
                            data=dej["text"],
                            foregroundColor=dej["foregroundColor"],
                            backgroundColor=dej["backgroundColor"],
                            adjYText=dej["adjYText"],
                            adjHeightText=dej["adjHeightText"],
                            fontPath=Vars.fonts[dej["fontIndex"]],
                            antiAliasing=dej["antiAliasing"],
                            transIn=transIn,
                            transOut=transOut,
                        )
                    )

                case "TestDisplayElement":
                    displayElements.append(TestDisplayElement(duration=dej["duration"]))

    except:
        print_exception()

    if len(displayElements) == 0:
        displayElements = [TestDisplayElement()]

    return displayElements
