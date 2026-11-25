"""Regression tests for the shared DisplayElement constructor."""
import unittest

from element.display import DisplayElement
from transition import transIns, transOuts


class TransitionInitializationTests(unittest.TestCase):
    def test_default_transitions_are_not_shared(self):
        first = DisplayElement()
        second = DisplayElement()
        self.assertIsNot(first.transIn, second.transIn)
        self.assertIsNot(first.transOut, second.transOut)
        self.assertIsNot(first.transIn, transIns[0])
        self.assertIsNot(first.transOut, transOuts[0])

    def test_supplied_transitions_keep_identity(self):
        incoming = DisplayElement().transIn
        outgoing = DisplayElement().transOut
        element = DisplayElement(transIn=incoming, transOut=outgoing)
        self.assertIs(element.transIn, incoming)
        self.assertIs(element.transOut, outgoing)
        self.assertFalse(element.transOut.active)

    def test_duration_data_and_source_are_preserved(self):
        marker = object()
        element = DisplayElement(data=marker, duration=7, source='test')
        self.assertIs(element.data, marker)
        self.assertEqual(element.duration, 7)
        self.assertEqual(element.source, 'test')

    def test_repr_distinguishes_blank_and_neighbor_image(self):
        from transition.transition import Transition
        for use_other, label in ((False, 'Blank'), (True, 'Image')):
            with self.subTest(use_other=use_other):
                transition = Transition(name='Example', duration=20, steps=3,
                                        useOther=use_other)
                self.assertEqual(repr(transition), f'<Transition Example, 20 ms, #3, {label}>')
