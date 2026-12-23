# Essay Icey: unofficial Japanese version (patch script)

By satoru.net. Play it here: https://8bit-hub.satoru.net/run/essayicey_ja . Made with the help of an AI assistant (Claude).

`build.py` reads the original `essay_icey.nes` and `chucks_prg.p65`, and writes a patched ROM.
It only needs Python 3 (no extra packages).

Put this folder in the root of the `essay_icey` repository as `ja/`, then run:

    python3 ja/build.py essay_icey_ja.nes

Expected MD5: original `b632e9f7bffeeaa5a77ddb18787fe35d`, result `1d1c73577fdcb91cdf451169f4846240`.

## What it changes

- All dialogue, the ending text and the title-screen subtitle are in Japanese.
- Dialogue appears one character at a time, with a different voice for each character (played on the DMC channel).
- Walking is 2x faster, or 4x while holding B.
- Fix: the dialogue window is now cleared one row per vblank, so its border no longer breaks.

## Files

- `build.py`: the patch script (the comments are in Japanese)
- `text.py`: the Japanese text
- `kana8.json`: 8x8 kana glyphs, from Misaki Gothic 2nd by Num Kadoma (free font license): https://littlelimit.net/misaki.htm
