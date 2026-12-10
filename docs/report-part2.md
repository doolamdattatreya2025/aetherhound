# AetherHound: Results and Discussion

Project report, part 2 (results and discussion)
Author: Doolam Dattatreya
Part 1 (problem and design) is in `docs/report.md`.

All numbers come from the scripts in `evaluation/`. The tables are in `evaluation/results/`.
Every signal is simulated, so the numbers show how the design behaves in the simulator and
not how it would behave in a real room.

## 1. How the tests were run

| Script | Question it answers |
|---|---|
| `run_evaluation.py` | How does the statistical detector react to emitter level, room noise and its threshold? |
| `run_attacker_eval.py` | How fast and how quiet can the attacker be, and how much leaks before the alert? |
| `compare_detectors.py` | How does the autoencoder compare with the statistical detector? |
| `run_hardening.py` | Can an attacker evade the detector by sending more slowly? |

Each test runs 6 to 20 trials per condition with a different random seed. A trial is one
simulated recording: 8 seconds of quiet room, then the emitter switches on.

## 2. Detection at the normal emitter level

With the default settings (threshold +9 dB), the statistical detector found all five channels
in 20 of 20 trials. The average time from the emitter starting to the alert was:

| Channel | Detected | Mean time to detect |
|---|---|---|
| Ultrasonic FSK | 100% | 1.0 s |
| Fan speed | 100% | 2.1 s |
| Disk seeks | 100% | 2.5 s |
| Keyed carrier | 100% | 1.4 s |
| Video-cable leakage | 100% | 1.4 s |

Fan and disk are slower because their signals switch slowly, so the detector needs a longer
window to see the keying.

## 3. How quiet can the emitter be?

Lowering the emitter level shows how much margin the detector has. The weakest level that was
still detected in at least 90% of trials was 8 dB below the default for ultrasonic and fan,
and 4 dB below the default for disk, carrier and video. At 12 dB below the default, almost
nothing was detected.

## 4. The sensitivity trade-off

The threshold sets how far above its baseline a bin must rise to count. It was swept from
+5 to +15 dB with a weak emitter (8 dB below the default). False alarms were counted over
quiet-room recordings.

| Threshold | Detection of weak emitter (average of 5 channels) | False alarms per hour |
|---|---|---|
| +5 dB | 100% | about 236 to 268 |
| +7 dB | about 99% | about 146 to 278 |
| +8 dB | 64% | 0 |
| +9 dB (default) | 38% | 0 |
| +11 dB | about 1% | 0 |

There is a sharp cliff between +7 and +8 dB. At +7 dB or lower, normal room noise crosses
the threshold and the detector raises hundreds of false alarms an hour. At +8 dB or higher
there were none, but weak emitters are missed more often. Zero false alarms means none were
seen in the recordings used, not that none can ever happen.

The default of +9 dB was chosen to avoid false alarms. The price is that very weak emitters
are missed, especially on the radio channels.

## 5. The attacker's view

A 16-byte secret was sent through each channel (10 trials per condition).

**Speed.** Sending faster raises the bit error rate until the secret no longer arrives.

| Channel | Default speed | Fastest speed that still delivered the secret in all trials |
|---|---|---|
| Ultrasonic | 8.3 bps | 16.7 bps (33 bps worked in 70% of trials) |
| Fan | 2.5 bps | 5 bps (10 bps failed) |
| Disk | 3.3 bps | 13.3 bps (the fastest tested) |
| Carrier | 6.25 bps | 6.25 bps (8.3 bps worked in 90%) |
| Video | 6.25 bps | 12.5 bps (25 bps failed) |

**Power.** A quieter emitter also loses the secret. The secret arrived in every trial only
when the emitter was within 4 dB of its default level (8 dB for the fan). At 12 dB below the
default, the secret almost never arrived.

**The race against the detector.** The detector raised its alert after 0.8 to 2.2 seconds.
The full transmission takes 20 to 67 seconds, and the first 32 bits are header and length.
So no secret bits had leaked when the alert was raised, in any channel.

| Channel | Alert after | Full transmission |
|---|---|---|
| Ultrasonic | 0.8 s | 20.2 s |
| Fan | 1.8 s | 67.2 s |
| Disk | 2.2 s | 50.4 s |
| Carrier | 1.0 s | 26.9 s |
| Video | 0.9 s | 26.9 s |

The alert comes early because the header alternates 1 and 0, which looks like keyed data.

## 6. Autoencoder against the statistical detector

An autoencoder trained only on normal room sound was compared with the statistical
detector (10 trials per condition). Neither raised a false alarm in 20 quiet-room recordings
of 3 minutes.

| Channel | Level | Statistical | Autoencoder |
|---|---|---|---|
| Ultrasonic | normal | 100%, 0.9 s | 100%, 0.4 s |
| Fan | normal | 100%, 2.2 s | 100%, 0.3 s |
| Disk | normal | 100%, 3.3 s | 80%, 3.1 s |
| Carrier | normal | 100%, 1.3 s | 100%, 0.7 s |
| Video | normal | 100%, 1.1 s | 100%, 0.4 s |
| Ultrasonic | 8 dB lower | 90% | 0% |
| Fan | 8 dB lower | 100% | 20% |
| Disk | 8 dB lower | 40% | 0% |
| Carrier and video | 8 dB lower | 0% | 0% |

The autoencoder reacts faster to strong signals. The statistical detector is clearly better
on weak ones. This suggests using both: the autoencoder for quick warning on strong signals
and the statistical detector for weak ones.

## 7. Hardening: a slow attacker

The attacker stretched every bit to 2 and 4 times its normal length (6 trials, 8-byte
secret). The secret still arrived in every trial. The detector still caught every channel
at every speed, with one exception.

| Channel | 1x | 2x | 4x |
|---|---|---|---|
| Ultrasonic | 0.8 s | 1.0 s | 1.1 s |
| Fan | 1.6 s | 2.1 s | 3.5 s |
| Disk | 2.2 s | 3.4 s | **82.6 s** |
| Carrier | 1.0 s | 1.0 s | 0.8 s |
| Video | 1.0 s | 1.3 s | 0.8 s |

At 4 times slower, the disk channel was not caught until 82.6 seconds, by which time about
56% of the secret had leaked. The disk detector's window is about 4 seconds, and slow
bursts rarely fall inside it often enough to count as keyed. A longer window for slow
channels would likely fix this, but it would also react more slowly to fast ones.

## 8. Discussion

- **What works.** Both detectors find strong covert signals within seconds and raise no
  false alarms in the quiet-room tests. The alert comes before any secret bit is sent.
- **What is weak.** Weak emitters, especially the radio channels, are missed at the default
  threshold. A very slow disk attacker partly evades the detector.
- **The trade-off.** Sensitivity and false alarms pull in opposite directions. The default
  favours few false alarms.
- **Why two detectors.** They fail in different places, so together they cover more.

## 9. Limits

- All signals are synthetic. Real rooms have more varied noise, so the thresholds would
  need retuning on real recordings.
- The false alarm rate was measured over a limited amount of simulated quiet time.
- A channel already running while the baseline is learned can be missed.
- The attacker only tried changing speed and level. It did not try to imitate room noise.
- The hardware in the project brief (SDR, ultrasonic microphones) was replaced by simulation.

## 10. Future work

- Use real microphone and SDR recordings to retune the thresholds.
- Use a longer window for slow channels, and test again.
- Combine the two detectors into one alert decision.
- Test attackers that hide inside normal room noise.
