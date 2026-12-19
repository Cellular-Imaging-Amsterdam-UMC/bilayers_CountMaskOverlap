# How this repository was generated

Created with AI assistance (Claude Code) following the `create-bilayers-container` skill of
[bilayers-auto-container](https://github.com/NL-BioImaging/bilayers-auto-container), template
tag **v0.2.1** (created with v0.2.0, moved to v0.2.1: see below), from the BIAFLOWS workflow
[W_CountMaskOverlap](https://github.com/TorecLuik/W_CountMaskOverlap) at tag **v1.0.1** (commit
`ec0cf3d`): a BIAFLOWS `descriptor.json` (cytomine-0.1) + `BiaflowsJob` `wrapper.py` around
`pyCountOverlap.py`, Python 3.7. Refs NL-BioImaging/biomero-workflows#3.

Not reviewed by a person yet.

## Mask-pairing fix and template v0.2.1

**Carries a mask-pairing fix:** `biaflows/wrapper.py` in this repository is v1.0.1 with a fix of
how mask pairs are matched; this repository is where the fixed wrapper lives and is built from
(`COPY biaflows/`). The same change is proposed upstream as
[TorecLuik/W_CountMaskOverlap#1](https://github.com/TorecLuik/W_CountMaskOverlap/pull/1), not merged
or tagged there yet; once it is, this repository may pin that tag instead (and its image's
`pip freeze`, if it changes) and drop this note.

| Change | What it does |
|---|---|
| `biaflows/wrapper.py` | The bug of v1.0.1: the pair list was built by iterating a set of `(base name, extension)` tuples and zipped with a separately built set of base names (`zip(base_names, mask_pairs)`); set order depends on Python's per-process hash seed, so with two or more pairs the rows came in a random order and pairs could get each other's `Basefilename` (seen in 7 of 14 two-pair runs, of the original image and of this container). The fix: each pair carries its own base name, and the pairs are sorted by it. The counts themselves were and are unchanged; one-pair results are unchanged. |
| `tests/data/in-two`, `tests/data/expected-two`, `test_container_on_two_pairs` | A two-pair test (`sample1_*` + `sample2_*`); the expected table is the two single-pair runs concatenated (8 `sample1` rows, then 6 `sample2` rows). See `tests/data/README.md`. |
| `wrapper.py` (template v0.2.1) | The hand-written workarounds are removed: writing the BIAFLOWS descriptor (without the reserved parameters), `--descriptor` and `os.environ["HOME"]`; v0.2.1's `biaflows_tool` does all three (descriptor `<work>/biaflows-descriptor.json`, `HOME` `<work>/home` for the subprocess only). The hook is now `biaflows_tool(["python3.7", "/app/biaflows/wrapper.py"])`. No `plain_tiffs` needed: OpenCV reads the first plane of converted (TCZYX) TIFF (checked by the export-like OME-Zarr test). |
| `tests/test_workflow.py` | Results are checked within margins (result quality), not identity: the identical-text asserts on `counts.csv` are replaced by `container_test(..., expected=...)` (text cells equal, numbers within `rtol`), also for the renamed-columns test (expected table written with the new header). Hook test: the new HOME. Template pin `v0.2.1`. |
| `Dockerfile`, `requirements-dev.txt` | Template pin `v0.2.1`; comments on the fixed wrapper and the descriptor. Already as the skill's v0.2.1 recipes for old base images: uv binary copied (Python 3.7 image), bullseye (glibc 2.31), apt sources on archive.debian.org; the base's pip is 23.0.1, so `PIP_NO_CACHE_DIR` needs no change. |
| `.claude/skills/update-workflow` | Copied verbatim from the template's v0.2.1 `workflow-files/` (margins, not identity). `release.yml` and `release-workflow` unchanged in v0.2.1 (`PUBLISH: "true"` kept). |
| `README.md`, `.claude/skills/workflow-outputs/SKILL.md`, `config.yaml` comments | The fix (with links) instead of the known-issue text; two-pair results. |

## Tasks performed

| Change | What it does |
|---|---|
| `config.yaml` (new) | Drafted with `bilayers-auto from-biaflows` from the source's `descriptor.json`, then completed: input `infolder` (`--infolder`, TIFF, `subtype: [label]`, 2D, pairs by suffix), output `outfolder` (`--outfolder`, `type: measurement`, `format: [csv]`, `counts.csv`; no label output, so no `output_labels_only`), parameters `cell_mask_suffix` (`_C`), `aggregate_mask_suffix` (`_A`), `column_name_counts` (`counts`), `column_name_cells` (`cells`) as textboxes with the BIAFLOWS ids as names, citation (no DOI exists: the source release URL; GPL-3.0), `docker_image` `cellularimagingcf/bilayers_countmaskoverlap:v1.0.0`. |
| `descriptor.json` (not copied) | Removed, as the skill requires (the Slurm client would read it before `config.yaml`). The BIAFLOWS wrapper still needs a descriptor for its parameter types: `biaflows_tool` writes one from `config.yaml` at run time into the work folder (`--descriptor`; v0.2.1). |
| `biaflows/wrapper.py`, `biaflows/pyCountOverlap.py` | The source's files at v1.0.1 (line endings normalised to LF; identical to `/app` in the original image `torecluik/w_countmaskoverlap:v1.0.1`), `wrapper.py` since with the pairing fix above. The source's Docker Hub CI and Dockerfile are not used. |
| `wrapper.py` | Template entrypoint with a `tool(ctx)` hook running `biaflows_tool(["python3.7", "/app/biaflows/wrapper.py"])`, which writes the descriptor and sets `HOME` (BIAFLOWS' `prepare_data` creates `$HOME/standalone/tmp/<timestamp>`). No 2D staging is needed: OpenCV reads the first plane of converted (TCZYX) TIFF. |
| `Dockerfile` | Template Dockerfile. Base `docker.io/library/python:3.7-bullseye` (the source's base; the tool needs Python 3.7). Apt sources switched to `archive.debian.org` (bullseye is end of life; `deb.debian.org` no longer serves its packages: needed to build). Tool layer as the source Dockerfile: libgeos-dev, Cytomine python client v2.7.3, biaflows-utilities v0.9.2 (+ its `bin/`), every package pinned by `requirements-tool.txt`. Bilayers layer: bilayers-auto-container v0.2.1 in its own Python 3.12 venv (`/opt/bilayers`) made with uv 0.13.15, copied from `ghcr.io/astral-sh/uv:0.13.15` because `pip install uv` fails on Python 3.7; `ENTRYPOINT` `/opt/bilayers/bin/python /app/wrapper.py`; OCI labels with the generated-with notice. |
| `requirements-tool.txt` | `pip freeze` of the published original image `torecluik/w_countmaskoverlap:v1.0.1` (without the two packages installed from git): keeps the source's pins (numpy 1.20.1, opencv-python-headless 4.5.5.64, scikit-image 0.19.3, pandas 1.3.5, ...) and pins what the source left open (imagecodecs 2021.11.20, imageio 2.31.2, the utilities' dependencies). |
| `run.sh`, `.gitattributes` | From the template's `references/run.sh` (`--infolder`, `--outfolder`); executable, LF. |
| `tests/test_workflow.py`, `pytest.ini`, `tests/data/` | Config validation (bilayers + Slurm parser), Slurm arguments, the tool hook against a fake BIAFLOWS wrapper (arguments, descriptor types, HOME), Dockerfile checks, template pin, no descriptor; `container` tests: TIFF input, two pairs and export-like OME-Zarr input against the expected tables (within margins), other suffixes and column names. |
| `requirements-dev.txt`, `.github/workflows/ci.yml` | bilayers-auto-container[test] at v0.2.1; CI runs validate + `pytest -m "not container"`. |
| `.github/workflows/release.yml`, `.claude/skills/update-workflow`, `.claude/skills/release-workflow` | Copied verbatim from the template's `workflow-files/`; `PUBLISH: "true"` (Docker Hub `cellularimagingcf`). |
| `.claude/skills/workflow-outputs/SKILL.md` | From `references/outputs-skill.md`: what `counts.csv` holds and how it is computed, every column, the pairing fix, the output folder, how rows join to the masks, a loader (run on the test outputs). |
| `notebooks/read-outputs.ipynb` | From `references/read-outputs.ipynb` with the loader and an analysis (aggregates per cell per pair: summary and distribution); executed on a one-pair and a two-pair output, committed without outputs. |
| `README.md`, `LICENSE`, `.gitignore`, `.dockerignore` | Workflow description with the generated-with notice, credit and the pairing fix, Run it yourself, parameters; the source's GPL-3.0 license. |

## Test data

The source has no test data. Inputs are synthetic label masks (`tests/data/in`: `sample1_C.tif`,
8 cells; `sample1_A.tif`, 40 aggregates; `tests/data/in-two`: these and `sample2_C.tif`, 6 cells;
`sample2_A.tif`, 30 aggregates; 128x128 uint16). `expected/counts.csv` is a reference run of the
original published image `torecluik/w_countmaskoverlap:v1.0.1` (`--local -nmc`, defaults);
`expected-two/counts.csv` the single-pair runs concatenated. See `tests/data/README.md`.

Results with template v0.2.1 and the fixed wrapper (container rebuilt from this repository). The
checks are within margins (tables: same shape, text cells equal, numbers within `rtol` 1e-3);
exact matches are given as information:

| Check | Result |
|---|---|
| `container-test` / `pytest -m container`, TIFF input vs. `tests/data/expected` | table: 9 rows match (identical text to the original image's output) |
| two pairs (`tests/data/in-two`) vs. `tests/data/expected-two` | table: 15 rows match, 8 `sample1` then 6 `sample2` rows (identical text); 3 more runs with `run.sh`: the same each time |
| `sample2_*` alone (`run.sh`) | the same rows as the `sample2` block of `expected-two` |
| export-like OME-Zarr input (TIFFs converted, `omero` block added) | table: 9 rows match (identical text) |
| other suffixes and column names (`_cells`/`_granules`, `cell`/`granules`) | within margins of the expected table with the renamed header |
| `run.sh tests/data/in <out>` | `bilayers-auto compare` with `tests/data/expected`: 9 rows match |
| lone cell mask (no pair; v0.2.0 build) | succeeds; `counts.csv` holds only `""` |

## Verified

- `bilayers-auto validate config.yaml --slurm`: no issues.
- `bilayers-auto command`: prints the generic command; the BIAFLOWS hook builds its own, checked in
  the unit test and the container log: `python3.7 /app/biaflows/wrapper.py --descriptor <work>/biaflows-descriptor.json --infolder /data/in --outfolder ... --gtfolder ... --local -nmc --cell_mask_suffix _C --aggregate_mask_suffix _A --column_name_counts counts --column_name_cells cells`.
- `pytest -m "not container"` (8 passed) and `pytest -m container` (4 passed) locally with v0.2.1; CI.
- Container on TIFF and export-like OME-Zarr input, one and two pairs, non-default values of all
  parameters, `run.sh` with Docker; RO-Crate written (config, input reference, `counts.csv`).
- `notebooks/read-outputs.ipynb` (with the workflow-outputs loader) on a two-pair output folder.

## Still to verify

- The fix is not upstream yet: TorecLuik/W_CountMaskOverlap#1 is to be merged and tagged, then
  pinned here (this repository then no longer carries its own `wrapper.py` change).
- Not run under Apptainer/Singularity or Podman, nor through BIOMERO/OMERO/Slurm (e.g. how the CSV
  becomes an OMERO table, and how exported image names keep the suffixes).
- Real (non-synthetic) masks; uint8 masks (only uint16 tested).
- The Release workflow (needs the Docker Hub secrets) and the published image.

## Template update v0.3.0 (2026-12-19)

[v0.3.0](https://github.com/NL-BioImaging/bilayers-auto-container/releases/tag/v0.3.0) lets `--params` take an
earlier run's `parameters.yaml` or output folder, to run again with its values (command line arguments still
win; the output folder is the new run's), refuses a params file's unknown keys or invalid options with every
problem listed, and takes bilayers' `secret` parameters only from the environment (this workflow has none).
The tool layer and its results are unchanged.

| What | Change |
|---|---|
| `Dockerfile`, `requirements-dev.txt` | `bilayers-auto-container` pinned to **v0.3.0** (was v0.2.1). |
| `tests/test_workflow.py` | Template tag `v0.3.0`. |
| `run.sh` | `--params` also takes an earlier run's output folder, mounted read-only for the container. |
| `README.md` | The README's *Run it yourself* says how to run again with an earlier run's values; the container contract link points to v0.3.0. |

Verified: `bilayers-auto validate config.yaml --slurm` and `pytest -m "not container"` pass with v0.3.0. Not
run locally: `pytest -m container` and `run.sh` (Docker was not running); the Release workflow runs the
container test on the rebuilt image before it publishes it.
