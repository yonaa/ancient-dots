# Ancient dots

A dot-only globe of Earth's land from 500 million years ago to today. Each dot is a piece of today's crust, traced back through time, so you can follow where a place came from.

Live: open `app/index.html` (or the GitHub Pages site). Deep link to an age with `#t500` (millions of years ago).

## Data

Dot positions: PALEOMAP plate model (C. R. Scotese), reconstructed through the GPlates web service. Shallow seas and the flat map's height lines: PaleoDEM (Scotese & Wright 2018). Both CC BY 4.0.

## Rebuild

`build/make_dots.py` then `build/pack.py` then `build/add_sea.py`. `build/relief.py` makes `app/relief.webp`, the land heights. Raw source data (`data/`) is not in the repo; download from Zenodo 7828387 and 5460860.
