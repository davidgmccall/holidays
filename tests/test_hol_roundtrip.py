"""Real .hol JSON writer/loader round trips; codec-free video inspection."""
import base64
from datetime import datetime
import io
import json
import unittest
from unittest.mock import patch, PropertyMock

from PIL import Image
from element import ImageDisplayElement, TextDisplayElement, UntilDisplayElement, VideoDisplayElement, TestDisplayElement
from global_vars import Vars
from load_hol_json.load_hol_json import load_hol_json
from transition import Fader


from playlist_fixtures import serialize


class FakeDecoder:
    def get(self, prop):
        return 3


class HolRoundTripTests(unittest.TestCase):
    def test_element_order_and_duration_survive_roundtrip(self):
        original = [TestDisplayElement(duration=3),
                    TextDisplayElement(data="Welcome", duration=27),
                    UntilDisplayElement(data=datetime(2024, 12, 25), duration=41)]
        loaded = load_hol_json(io.BytesIO(serialize(*original)))
        self.assertEqual([type(x) for x in loaded], [type(x) for x in original])
        self.assertEqual([x.duration for x in loaded], [3, 27, 41])
        self.assertEqual(loaded[1].data, "Welcome")

    def test_countdown_saves_month_day_and_holiday_name(self):
        countdown = UntilDisplayElement(data=datetime(2024, 2, 29), holidayName="Leap Day")
        encoded = serialize(countdown)
        payload = json.loads(encoded)[0]
        self.assertEqual(payload["date"], "02/29")
        self.assertEqual(payload["holidayName"], "Leap Day")
        loaded = load_hol_json(io.BytesIO(encoded))[0]
        self.assertEqual((loaded.data.month, loaded.data.day), (2, 29))
        self.assertEqual(loaded.holidayName, "Leap Day")

    def test_legacy_iso_date_still_loads(self):
        payload = json.loads(serialize(UntilDisplayElement(data=datetime(2024, 12, 25))))
        payload[0]["date"] = "2024-12-25T00:00:00"
        loaded = load_hol_json(io.StringIO(json.dumps(payload)))[0]
        self.assertEqual(loaded.data, datetime(2024, 12, 25).date())

    def test_actual_date_override_survives_reload(self):
        payload = serialize(UntilDisplayElement(data=datetime(2024, 12, 25)))
        actual = datetime(2028, 1, 3)
        loaded = load_hol_json(io.BytesIO(payload), holActual=actual)[0]
        self.assertEqual(loaded.data, actual.date())

    def test_transition_parameters_survive_roundtrip(self):
        incoming = Fader(duration=18, steps=-3, direction=Vars.TRANSITION_IN, useOther=True)
        outgoing = Fader(duration=33, steps=0, direction=Vars.TRANSITION_OUT, useOther=False)
        element = TextDisplayElement(data="Holiday", transIn=incoming, transOut=outgoing)
        loaded = load_hol_json(io.BytesIO(serialize(element)))[0]
        self.assertEqual((loaded.transIn.name, loaded.transIn.duration, loaded.transIn.steps, loaded.transIn.useOther),
                         ("Fader", 18, -3, True))
        self.assertEqual((loaded.transOut.name, loaded.transOut.duration, loaded.transOut.steps, loaded.transOut.direction),
                         ("Fader", 33, 0, Vars.TRANSITION_OUT))

    def test_embedded_image_pixels_survive_roundtrip(self):
        img = Image.new("RGB", (Vars.PREFERRED_IMAGE_X_WIDTH, Vars.PREFERRED_IMAGE_Y_HEIGHT), (12, 34, 56))
        img.putpixel((0, 0), (200, 40, 70))
        encoded = serialize(ImageDisplayElement(data=img, duration=17))
        payload = json.loads(encoded)[0]
        self.assertEqual(Image.open(io.BytesIO(base64.b64decode(payload["img"]))).getpixel((0, 0)), (200, 40, 70))
        loaded = load_hol_json(io.BytesIO(encoded))[0]
        self.assertEqual(loaded.data.size, img.size)
        self.assertEqual(loaded.data.tobytes(), img.tobytes())
        self.assertEqual(loaded.duration, 17)

    def test_embedded_video_bytes_and_settings_survive_roundtrip(self):
        video_bytes = b"synthetic-video-bytes\x00\xff"
        video = VideoDisplayElement(data=video_bytes, duration=19, repeat=2,
                                    sampling=1, startIndex=0, stopIndex=2,
                                    cropTop=1, cropBottom=2, cropLeft=3, cropRight=4,
                                    topColor="#123456", bottomColor="#654321")
        with patch.object(VideoDisplayElement, 'video', new_callable=PropertyMock, return_value=FakeDecoder()):
            encoded = serialize(video)
        payload = json.loads(encoded)[0]
        self.assertEqual(base64.b64decode(payload['video']), video_bytes)
        sentinel = object()
        with patch('load_hol_json.load_hol_json.VideoDisplayElement', return_value=sentinel) as constructor:
            loaded = load_hol_json(io.BytesIO(encoded))
        self.assertEqual(loaded, [sentinel])
        kwargs = constructor.call_args.kwargs
        self.assertEqual(kwargs['data'], video_bytes)
        for key, expected in [('duration', 19), ('repeat', 2), ('sampling', 1),
                              ('startIndex', 0), ('stopIndex', 2), ('cropTop', 1),
                              ('cropBottom', 2), ('cropLeft', 3), ('cropRight', 4)]:
            self.assertEqual(kwargs[key], expected, key)

    def test_embedded_image_buffers_close_and_pixels_remain_available(self):
        for size in [(4, 4), (Vars.PREFERRED_IMAGE_X_WIDTH, Vars.PREFERRED_IMAGE_Y_HEIGHT)]:
            with self.subTest(size=size):
                img = Image.new('P', size, 1)
                img.putpalette([0, 0, 0, 255, 0, 0] + [0] * 762)
                img.info['transparency'] = 0
                img.putpixel((0, 0), 0)
                output = io.BytesIO()
                with patch('element.image_display.BytesIO', return_value=output):
                    encoded = serialize(ImageDisplayElement(data=img))
                self.assertTrue(output.closed)
                buffers = []
                def track(data):
                    buffer = io.BytesIO(data)
                    buffers.append(buffer)
                    return buffer
                with patch('load_hol_json.load_hol_json.BytesIO', side_effect=track):
                    loaded = load_hol_json(io.BytesIO(encoded))[0].data
                self.assertTrue(buffers[0].closed)
                expected = img.resize((Vars.PREFERRED_IMAGE_X_WIDTH, Vars.PREFERRED_IMAGE_Y_HEIGHT), Image.NEAREST)
                self.assertEqual(loaded.mode, 'P')
                self.assertEqual(loaded.convert('RGBA').tobytes(), expected.convert('RGBA').tobytes())
