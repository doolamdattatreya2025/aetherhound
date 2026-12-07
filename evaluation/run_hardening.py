"""Hardening test: can an attacker beat the detector by sending more slowly?

A slow attacker stretches every bit (2x or 4x longer). The secret still arrives, but the
signal switches less often, which may keep it under the detector's keying rules.
For each channel and slowdown we record:
  - whether the secret still arrived intact,
  - how often the statistical detector raised an alert, and after how long,
  - how much of the secret had already leaked when the alert came.

Run from the repository root:
    python evaluation/run_hardening.py            # 6 trials per condition
    python evaluation/run_hardening.py --quick    # 2 trials
"""
import argparse
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import attacker as at   # noqa: E402
import detector as dt   # noqa: E402
import signals as sg    # noqa: E402

TECHNIQUES = sg.ACOUSTIC_TECHNIQUES + sg.RF_TECHNIQUES
LEVEL = {"ultrasonic": -54, "fan": -42, "disk": -52, "carrier": -88, "video": -88}
NAME = {"ultrasonic": "Ultrasonic", "fan": "Fan-speed", "disk": "Disk-seek", "carrier": "RF", "video": "RF"}
SLOWDOWNS = [1, 2, 4]
SECRET = b"KEY-9F3A"                  # 8 bytes
QUIET_S = 8


def trial(tech, factor, seed):
    rng = np.random.default_rng(seed)
    acoustic = tech in sg.ACOUSTIC_TECHNIQUES
    sym_ms = at.DEFAULT_SYM_MS[tech] * factor
    r = at.run_attack(tech, SECRET, rng, sym_ms=sym_ms, fc_mhz=50, level=LEVEL[tech])
    quiet, _ = (sg.make_acoustic if acoustic else sg.make_rf)(None, QUIET_S, rng)
    events, _ = (dt.monitor_acoustic if acoustic else dt.monitor_rf)(np.vstack([quiet, r["frames"]]))
    hits = [e.time - QUIET_S for e in events
            if e.kind == "raised" and e.detector == NAME[tech] and e.time >= QUIET_S]
    delay = hits[0] if hits else None
    if delay is None:
        leaked = 1.0
    else:   # the first 32 bits are header and length; secret bits follow
        leaked = min(max(int(delay / (sym_ms / 1000)) - 32, 0), 8 * len(SECRET)) / (8 * len(SECRET))
    return r["success"], delay, leaked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=6)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"))
    args = ap.parse_args()
    n = 2 if args.quick else args.trials
    os.makedirs(args.out, exist_ok=True)

    rows = []
    for tech in TECHNIQUES:
        for f in SLOWDOWNS:
            res = [trial(tech, f, 900 + i) for i in range(n)]
            delays = [d for _, d, _ in res if d is not None]
            rows.append({
                "technique": tech, "slowdown": f, "trials": n,
                "secret_received_rate": round(sum(s for s, _, _ in res) / n, 2),
                "detected_rate": round(len(delays) / n, 2),
                "mean_alert_delay_s": round(float(np.mean(delays)), 1) if delays else "",
                "secret_leaked_before_alert_pct": round(100 * float(np.mean([l for _, _, l in res])), 1)})
        print(f"{tech} done")
    path = os.path.join(args.out, "hardening_slow_attacker.csv")
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"\n=== Slow attacker ({n} trials per condition, {len(SECRET)}-byte secret) ===")
    print(f"{'channel':11s} {'slower':>6s} {'secret ok':>10s} {'detected':>9s} {'alert after':>12s} {'leaked first':>13s}")
    for r in rows:
        d = f"{r['mean_alert_delay_s']} s" if r["mean_alert_delay_s"] != "" else "-"
        print(f"{r['technique']:11s} {r['slowdown']:>5d}x {r['secret_received_rate'] * 100:9.0f}% "
              f"{r['detected_rate'] * 100:8.0f}% {d:>12s} {r['secret_leaked_before_alert_pct']:12.0f}%")
    print(f"\nResults written to {path}")


if __name__ == "__main__":
    main()
