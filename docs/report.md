# AetherHound: Air-Gapped RF & Acoustic Covert Channel Detector

Project report, part 1 (problem and design)
Author: Doolam Dattatreya
Internship: Infotact Solutions, Cyber Security, Batch-23

## 1. Summary

An air-gapped computer has no network connection, but malware on it can still send data out
through sound and radio signals. AetherHound is a software-only lab. It simulates a room with
a microphone and a radio receiver, simulates covert emitters that leak data, and detects them.
It also simulates the attacker's sender and receiver, so we can measure how fast data leaks
and whether the detector raises an alert first.

No real hardware is used. The project brief describes an SDR receiver and ultrasonic
microphones. This version replaces them with simulated signals. The detectors work on
spectrum frames, so the same design applies to real recordings.

## 2. Problem

Air-gapped machines hold sensitive data such as keys and internal documents. Removing the
network blocks normal attacks, but a running computer still makes sound and radio emissions.
Malware that is already on the machine can control fans, disk activity, speakers and the
display output to carry bits out. A phone or radio receiver nearby can record the signal and
decode it later.

The aim of this project is to notice these channels while they are running.

## 3. Threat model in short

- The attacker already has malware on the air-gapped machine. How it got there is out of scope.
- The attacker has a receiver close enough to pick up the signal.
- The channels are slow, so only small, high-value data such as keys is leaked.
- Only passive detection is covered. There is no jamming.

The full threat model is in `docs/threat-model.md`.

### Channels covered

| Channel | Medium | How data is carried |
|---|---|---|
| Ultrasonic FSK | Sound | Two tones near 19 kHz, one for each bit value |
| Fan speed | Sound | The fan tone shifts between two speeds |
| Disk seeks | Sound | Short bursts in the 1.5 to 6 kHz band |
| Keyed carrier | Radio | One narrow radio line switched on and off |
| Video-cable leakage | Radio | Several harmonic lines that switch together |

## 4. Design

### 4.1 Simulated room (`src/signals.py`)

The room is built from spectrum frames. Sound frames use a 48 kHz sample rate and a 2048-point
FFT with a hop of 1024, so one frame is about 21 ms and there are 1024 bins of about 23 Hz.
Radio frames have 800 bins of 250 kHz, covering 0 to 200 MHz. The room noise has a steady
hum, a slowly drifting low-frequency floor and a few fixed radio carriers. The detectors only
ever see the mixed signal and never the emitter's own data.

### 4.2 Statistical detector (`src/detector.py`)

1. **Baseline.** Learn the normal level of every frequency bin during the first 3 seconds.
2. **Threshold.** A bin counts as "on" when it stays 9 dB above its baseline for 2 frames.
3. **Keying.** A bin that switches on and off repeatedly is treated as data. A steady new tone
   is listed but does not raise an alert.
4. **Pairing and linking.** Two keyed lines that take turns indicate FSK. Several keyed lines
   that switch together indicate a harmonic source such as a display cable.
5. **Burst watch.** For disk noise, the total energy in the 1.5 to 6 kHz band is tracked and
   bursts are counted.
6. **Impulse guard.** A click that raises most bins at once is ignored.
7. **Alert logic.** An alert is raised after a short hold time and cleared after a longer one,
   so it does not flicker.

### 4.3 Attacker side (`src/attacker.py`)

The sender frames the secret as a 16-bit preamble (1010...), an 8-bit sync word, a length byte,
the payload and an 8-bit CRC. It plays the bits through one of the five channels. The receiver
only gets the spectrum frames. It searches for the start of the frame, reads the bits, and
checks the CRC. This gives the data rate, the bit error rate and whether the secret arrived
intact.

### 4.4 Terminal dashboard (`src/dashboard.py`)

A live waterfall of the spectrum in the terminal, with one status line per detector and a
flashing red banner when a covert channel is found. Every alert is also written to a log
file with the time and frequency. The display is drawn well above 30 frames per second.

### 4.5 Learned baseline (`src/autoencoder.py`)

A small autoencoder written in NumPy is trained only on normal room sound. It learns what a
normal frame looks like and measures how badly it can rebuild a new one. A covert signal is
rebuilt poorly, so the error rises. Errors are averaged over about half a second, and the
worst few frequency groups set the score. The alert threshold is set from separate normal
recordings.

## 5. How the parts fit together

```
signals.py  ->  detector.py   ->  dashboard.py
   |   \          autoencoder.py
   |    \
   |     ->  attacker.py  (sender and receiver)
   |
tests/ and evaluation/ use all of the above
```

A diagram of the system is in `docs/architecture.html`.

## 6. Testing

The project has 37 unit tests. They cover the signal generators, each detector, the attacker's
framing and receiver, the dashboard and the autoencoder. Run them with:

```
python -m unittest discover -s tests -v
```

## 7. Limits

- All signals are simulated and simplified. Real rooms are noisier and more varied.
- Thresholds are tuned for the simulator and would need retuning on real recordings.
- A channel that is already running while the baseline is learned can be missed.
- The attacker model is simple. It does not try to hide from the detector.

Results and discussion are in part 2.
