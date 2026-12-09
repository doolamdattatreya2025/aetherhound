# AetherHound: Demo Script and Viva Notes

Author: Doolam Dattatreya

## 1. What the project is, in 30 seconds

AetherHound is a software-only lab. It simulates an air-gapped room and five covert channels
(ultrasonic, fan speed, disk noise, radio carrier, video-cable leakage). A detector learns what
the room normally looks like, then flags signals that switch on and off like data. An attacker
simulation sends a CRC-protected secret through each channel, so we can measure speed, errors and
how much leaks before the alert. Everything is simulated. No real SDR or microphones were used.

## 2. Demo script (about 4 minutes)

1. **GitHub.** Show the folders `src`, `tests`, `evaluation`, `docs` and the commit history.
2. **Detector.** `python src/detector.py`. All five channels alert within a few seconds, with
   0 false alarms before the attack.
3. **Dashboard.** `python src/dashboard.py --channel fan`. It calibrates for 8 seconds, then the
   red banner appears and the waterfall shows the two fan tones.
4. **Attacker.** `python src/attacker.py`. The secret arrives on all five channels with BER 0.000.
5. **Autoencoder.** `python src/autoencoder.py`. The learned baseline finds all five channels.
6. **Tests.** `python -m unittest discover -s tests`. 37 tests, OK.
7. **Results.** Open `evaluation/results/sensitivity_tradeoff.png` and `docs/report-part2.md`.

## 3. Key numbers to remember

- Default detection: 100% on all five channels. Mean time to detect: 1 to 2.5 seconds.
- Sensitivity cliff: at +7 dB or lower, about 150 to 280 false alarms per hour. At +8 dB or
  higher, none were seen. Default threshold: +9 dB.
- Attacker speeds: 2.5 to 8.3 bits per second by default.
- The alert comes after 0.8 to 2.2 seconds. No secret bits had leaked by then.
- Slow disk attacker (4 times slower): alert after 82.6 seconds, about 56% of the secret leaked.
- Autoencoder: faster on strong signals, much weaker on weak ones.
- 37 unit tests, all passing.

## 4. Likely questions and short answers

**What is an air gap and why does it still leak?**
It means no network connection. A running computer still makes sound and radio emissions, and
malware can control them to carry bits out.

**What is a covert channel?**
A hidden way to send data using something that was never meant to carry data.

**How does the detector work?**
It averages each frequency bin over the first 3 seconds to get a baseline. A bin more than 9 dB
above baseline for 2 frames is "on". A bin that switches on and off several times in a window is
treated as keyed data.

**Why does it ignore steady tones?**
A steady tone, such as a new fan, carries no data. It is listed but does not raise an alert.

**How does it avoid false alarms from clicks?**
If more than 25% of bins rise in one frame, it is a click, so those frames are ignored.

**How does it detect FSK?**
Two keyed lines that take turns, with a ratio below 0.2, are labelled FSK.

**How does it detect the video cable?**
Three lines 25 MHz apart switch together, so they are labelled as linked lines.

**How does it detect the disk?**
It adds up the energy from 1.5 to 6 kHz and counts bursts. Three or more bursts in the window,
with the energy on less than 80% of the time, count as keyed.

**What is FFT, a bin and a dB?**
FFT turns a slice of sound into how loud each pitch is. A bin is one pitch slot (about 23 Hz for
sound). A dB is a log scale of power, where +10 dB is ten times the power.

**What is in the attacker's frame?**
A 16-bit preamble, an 8-bit sync word, a length byte, the payload and an 8-bit CRC.

**Why a CRC?**
It tells the receiver if any bit was flipped, so a damaged secret is not accepted.

**Why does the alert come before the secret leaks?**
The preamble alternates 1 and 0, which looks like keyed data. The detector reacts during the
first few seconds, before the secret starts after the 32-bit header.

**What does the sensitivity cliff mean?**
Below about +8 dB, normal room noise crosses the threshold, so false alarms jump. Above it,
weak emitters are missed more often. The threshold is always a balance.

**What is an autoencoder and how did you use it?**
A small network trained only on normal sound to rebuild its input. A covert signal rebuilds
badly, so the error rises and that raises the alert. I wrote it in NumPy.

**Which detector is better?**
Neither on its own. The autoencoder is faster on strong signals, and the statistical one is
better on weak ones.

**How can the detector be beaten?**
By sending very slowly. A 4 times slower disk channel was caught only after 82.6 seconds,
because the disk window is too short. A longer window for slow channels would help.

**Why a simulation and not real hardware?**
The team chose a software-only version. The detectors work on spectrum frames, so the same
design applies to real recordings, but the thresholds would need retuning.

**What would you do next?**
Test on real microphone and SDR recordings, add a longer window for slow channels, combine the
two detectors, and try attackers that imitate room noise.

## 5. Be honest about

- Everything is simulated, so the numbers are not real-world accuracy.
- "0 false alarms" means none were seen in the recordings used.
- The attacker model is basic.
- If you do not know an answer, say how you would find out.
