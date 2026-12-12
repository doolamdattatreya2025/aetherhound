# AetherHound: Presentation Outline

Author: Doolam Dattatreya
About 10 slides, 5 to 7 minutes, plus the live demo.

## Slide 1. Title
AetherHound: Air-Gapped RF & Acoustic Covert Channel Detector.
Name, Infotact Solutions, Cyber Security, Batch-23.

## Slide 2. The problem
- An air-gapped computer has no network.
- A running computer still makes sound and radio emissions.
- Malware on it can control them to send bits out.
- A phone or radio nearby records the signal.

## Slide 3. Five covert channels
Ultrasonic FSK, fan speed, disk seeks, keyed radio carrier, video-cable leakage.
One line each on how the bits are carried.

## Slide 4. Approach: a software-only lab
- Simulated room, emitters, microphone and radio receiver.
- Detectors see only the mixed signal, never the emitter's data.
- Hardware from the brief was replaced by simulation. Say this clearly.

## Slide 5. How the statistical detector works
Baseline, 9 dB threshold, keying rule, steady tones listed not alerted, pairing and linking,
burst watch for disk, click guard, alert hold.

## Slide 6. The attacker side
Frame: preamble, sync, length, payload, CRC. The receiver finds the start from the header.
Measured: data rate, bit error rate, secret received intact.

## Slide 7. Learned baseline
An autoencoder trained only on normal room sound. A covert signal rebuilds badly, so the error rises.

## Slide 8. Results
- 100% detection at default settings, 1 to 2.5 seconds.
- Sensitivity cliff between +7 and +8 dB.
- The alert comes before any secret bit leaks.
- Autoencoder: faster on strong signals. Statistical: better on weak ones.
Use `evaluation/results/sensitivity_tradeoff.png`.

## Slide 9. Weakness found
A 4 times slower disk attacker is caught only after 82.6 seconds, with about 56% of the secret
leaked. The disk window is too short for slow bursts.

## Slide 10. Limits and next steps
Simulated signals, thresholds tuned for the simulator. Next: real recordings, a longer window for
slow channels, combining both detectors.

## Demo order
1. `python src/dashboard.py --channel fan`
2. `python src/attacker.py`
3. `python -m unittest discover -s tests`
