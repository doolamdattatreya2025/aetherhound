"""Learned baseline for AetherHound: a small autoencoder trained only on normal room sound.

The statistical detector in detector.py looks for bins that switch on and off.
This model takes a different route, as the project brief describes: it learns what
a normal spectrum frame looks like, then reports how badly it can rebuild a new
frame. A frame with a covert signal in it is rebuilt poorly, so the error rises.

It is written in plain NumPy (no PyTorch), so it installs and runs anywhere.

    frame (dB) -> standardise -> group bins -> encoder -> small code -> decoder -> rebuilt frame
    error      = squared difference between the standardised frame and the rebuilt one,
                 averaged over the few worst-rebuilt groups

Run from the repository root:
    python src/autoencoder.py
"""
import numpy as np

import signals as sg

GROUP = 8            # this many neighbouring bins are merged (strongest one kept)
HIDDEN = 24          # code size of the autoencoder
TOP_K = 3           # a narrow signal spoils only a few groups, so score the worst few
SMOOTH = 24          # frames averaged before comparing with the threshold (about 0.5 s)
HOLD = 12            # smoothed frames in a row above the threshold before an alert


def _group(x):
    """(frames, bins) -> (frames, bins // GROUP), keeping the strongest bin of each group."""
    n = x.shape[1] // GROUP * GROUP
    return x[:, :n].reshape(len(x), -1, GROUP).max(axis=2)


class Autoencoder:
    def __init__(self, hidden=HIDDEN, seed=0):
        self.hidden = hidden
        self.rng = np.random.default_rng(seed)
        self.mean = self.std = None
        self.threshold = None

    # ---- training ----------------------------------------------------------
    def fit(self, frames, epochs=60, lr=0.01, batch=128):
        """Learn from normal frames only. Returns the final training error."""
        x = _group(frames)
        self.mean, self.std = x.mean(axis=0), x.std(axis=0) + 1e-6
        z = (x - self.mean) / self.std
        d = z.shape[1]
        r = self.rng
        self.w1 = r.normal(0, 1 / np.sqrt(d), (d, self.hidden))
        self.b1 = np.zeros(self.hidden)
        self.w2 = r.normal(0, 1 / np.sqrt(self.hidden), (self.hidden, d))
        self.b2 = np.zeros(d)
        params = [self.w1, self.b1, self.w2, self.b2]
        m = [np.zeros_like(p) for p in params]
        v = [np.zeros_like(p) for p in params]
        step = 0
        for _ in range(epochs):
            order = r.permutation(len(z))
            for i in range(0, len(z), batch):
                xb = z[order[i:i + batch]]
                h = np.tanh(xb @ self.w1 + self.b1)
                out = h @ self.w2 + self.b2
                g_out = 2 * (out - xb) / xb.size
                g_w2, g_b2 = h.T @ g_out, g_out.sum(axis=0)
                g_h = (g_out @ self.w2.T) * (1 - h ** 2)
                g_w1, g_b1 = xb.T @ g_h, g_h.sum(axis=0)
                step += 1
                for k, (p, g) in enumerate(zip(params, [g_w1, g_b1, g_w2, g_b2])):   # Adam
                    m[k] = 0.9 * m[k] + 0.1 * g
                    v[k] = 0.999 * v[k] + 0.001 * g * g
                    p -= lr * (m[k] / (1 - 0.9 ** step)) / (np.sqrt(v[k] / (1 - 0.999 ** step)) + 1e-8)
        return float(self.errors(frames).mean())

    # ---- scoring -------------------------------------------------------------
    def errors(self, frames):
        """Squared rebuild error of every group in every frame, shape (frames, groups)."""
        z = (_group(frames) - self.mean) / self.std
        out = np.tanh(z @ self.w1 + self.b1) @ self.w2 + self.b2
        return (out - z) ** 2

    def score(self, frames):
        """One number per frame. Higher means less like normal.

        Each group's error is averaged over the last SMOOTH frames (about half a
        second), so random noise averages out but a signal that keeps coming back
        does not. The score is the mean of the TOP_K worst groups.
        """
        e = self.errors(frames)
        kernel = np.ones(SMOOTH) / SMOOTH
        avg = np.apply_along_axis(lambda col: np.convolve(col, kernel, mode="full")[:len(col)], 0, e)
        return np.sort(avg, axis=1)[:, -TOP_K:].mean(axis=1)

    def calibrate(self, normal_frames, margin=1.25):
        """Set the alert threshold from fresh normal frames (not the ones used to train)."""
        self.threshold = float(self.score(normal_frames)[SMOOTH:].max() * margin)
        return self.threshold

    def detect(self, frames):
        """Run over a recording. Returns the time (seconds) of the first alert, or None."""
        above = self.score(frames) > self.threshold
        above[:SMOOTH] = False                       # the average is not full yet
        run = 0
        for i, flag in enumerate(above):
            run = run + 1 if flag else 0
            if run >= HOLD:
                return (i + 1) * sg.FRAME_S
        return None


def train_for(acoustic, seed=0, train_s=90, calib_s=60):
    """Train a model on a simulated normal room and calibrate its threshold."""
    rng = np.random.default_rng(seed)
    make = (lambda s: sg.make_acoustic(None, s, rng)[0]) if acoustic else (lambda s: sg.make_rf(None, s, rng)[0])
    model = Autoencoder(seed=seed)
    model.fit(make(train_s))
    model.calibrate(make(calib_s))
    return model


if __name__ == "__main__":
    import time
    QUIET_S, ATTACK_S = 8, 25
    t0 = time.time()
    rng = np.random.default_rng(11)
    print("Training on 90 s of normal room sound for each medium...")
    models = {True: train_for(True), False: train_for(False)}
    print(f"Done in {time.time() - t0:.0f} s. Checking each channel (8 s quiet, then the emitter):\n")
    for tech in sg.ACOUSTIC_TECHNIQUES + sg.RF_TECHNIQUES:
        acoustic = tech in sg.ACOUSTIC_TECHNIQUES
        make = sg.make_acoustic if acoustic else sg.make_rf
        extra = {} if acoustic else {"fc_mhz": 50}
        quiet, _ = make(None, QUIET_S, rng)
        attack, _ = make(tech, ATTACK_S, rng, **extra)
        t = models[acoustic].detect(np.vstack([quiet, attack]))
        if t is None:
            print(f"{tech:11s} not detected")
        elif t < QUIET_S:
            print(f"{tech:11s} false alarm at {t:.1f} s (before the emitter started)")
        else:
            print(f"{tech:11s} detected {t - QUIET_S:.1f} s after the emitter started")
    quiet, _ = sg.make_acoustic(None, 120, rng)
    print(f"\nQuiet room, 120 s: {'false alarm' if models[True].detect(quiet) is not None else 'no false alarm'}")
