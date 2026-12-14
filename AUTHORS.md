# Authors

## Author and maintainer

**Benjamin Faibussowitsch** ([Ben-Faib](https://github.com/Ben-Faib)) designed and wrote
SPIKE and maintains it: the loaders, the sort pipeline, the metrics, curation, the run
store, the HTML reports, and the Spike 2.0 terminal app.

Copyright (c) 2026 Benjamin Faibussowitsch. Released under the MIT license (see `LICENSE`).
To cite it, see `CITATION.cff`.

## The record

The git history is the record of who wrote what:

```bash
git shortlog -sn --no-merges
```

As of 2026-12-14: 293 of 307 non-merge commits, and all but about ten lines of the Python
in the tree, are Benjamin Faibussowitsch's.

## Other contributions

- `aleece-alolimat`: 14 commits on 2026-10-06, a documentation and housekeeping pass
  (CLAUDE.md turned into an index, `docs/ARCHITECTURE.md` and `docs/INVARIANTS.md` split out
  of it, finished briefs retired, small fixes to the conductor skills). No changes to the
  pipeline or the app.

## Built on

SPIKE is a front end to [SpikeInterface](https://github.com/SpikeInterface/spikeinterface),
which is a separate project with its own authors and license. The sorters it runs
(tridesclous2, spykingcircus2, kilosort4 and others) belong to their own authors too.
The recording it was built around comes from Tracy's lab at the University of Pittsburgh.
