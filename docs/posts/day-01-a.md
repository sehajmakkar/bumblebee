# day-01-a · midday · hook: measured mic→speaker latency

## Main (257 chars)
```
Building Bumblebee — Day 1
Before any AI, I built a ruler: play a chirp, record it, cross-correlate.
My Mac's real mic→speaker round trip is 2.6x what the audio driver reports.
Goal is a Hinglish voice agent that replies in under 1s, so I'm measuring first.
```

## Alternative (218 chars)
```
Building Bumblebee — Day 1
Step one of a sub-second Hinglish voice agent wasn't AI. It was measuring audio.
Driver says 7 ms round trip. Chirp + cross-correlation says 18 ms.
You can't fix latency you haven't measured.
```

**Attach:** Screenshot of `labs/01_roundtrip.py` output (high vs low buffers, 'PortAudio claims').
