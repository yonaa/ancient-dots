# Ancient dots

A dot-only globe of Earth's land from 500 million years ago to today. Each dot is a piece of today's crust, traced back through time, so you can follow where a place came from.

Live: open `app/index.html` (or the GitHub Pages site). Deep link to an age with `#t500` (millions of years ago).

## Data

Dot positions and past plate boundaries: Merdith et al. 2021 plate model. Today's boundaries: Bird 2003. Shallow seas and the flat map's height lines: PaleoDEM (Scotese & Wright 2018), made for the PALEOMAP plate model and moved with the land onto Merdith's. Merdith and PaleoDEM are CC BY 4.0.

## Rebuild

`build/make_dots.py` picks today's land dots. `build/merdith.py` moves them and samples the boundaries, `build/pack_merdith.py` writes `app/dots.json`, `app/bounds.json` and `app/heights.webp`, and `build/plates.py` writes `app/plates.json`. Raw source data (`data/`) is not in the repo: PaleoDEM from Zenodo 5460860, plate models from repo.gplates.org/webdav/pmm.

## Dot effects

When the timeline reaches 66 million years ago, a wave spreads through the dots from Chicxulub. It is an illustration, not a simulation. Pinning a dot sends out a small ripple, and dots near the mouse grow. Every dot returns to its exact position. The waves are off when the device asks for reduced motion. Idea from DotGrid by [React Bits](https://reactbits.dev), rewritten here without React.
