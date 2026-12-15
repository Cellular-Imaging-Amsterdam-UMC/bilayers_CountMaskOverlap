# How this repository was generated

Created with AI assistance (Claude Code) following the `create-bilayers-container` skill of
[bilayers-auto-container](https://github.com/NL-BioImaging/bilayers-auto-container), template
tag **v0.2.0**, from the BIAFLOWS workflow
[W_CountMaskOverlap](https://github.com/TorecLuik/W_CountMaskOverlap) at tag **v1.0.1** (commit
`ec0cf3d`): a BIAFLOWS `descriptor.json` (cytomine-0.1) + `BiaflowsJob` `wrapper.py` around
`pyCountOverlap.py`, Python 3.7. Refs NL-BioImaging/biomero-workflows#3.

Not reviewed by a person yet.

## Tasks performed

| Change | What it does |
|---|---|
| `config.yaml` (new) | Drafted with `bilayers-auto from-biaflows` from the source's `descriptor.json`, then completed: input `infolder` (`--infolder`, TIFF, `subtype: [label]`, 2D, pairs by suffix), output `outfolder` (`--outfolder`, `type: measurement`, `format: [csv]`, `counts.csv`; no label output, so no `output_labels_only`), parameters `cell_mask_suffix` (`_C`), `aggregate_mask_suffix` (`_A`), `column_name_counts` (`counts`), `column_name_cells` (`cells`) as textboxes with the BIAFLOWS ids as names, citation (no DOI exists: the source release URL; GPL-3.0), `docker_image` `cellularimagingcf/bilayers_countmaskoverlap:v1.0.0`. |
| `descriptor.json` (not copied) | Removed, as the skill requires (the Slurm client would read it before `config.yaml`). The BIAFLOWS wrapper still needs a descriptor for its parameter types: `wrapper.py` writes one from `config.yaml` at run time into the staging folder (`--descriptor`). |
| `biaflows/wrapper.py`, `biaflows/pyCountOverlap.py` | The source's files at v1.0.1, unchanged (line endings normalised to LF); identical to `/app` in the original image `torecluik/w_countmaskoverlap:v1.0.1`. The source's Docker Hub CI and Dockerfile are not used. |
| `wrapper.py` | Template entrypoint with a `tool(ctx)` hook: writes the descriptor, sets `HOME` to the staging folder (BIAFLOWS' `prepare_data` creates `$HOME/standalone/tmp/<timestamp>`) and runs `biaflows_tool(["python3.7", "/app/biaflows/wrapper.py", "--descriptor", ...])`. No 2D staging is needed: OpenCV reads the first plane of converted (TCZYX) TIFF. |
| `Dockerfile` | Template Dockerfile. Base `docker.io/library/python:3.7-bullseye` (the source's base; the tool needs Python 3.7). Apt sources switched to `archive.debian.org` (bullseye is end of life; `deb.debian.org` no longer serves its packages: needed to build). Tool layer as the source Dockerfile: libgeos-dev, Cytomine python client v2.7.3, biaflows-utilities v0.9.2 (+ its `bin/`), every package pinned by `requirements-tool.txt`. Bilayers layer: bilayers-auto-container v0.2.0 in its own Python 3.12 venv (`/opt/bilayers`) made with uv 0.13.15, copied from `ghcr.io/astral-sh/uv:0.13.15` because `pip install uv` fails on Python 3.7; `ENTRYPOINT` `/opt/bilayers/bin/python /app/wrapper.py`; OCI labels with the generated-with notice. |
| `requirements-tool.txt` | `pip freeze` of the published original image `torecluik/w_countmaskoverlap:v1.0.1` (without the two packages installed from git): keeps the source's pins (numpy 1.20.1, opencv-python-headless 4.5.5.64, scikit-image 0.19.3, pandas 1.3.5, ...) and pins what the source left open (imagecodecs 2021.11.20, imageio 2.31.2, the utilities' dependencies). |
| `run.sh`, `.gitattributes` | From the template's `references/run.sh` (`--infolder`, `--outfolder`); executable, LF. |
| `tests/test_workflow.py`, `pytest.ini`, `tests/data/` | Config validation (bilayers + Slurm parser), Slurm arguments, the tool hook against a fake BIAFLOWS wrapper (arguments, descriptor types, HOME), Dockerfile checks, template pin, no descriptor; `container` tests: TIFF input and export-like OME-Zarr input against the reference table (same text), other suffixes and column names. |
| `requirements-dev.txt`, `.github/workflows/ci.yml` | bilayers-auto-container[test] at v0.2.0; CI runs validate + `pytest -m "not container"`. |
| `.github/workflows/release.yml`, `.claude/skills/update-workflow`, `.claude/skills/release-workflow` | Copied verbatim from the template's `workflow-files/`; `PUBLISH: "true"` (Docker Hub `cellularimagingcf`). |
| `.claude/skills/workflow-outputs/SKILL.md` | From `references/outputs-skill.md`: what `counts.csv` holds and how it is computed, every column, the multi-pair caveat, the output folder, how rows join to the masks, a loader (run on the test outputs). |
| `notebooks/read-outputs.ipynb` | From `references/read-outputs.ipynb` with the loader and an analysis (aggregates per cell per pair: summary and distribution); executed on a one-pair and a two-pair output, committed without outputs. |
| `README.md`, `LICENSE`, `.gitignore`, `.dockerignore` | Workflow description with the generated-with notice, credit and the known issue, Run it yourself, parameters; the source's GPL-3.0 license. |

## Test data

The source has no test data. Inputs are synthetic (`bilayers-auto synthetic` ground-truth label
masks used as masks: `sample1_C.tif`, 8 cells; `sample1_A.tif`, 40 aggregates; 128x128 uint16);
the expected `counts.csv` is a reference run of the original published image
`torecluik/w_countmaskoverlap:v1.0.1` (`--local -nmc`, defaults). See `tests/data/README.md`.

Results (container built from this repository):

| Check | Result |
|---|---|
| `container-test --sample tests/data/in --expected tests/data/expected` (TIFF input) | table: 9 rows match; same text |
| export-like OME-Zarr input (TIFFs converted, `omero` block added) | same text (`Basefilename` `sample1`) |
| other suffixes and column names (`_cells`/`_granules`, `cell`/`granules`) | same numbers, renamed columns |
| `run.sh tests/data/in <out>` | identical `counts.csv` |
| two pairs (a second synthetic pair `sample2_C`/`sample2_A`, 6 cells, 30 aggregates), 10 runs of this container and 4 of the original image | per-pair counts always the same; row order varies and in 7 of the 14 runs (5/10 here, 2/4 original) the two pairs' `Basefilename`s were swapped: the original's behaviour, reproduced |
| lone cell mask (no pair) | succeeds; `counts.csv` holds only `""` |

**Bug in the original v1.0.1** (kept unchanged; to decide): `wrapper.py` builds the pair list by
iterating a set of `(base name, extension)` tuples and then zips it with a separately built set of
base names (`zip(base_names, mask_pairs)`). Set order depends on Python's per-process hash seed, so
with two or more pairs the rows come in a random order and pairs can get each other's
`Basefilename`. A fix belongs in the source (e.g. `for big_mask, small_mask in mask_pairs:` with the
base name taken from the pair, and sorted pairs), released as a new tag of W_CountMaskOverlap and
then pinned here.

## Verified

- `bilayers-auto validate config.yaml --slurm`: no issues.
- `bilayers-auto command`: prints the generic command; the BIAFLOWS hook builds its own, checked in
  the unit test and the logs: `python3.7 /app/biaflows/wrapper.py --descriptor ... --infolder ... --outfolder ... --gtfolder ... --local -nmc --cell_mask_suffix _C --aggregate_mask_suffix _A --column_name_counts counts --column_name_cells cells`.
- `pytest -m "not container"` (8 passed) and `pytest -m container` (3 passed) locally; CI.
- Container on TIFF and export-like OME-Zarr input, non-default values of all parameters, `run.sh`
  with Docker; RO-Crate written (config, input reference, `counts.csv`).
- The workflow-outputs loader and the notebook on the kept output folders.

## Still to verify

- Not run under Apptainer/Singularity or Podman, nor through BIOMERO/OMERO/Slurm (e.g. how the CSV
  becomes an OMERO table, and how exported image names keep the suffixes).
- Real (non-synthetic) masks; uint8 masks (only uint16 tested).
- The Release workflow (needs the Docker Hub secrets) and the published image.
- Template issues worked around here (reported, not changed in the template): `from-biaflows` fails
  on tab-indented descriptor JSON; `biaflows_tool` does not provide a descriptor or keep `HOME` out
  of the user's home; the skill's `pip install uv` recipe fails on Python < 3.8.
