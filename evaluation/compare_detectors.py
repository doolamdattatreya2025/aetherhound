"""Compare the statistical detector with the autoencoder.

For every channel, at the normal emitter level and at 8 dB below it, each detector
sees 8 s of quiet room followed by 25 s with the emitter on. We record how often
each one raises an alert after the emitter starts, how long it takes, and how often
it raises an alert before the emitter starts (a false alarm). A separate quiet-room
run per trial adds the false alarm count.

Run from the repository root:
    python evaluation/compare_detectors.py            # 10 trials per condition
    python evaluation/compare_detectors.py --quick    # 3 trials
"""
import argparse
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import autoencoder as ae   # noqa: E402
import detector as dt      # noqa: E402
import signals as sg       # noqa: E402

TECHNIQUES = sg.ACOUSTIC_TECHNIQUES + sg.RF_TECHNIQUES
DEFAULT_LEVEL = {"ultrasonic": -54, "fan": -42, "disk": -52, "carrier": -88, "video": -88}
DETECTOR_NAME = {"ultrasonic": "Ultrasonic", "fan": "Fan-speed", "disk": "Disk-seek",
                 "carrier": "RF", "video": "RF"}
OFFSETS = [0, -8]
QUIET_S, ATTACK_S, FALSE_ALARM_S = 8, 25, 180


def stat_first_alert(frames, acoustic, tech):
    events, _ = (dt.monitor_acoustic if acoustic else dt.monitor_rf)(frames)
    hits = [e.time for e in events if e.kind == "raised" and e.detector == DETECTOR_NAME[tech]]
    return min(hits) if hits else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=10)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"))
    args = ap.parse_args()
    n = 3 if args.quick else args.trials
    os.makedirs(args.out, exist_ok=True)

    # [detector][technique][offset] -> list of delays (None = missed, negative = false alarm first)
    results = {d: {t: {o: [] for o in OFFSETS} for t in TECHNIQUES} for d in ("statistical", "autoencoder")}
    quiet_alarms = {"statistical": 0, "autoencoder": 0}
    quiet_runs = 0

    for trial in range(n):
        models = {True: ae.train_for(True, seed=trial), False: ae.train_for(False, seed=trial)}
        rng = np.random.default_rng(500 + trial)
        for tech in TECHNIQUES:
            acoustic = tech in sg.ACOUSTIC_TECHNIQUES
            make = sg.make_acoustic if acoustic else sg.make_rf
            for off in OFFSETS:
                args_em = {"level_dbfs" if acoustic else "level_dbm": DEFAULT_LEVEL[tech] + off}
                if not acoustic:
                    args_em["fc_mhz"] = 50
                quiet, _ = make(None, QUIET_S, rng)
                attack, _ = make(tech, ATTACK_S, rng, **args_em)
                frames = np.vstack([quiet, attack])
                for name, t in (("statistical", stat_first_alert(frames, acoustic, tech)),
                                ("autoencoder", models[acoustic].detect(frames))):
                    results[name][tech][off].append(None if t is None else t - QUIET_S)
        for acoustic in (True, False):
            quiet, _ = (sg.make_acoustic if acoustic else sg.make_rf)(None, FALSE_ALARM_S, rng)
            quiet_runs += 1
            quiet_alarms["autoencoder"] += models[acoustic].detect(quiet) is not None
            events, _ = (dt.monitor_acoustic if acoustic else dt.monitor_rf)(quiet)
            quiet_alarms["statistical"] += any(e.kind == "raised" for e in events)
        print(f"trial {trial + 1}/{n} done")

    rows = []
    for name in results:
        for tech in TECHNIQUES:
            for off in OFFSETS:
                v = results[name][tech][off]
                good = [x for x in v if x is not None and x >= 0]
                rows.append({
                    "detector": name, "technique": tech, "level_offset_db": off, "trials": n,
                    "detected_rate": round(len(good) / n, 2),
                    "mean_time_to_detect_s": round(float(np.mean(good)), 2) if good else "",
                    "alert_before_emitter": sum(1 for x in v if x is not None and x < 0)})
    path = os.path.join(args.out, "detector_comparison.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"\n=== Detector comparison ({n} trials per condition) ===")
    print(f"{'channel':11s} {'level':>6s} | {'statistical':^22s} | {'autoencoder':^22s}")
    for tech in TECHNIQUES:
        for off in OFFSETS:
            cells = []
            for name in ("statistical", "autoencoder"):
                r = next(x for x in rows if x["detector"] == name and x["technique"] == tech
                         and x["level_offset_db"] == off)
                t = f"{r['mean_time_to_detect_s']} s" if r["mean_time_to_detect_s"] != "" else "-"
                cells.append(f"{r['detected_rate'] * 100:4.0f}%  {t:>8s}")
            print(f"{tech:11s} {off:+4d} dB | {cells[0]:^22s} | {cells[1]:^22s}")
    print(f"\nQuiet-room false alarms ({quiet_runs} runs of {FALSE_ALARM_S} s): "
          f"statistical {quiet_alarms['statistical']}, autoencoder {quiet_alarms['autoencoder']}")
    print(f"Results written to {path}")


if __name__ == "__main__":
    main()
