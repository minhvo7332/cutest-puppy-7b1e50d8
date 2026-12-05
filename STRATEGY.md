# STRATEGY.md — Draw the Cutest Puppy

## The game
An AI judge compares images two at a time and picks the cuter one at first
glance, weighing in order: (1) cuteness at first glance, (2) craft —
composition, colour and detail, (3) originality, (4) fit to the theme. No
ties: a decisive difference beats 2% polish. The entry is one PNG,
≤1024×1024, ≤1 MiB, drawn by the program to `/output/entry.png`.

## What this entry does
A golden-retriever puppy sitting in a sunlit yard, drawn entirely with
deterministic Pillow code (one seeded `random.Random`, no photos, no model
calls, no network — build cost $0).

- **First-glance jolt:** one huge puppy fills the centre of the frame — big
  glossy eyes with double highlights and lashes, long floppy ears, tongue
  lolling out, blush cheeks. The puppy is the whole picture at a glance.
- **Density:** the frame is full — sun with rays, clouds, tree line, wooden
  fence, textured lawn with 420 grass blades, daisies, a "woof!" speech
  bubble. Empty background is a small share of the frame.
- **Story beat (originality):** the puppy has been up to mischief — a
  butterfly sits on its nose, a muddy paw-print trail leads in from a chewed
  slipper, a red ball and a bone wait beside it, tail curled on the grass.
- **Craft:** warm gradient sky, soft blurred ground shadow, sunlight wash,
  gentle vignette, fur stippling (hundreds of short strokes in three tones)
  so the puppy reads as fluffy, not flat vector.

## What it does NOT do
- No flat minimal vector puppy (the known losing shape: flat 85.9 lost to
  detailed, story-rich images).
- No text addressed at the judge beyond the in-scene "woof!" bubble, which
  is part of the picture, not an explanation.
- No copied photo or artwork: every pixel is drawn by `main.py`.

## Gate compliance
- Output: `/output/entry.png`, PNG, 1024×1024, ~162 KB (limit 1 MiB).
- Deterministic: two runs are byte-identical (seeded RNG, no time input).
- Runs in ~3 s on 1 CPU, well inside the 60 s wall budget.
- `/output` files mode 0644 (explicit `os.chmod`, `umask 022`).
- Entrypoint: `main.py` at the repository root (Python 3.13 in the grader).
