"""Tests for the autoencoder (learned baseline)."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import autoencoder as ae   # noqa: E402
import signals as sg       # noqa: E402

QUIET_S = 8


class AutoencoderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = {True: ae.train_for(True, seed=0), False: ae.train_for(False, seed=0)}

    def recording(self, tech, acoustic, seed):
        rng = np.random.default_rng(seed)
        make = sg.make_acoustic if acoustic else sg.make_rf
        extra = {} if acoustic else {"fc_mhz": 50}
        quiet, _ = make(None, QUIET_S, rng)
        attack, _ = make(tech, 25, rng, **extra)
        return np.vstack([quiet, attack])

    def test_training_lowers_the_error(self):
        rng = np.random.default_rng(3)
        frames, _ = sg.make_acoustic(None, 40, rng)
        model = ae.Autoencoder(seed=1)
        model.fit(frames, epochs=1)
        before = model.errors(frames).mean()
        model.fit(frames, epochs=40)
        self.assertLess(model.errors(frames).mean(), before)

    def test_threshold_is_set(self):
        for model in self.models.values():
            self.assertGreater(model.threshold, 0)

    def test_quiet_room_gives_no_alert(self):
        rng = np.random.default_rng(21)
        quiet, _ = sg.make_acoustic(None, 120, rng)
        self.assertIsNone(self.models[True].detect(quiet))
        quiet_rf, _ = sg.make_rf(None, 120, rng)
        self.assertIsNone(self.models[False].detect(quiet_rf))

    def test_every_channel_is_detected_after_it_starts(self):
        for tech in sg.ACOUSTIC_TECHNIQUES + sg.RF_TECHNIQUES:
            with self.subTest(channel=tech):
                acoustic = tech in sg.ACOUSTIC_TECHNIQUES
                t = self.models[acoustic].detect(self.recording(tech, acoustic, seed=5))
                self.assertIsNotNone(t)
                self.assertGreaterEqual(t, QUIET_S)          # not before the emitter starts
                self.assertLess(t - QUIET_S, 20)


if __name__ == "__main__":
    unittest.main()
