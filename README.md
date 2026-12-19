# bilayers_CountMaskOverlap

> 🧩 **Standalone tool, also integrated in <img src="https://raw.githubusercontent.com/NL-BioImaging/OMERO.biomero/refs/tags/v1.2.1/webapp/src/img/biomero-logo.svg" alt="BIOMERO" height="16" style="height:16px; width:auto; vertical-align:middle;"> BIOMERO 2.0** — Use it on its own (see below), or as part of a complete FAIR infrastructure: see the [**NL-BIOMERO Documentation**](https://nl-bioimaging.github.io/NL-BIOMERO/) 📖

> This bilayers workflow container was generated with AI assistance (Claude Code, using the
> `create-bilayers-container` skill) using
> [bilayers-auto-container](https://github.com/NL-BioImaging/bilayers-auto-container) from
> [W_CountMaskOverlap](https://github.com/TorecLuik/W_CountMaskOverlap) (v1.0.1). It runs on Slurm,
> is described by a [bilayers](https://github.com/bilayer-containers/bilayers) spec
> (`config.yaml`), and adds OME-Zarr conversion and RO-Crate metadata. See
> [generated-notes.md](generated-notes.md) for how it was made.

**CountMaskOverlap** counts granules (aggregates) per cell. The input folder holds pairs of 2D
label masks with the same name apart from a suffix: a cell mask (`<name>_C.tif`) and an aggregate
mask (`<name>_A.tif`). For each cell, the workflow counts the aggregates whose centroid lies in it,
and writes all pairs to one table, `counts.csv`. Cell masks can come e.g. from
[bilayers_CellExpansion](https://github.com/Cellular-Imaging-Amsterdam-UMC/bilayers_CellExpansion).

The container runs the BIAFLOWS workflow W_CountMaskOverlap v1.0.1 (`biaflows/`, Python 3.7 with
its pinned packages), behind the bilayers entrypoint `wrapper.py`, which the Slurm client (BIOMERO)
calls with the values in `config.yaml`.

> **Carries a mask-pairing fix:** `biaflows/wrapper.py` in this repository is v1.0.1 with a fix of
> how mask pairs are matched, also proposed upstream as
> [TorecLuik/W_CountMaskOverlap#1](https://github.com/TorecLuik/W_CountMaskOverlap/pull/1)
> (not merged or tagged there yet). In v1.0.1, with two or more mask pairs in one run, a pair's
> rows could get another pair's `Basefilename` and the row order changed between runs; with the fix
> each pair's rows carry its own name, in base-name order. Once upstream merges and tags it, this
> repository pins that tag. The algorithm (`biaflows/pyCountOverlap.py`) is unchanged.

## Credit and license

- Algorithm (`biaflows/pyCountOverlap.py`): Ron Hoebe, Amsterdam UMC.
- BIAFLOWS workflow (`biaflows/wrapper.py`): Torec Luik, https://github.com/TorecLuik/W_CountMaskOverlap
  (with the pairing fix above).
- License: GNU GPL v3 ([LICENSE](LICENSE)), as the source. No DOI exists for the workflow; cite the
  source repository and release (v1.0.1).

## Inputs, outputs and parameters

- **Input** (`--infolder`): 2D label masks (uint8/uint16, 0 = background) in pairs named
  `<name><cell suffix><ext>` and `<name><aggregate suffix><ext>`: TIFF/OME-TIFF or OME-Zarr
  (converted to TIFF for the tool; the pair is found the same way, e.g. `img1_C.ome.zarr` +
  `img1_A.ome.zarr`). Files without a partner are skipped.
- **Output** (`--outfolder`): `counts.csv` with columns `Basefilename` (the pair's name),
  `cells` (0-based row index: cell label = `cells + 1`) and `counts` (aggregates whose centroid is in
  that cell); one row per cell label from 1 to the highest label of each cell mask.
- The output folder is a Workflow RO-Crate: `ro-crate-metadata.json`, `config.yaml`,
  `parameters.yaml` (and `ro-crate-preview.html`). The `workflow-outputs` skill
  (`.claude/skills/workflow-outputs/SKILL.md`) and `notebooks/read-outputs.ipynb` describe and read it.

| Flag | Type | Default | Meaning |
|---|---|---|---|
| `--cell_mask_suffix` | textbox | `_C` | suffix of the cell mask names, before the extension |
| `--aggregate_mask_suffix` | textbox | `_A` | suffix of the aggregate mask names, before the extension |
| `--column_name_counts` | textbox | `counts` | name of the column with the aggregate counts |
| `--column_name_cells` | textbox | `cells` | name of the column with the cell index (cell label - 1) |

## Run it yourself

**Get the image**: `docker pull cellularimagingcf/bilayers_countmaskoverlap:<tag>` once it is
released (the Release workflow publishes it to Docker Hub `cellularimagingcf`); until then build
it: `docker build -t cellularimagingcf/bilayers_countmaskoverlap:v1.0.0 .` (the name `run.sh`
reads from `config.yaml`).

**With the script** (Linux/macOS, or Git Bash on Windows):

```
./run.sh tests/data/in out
./run.sh <input folder> <output folder> --cell_mask_suffix=_cells --aggregate_mask_suffix=_granules
RUNTIME=apptainer IMAGE=bilayers_countmaskoverlap.sif ./run.sh <input folder> <output folder>
./run.sh --help
```

`RUNTIME` is `docker` (default), `podman`, `apptainer` or `singularity`; `IMAGE` an image name or
a `.sif` file.

**Without the script**, the commands it runs:

```
docker run --rm -v <in>:/data/in -v <out>:/data/out cellularimagingcf/bilayers_countmaskoverlap:<tag> \
  --infolder=/data/in --outfolder=/data/out --cell_mask_suffix=_C --aggregate_mask_suffix=_A
apptainer run --bind <in>:/data/in,<out>:/data/out docker://cellularimagingcf/bilayers_countmaskoverlap:<tag> \
  --infolder=/data/in --outfolder=/data/out --cell_mask_suffix=_C --aggregate_mask_suffix=_A
```

(Podman as Docker; add `:Z` to the volumes on SELinux hosts.) Parameters left out take their
defaults. All parameters can also be given in a file, `--params params.yaml`:

```yaml
cell_mask_suffix: _C
aggregate_mask_suffix: _A
column_name_counts: counts
column_name_cells: cells
```

To run again with an earlier run's values, give its `parameters.yaml` (every output folder has one):
`./run.sh images/ more-results/ --params results/parameters.yaml`. Arguments on the command line still
win, e.g. to change one value, and the output folder is the new run's. With `docker run`, mount the
earlier output folder and give it as `--params` (template v0.3.0).

**Settings** (environment, e.g. `ZIP_OUTPUT=true ./run.sh ...`, or `-e NAME=value` for
Docker/Podman, `--env NAME=value` for Apptainer): `ZIP_OUTPUT`, `RO_CRATE`, `RO_CRATE_INPUT`
(`reference`/`copy`), `CONVERT_INPUTS`, `TOOL_FORMATS`, `OMEZARR_VERSION` (`OUTPUT_FORMAT` has no
effect: no images are written); see the template's
[container contract](https://github.com/NL-BioImaging/bilayers-auto-container/blob/v0.3.0/.claude/skills/create-bilayers-container/references/container-contract.md).

## Development and release

- Tests: `pip install -r requirements-dev.txt`, then `pytest -m "not container"` (CI) and, with
  Docker, `pytest -m container` (builds the image and runs it on `tests/data`, see
  [tests/data/README.md](tests/data/README.md)). The `update-workflow` skill lists all checks.
- Release: the **Release** workflow (`gh workflow run release.yml -f version=vX.Y.Z`) sets
  `docker_image.tag`, builds and pushes `cellularimagingcf/bilayers_countmaskoverlap:vX.Y.Z` (it
  needs the repository secrets `DOCKERHUB_USERNAME`/`DOCKERHUB_TOKEN` or
  `REGISTRY_USERNAME`/`REGISTRY_TOKEN`), then tags and creates the GitHub release; see the
  `release-workflow` skill. Never edit `docker_image.tag` by hand.
