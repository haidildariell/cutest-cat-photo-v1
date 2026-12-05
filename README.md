[![make.fun](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/haidildariell/cutest-cat-photo-v1/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/haidildariell/cutest-cat-photo-v1/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)

# Cutest Cat Photo Contest

Entry for the make.fun bounty: https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39

A cream and ginger kitten curled in a woven basket with a yarn ball, one
paw draped over the basket rim, big amber eyes looking up in warm morning
light. Pure illustration, no text on the image.

## How it works

`main.py` is pure stdlib Python (no PIL). It renders the scene with a small
scanline rasterizer (gradients, ellipses, polygons, arcs, alpha blending)
and writes a PNG with `zlib` + `struct` to `/output/entry.png`.

Run:

```sh
python3 main.py
```

Deterministic: the same input always produces the same PNG bytes.
