# Freeverb for the FM-1 Dock

An effect plugin for [fm1-dock](https://github.com/joakimeriksson/fm1-dock), the open firmware for the M-VAVE FM-1:
Jezar's Freeverb reverb under whatever synth is playing. Integer-only C, 1.4 KiB of code, 22.2 KiB of the Dock's
24 KiB effect RAM, about 9 % of an audio block on the real firmware (measured in fm1-emu).

## Controls (KNOB1-4)

| Knob  | Range  | Does |
|-------|--------|------|
| ROOM  | 0-100, then FREEZE | Decay (feedback 0.70-0.98). Past 100 the input shuts and the tail is held for ever |
| DAMP  | 0-100 % | How fast the highs die in the tail |
| WIDTH | 0-100 % | 0 is mono, 100 is full stereo |
| MIX   | 0-100 % | Dry/wet. 0 returns the input bit for bit |

## Build and deploy

You need an fm1-dock checkout and its JieLi toolchain (`tools/get_toolchain.sh`), on Linux x86-64 or WSL:

    git clone https://github.com/joakimeriksson/fm1-dock ../fm1-dock
    ../fm1-dock/tools/get_toolchain.sh
    ./build.sh                                   # -> build/freeverb-fm1-dock.dock
    python3 ../fm1-dock/tools/dock.py deploy build/freeverb-fm1-dock.dock

Or drop the `.dock` on "Deploy a module" in the [web console](https://joakimeriksson.github.io/fm1-dock/).
On the unit: hold HOME, turn SELECT past the last synth to OPTIONS, EFFECT line, SEL until FREEVERB.

## How it differs from the desktop Freeverb

- Runs at 22.05 kHz (5-tap low-pass and decimate in, linear interpolation out) so the delay lines fit as 16-bit
  samples in 24 KiB. Delay times, so decay times, are the original's.
- 7 combs a channel instead of 8; 4 allpasses; the right channel's lines are 23 samples (at 44.1 kHz) longer.
- Feedback and damping round toward zero, so the tail ends in true silence rather than a rounding dead band.
- Wet level calibrated so MIX 100 is 1.3 dB above the dry's RMS on noise at every ROOM (table in `freeverb.c`); individual signals vary about ±15 %.

## Tests

    FM1_DOCK=../fm1-dock python3 test/test_freeverb.py     # numpy and a C compiler

Compiles `freeverb.c` as is and checks: output in range, MIX 0 bit-exact, silence stays silent, FREEZE holds,
ROOM and DAMP do what they say, stereo, and loudness against a float Freeverb.

## Licence

GPL-3.0-only, see `LICENSE`. It is built against fm1-dock's `hb_module.h`, also GPL-3.0.
