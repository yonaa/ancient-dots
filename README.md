# Ancient dots

A dot-only globe of Earth's land from 500 million years ago to today. Each dot is a piece of today's crust, traced back through time, so you can follow where a place came from.

Live: open `app/index.html` (or the GitHub Pages site). Deep link to an age with `#t500` (millions of years ago).

## Data

Dot positions and past plate boundaries: Merdith et al. 2021 plate model. Today's boundaries: Bird 2003. Shallow seas and the flat map's height lines: PaleoDEM (Scotese & Wright 2018), made for the PALEOMAP plate model and moved with the land onto Merdith's. Merdith and PaleoDEM are CC BY 4.0.

## Rebuild

`build/make_dots.py` picks today's land dots. `build/merdith.py` moves them and samples the boundaries, `build/pack_merdith.py` writes `app/dots.json`, `app/bounds.json` and `app/heights.webp`, and `build/plates.py` writes `app/plates.json`. Then `build/fine.py` writes the small land and shelf dots (`app/fine.bin`), `build/tracks.py` the moving boundary dots (`app/tracks.json`) and `build/flow.py` the ocean floor (`app/flow.json`). The app no longer loads `app/bounds.json`. Raw source data (`data/`) is not in the repo: PaleoDEM from Zenodo 5460860, plate models from repo.gplates.org/webdav/pmm.

## Moving boundaries and ocean floor

The model gives boundary lines and plate movements, not single dots. Boundary dots are matched from one 5 million year step to the next by section and type; about 84% carry on, the rest fade. Ocean floor dots appear in gaps where plates part, ride their plate and end at trenches or under continents. Almost no ocean floor older than about 200 million years survives, so earlier paths are a best guess.

## Dot effects

When the timeline reaches 66 million years ago, a wave spreads through the dots from Chicxulub. It is an illustration, not a simulation. Pinning a dot sends out a small ripple, and dots near the mouse grow. Every dot returns to its exact position. The waves are off when the device asks for reduced motion. Idea from DotGrid by [React Bits](https://reactbits.dev), rewritten here without React.
