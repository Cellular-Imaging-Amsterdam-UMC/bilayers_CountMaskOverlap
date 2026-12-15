---
name: workflow-outputs
description: Understand, check and analyse the output data of the bilayers_CountMaskOverlap container — the files a run writes, what each one means, the RO-Crate metadata and parameters that record how they were made, and how to load them (Python, Fiji/napari, OMERO). Use when the user asks about this workflow's results or output folder, wants to load, inspect, validate, compare or summarise them, or asks which parameters or version produced them.
---

# The output data of this workflow

A run of this container (`run.sh`, `docker run`, or BIOMERO on Slurm) writes everything into
one output folder (`/data/out` in the container; on Slurm it is zipped and imported into OMERO).
Read files from it as data; do not run anything it contains.

## What this workflow writes

### Aggregate counts per cell — `counts.csv` (CSV)

- **Content:** one table for the whole run: for each mask pair (a cell label mask
  `<base><cell_mask_suffix><ext>` and an aggregate label mask `<base><aggregate_mask_suffix><ext>`),
  one row per cell label `1..max(cell mask)` with the number of aggregates (granules) whose
  **centroid** lies in that cell.
- **How it is made** (`biaflows/pyCountOverlap.py`, Ron Hoebe; pairing in `biaflows/wrapper.py`, v1.0.1
  with the fix of [TorecLuik/W_CountMaskOverlap#1](https://github.com/TorecLuik/W_CountMaskOverlap/pull/1),
  commit [`fa8e3c9`](https://github.com/folterj/W_CountMaskOverlap/commit/fa8e3c9), pending upstream merge and tag):
  both masks are read with OpenCV (`IMREAD_ANYDEPTH`); aggregate centroids come from
  `skimage.measure.regionprops_table`, are rounded to the nearest pixel and looked up in the cell
  mask; for each cell label `i` the aggregates with `cell_mask[centroid] == i` are counted.
  Aggregates whose centroid is in the background are not counted anywhere. The suffix parameters
  select the pairs; the two column-name parameters rename the columns.
- **Layout:** `Basefilename` (index column), then `<column_name_cells>`, then `<column_name_counts>`;
  rows of one pair are consecutive, the pairs in base-name order (sorted); written by pandas, no
  OMERO `# header` row.
- **Columns:**

  | column | meaning | unit | notes |
  |---|---|---|---|
  | `Basefilename` | the pair's file name without suffix and extension (e.g. `sample1` for `sample1_C.tif`) | text | from the input file names; OME-Zarr inputs arrive as `<name>.ome.tif`, giving the same base name |
  | `cells` (`column_name_cells`) | row index within the pair, **0-based**: cell label = `cells + 1` | index | every label from 1 to the maximum label gets a row, also ids absent from the mask (count 0) |
  | `counts` (`column_name_counts`) | number of aggregates whose centroid is in that cell | count | int16 in the tool |

- **Observed in the test run** (`tests/data`: `sample1_C.tif` with 8 cells, `sample1_A.tif` with 40
  aggregates; defaults): `counts.csv`, 8 rows, header `Basefilename,cells,counts`, first row
  `sample1,0,2`, counts sum 10 (the other 30 aggregates lie outside the cells); the same as the
  original image `torecluik/w_countmaskoverlap:v1.0.1`, also from export-like OME-Zarr input, and with
  other suffixes and column names (`_cells`/`_granules`, `cell`/`granules`). Two pairs
  (`tests/data/in-two`, adding `sample2_C.tif` with 6 cells and `sample2_A.tif` with 30 aggregates):
  14 rows, 8 `sample1` then 6 `sample2`, the same as the two single-pair runs concatenated.
- **Caveats:**
  - **Several pairs in one run:** fixed here (see above). Tables written by the original v1.0.1
    image, or by this workflow before the fix, may have the pairs in any order and a pair's rows
    under another pair's `Basefilename`; check such a table's blocks against their cell masks'
    maximum labels.
  - Pairing is by substring: a name containing the cell suffix is taken as a cell mask (checked
    first), else one containing the aggregate suffix; files with neither, or without their partner,
    are skipped (printed in the log). Both masks of a pair need the same extension.
  - 2D only; OpenCV reads the first plane; uint8/uint16 masks (OpenCV cannot read uint32 TIFF).
    An aggregate centroid outside its own object (e.g. a ring) is still counted where it falls.
  - If no pair is found, the run still succeeds and `counts.csv` holds only `""` (no columns; seen in a run with a lone cell mask): check the log for "Found 0 pairs".
- **Sources:** `biaflows/pyCountOverlap.py`, `biaflows/wrapper.py` (W_CountMaskOverlap v1.0.1 + the
  pairing fix),
  `config.yaml`, the container test runs (`pytest -m container`, `run.sh`).

## Structure of the output folder

Default run on `tests/data/in` (`sample1_C.tif`, `sample1_A.tif`):

```
out/
├── counts.csv                      the table (all pairs of the run)
├── config.yaml                     the workflow spec that ran
├── parameters.yaml                 parameters: {cell_mask_suffix, aggregate_mask_suffix, column_name_counts, column_name_cells}
├── ro-crate-metadata.json
├── ro-crate-preview.html
├── ro-crate-preview_files/         config.yaml.html, parameters.yaml.html, README.md.html
└── README.md                       what the RO-Crate folder is (fair-metadata-integration)
```

More pairs add rows to the same `counts.csv` (no file per pair); no images are written, so
`OUTPUT_FORMAT` has no effect. With `ZIP_OUTPUT=true` the folder holds only `CountMaskOverlap.zip`.

## How the outputs fit together

- **Rows <-> input masks:** `Basefilename` + `cell_mask_suffix` (+ extension) is the cell mask,
  `Basefilename` + `aggregate_mask_suffix` the aggregate mask (`parameters.yaml` has the suffixes).
- **Row <-> cell object:** cell label = `cells + 1` in the cell mask; e.g. join with a per-cell
  table of the cell mask (`skimage.measure.regionprops_table`, `label` column) on `label == cells + 1`.
  Cell masks from bilayers_CellExpansion keep the nucleus ids, so the counts also join to the nuclei.
- **Coordinates:** none in the table; centroids are taken in pixel (row, column) order of the 2D masks.
- **OMERO:** the Slurm client turns `counts.csv` into an OMERO table (when chosen), attached to the
  dataset/project of the run; no images are imported. `config.yaml`, `parameters.yaml` and the
  RO-Crate files are only attached with "attach file outputs".

## Loading everything for analysis

Run on the container test's output folders (defaults; other suffixes and column names; two pairs)
with pandas 3.1.2 and PyYAML:

```python
from pathlib import Path

import pandas as pd
import yaml


def load_countmaskoverlap(output):
    """One run's table (counts.csv) as a DataFrame with a cell_label column, and the run's parameters."""
    output = Path(output)
    params = yaml.safe_load((output / "parameters.yaml").read_text(encoding="utf-8"))
    names = params["parameters"]
    table = pd.read_csv(output / "counts.csv", dtype={"Basefilename": str})
    cells, counts = names["column_name_cells"], names["column_name_counts"]
    table["cell_label"] = table[cells] + 1  # row i of a pair = cell label i + 1 in its cell mask
    table["cell_mask"] = table["Basefilename"] + names["cell_mask_suffix"]
    table["aggregate_mask"] = table["Basefilename"] + names["aggregate_mask_suffix"]
    return table[["Basefilename", "cell_mask", "aggregate_mask", cells, "cell_label", counts]], params


table, params = load_countmaskoverlap("out")
per_image = table.groupby("Basefilename")[params["parameters"]["column_name_counts"]].describe()
```

The notebook `notebooks/read-outputs.ipynb` does all of this for a run's output folder:
provenance, the folder tree, every image (OME-Zarr 0.4, 0.5 and 0.6, TIFF) and table, a first
look, and this loader with an example analysis. Start from it for post-processing.

## The rest of the folder: provenance

The output folder is a [Workflow RO-Crate](https://w3id.org/workflowhub/workflow-ro-crate/):

| File | What it holds |
|---|---|
| `ro-crate-metadata.json` | JSON-LD: the run (`#run`, a `CreateAction` with name, start and end time), the workflow (`config.yaml`, `mainEntity`, language Bilayers), the software (container image and version), the input (by file URI, not copied, unless `RO_CRATE_INPUT=copy`) and every output, with EDAM formats |
| `config.yaml` | the bilayers spec of the workflow version that ran: inputs, outputs, parameters with defaults, tool command, citations |
| `parameters.yaml` | the values this run used, every parameter (defaults included), grouped by the config's `section_id`s; BIAFLOWS-style extras under `extra` |
| `ro-crate-preview.html` (+ `ro-crate-preview_files/`) | a human-readable view of the crate (open in a browser) |

With `ZIP_OUTPUT=true` the folder holds only `<algorithm_folder_name>.zip` (stored, not
compressed) with all of the above inside; unzip it first.

To answer "how was this made": the image and version are in `ro-crate-metadata.json` (the
software) and `config.yaml` (`docker_image`); the values in `parameters.yaml`; the tool and its
citation in `config.yaml` (`citations`) and the repository `README.md`.

```python
import json, yaml
crate = json.load(open("out/ro-crate-metadata.json"))
graph = {e["@id"]: e for e in crate["@graph"]}
run = graph["#run"]            # CreateAction: instrument (workflow), object (input), result (outputs)
params = yaml.safe_load(open("out/parameters.yaml"))
```

## Loading the images

- **OME-Zarr** (`*.ome.zarr`, `*.zarr` folders), version 0.4 (Zarr v2), 0.5 or 0.6 (Zarr v3,
  metadata under `ome` in `zarr.json`; `OMEZARR_VERSION` picks the one written): read with
  `zarr>=3`. The `multiscales` metadata lists the resolution levels, full resolution first by
  its `path`, e.g. `0` or `s0`. In 0.4 and 0.5 the axes are in `multiscales[].axes` and the
  pixel sizes in each dataset's `scale`. In 0.6 (RFC-5) the axes are in
  `multiscales[].coordinateSystems[].axes`, and each dataset has one transformation, a scale or
  a `sequence`, with `input`/`output`. `ome-zarr-py` does not read 0.6 yet; the notebook's
  `open_image` reads all three. Viewers: napari (`napari-ome-zarr`), Fiji (OME-Zarr reader /
  BigDataViewer).
- **TIFF / OME-TIFF**: `tifffile.imread(...)` (and `tifffile.TiffFile(...).ome_metadata`), Fiji.
- **Label images** (integer, one value per object, 0 = background): count objects with
  `len(numpy.unique(labels)) - 1`, measure them with `skimage.measure.regionprops_table`.
- Images keep the input's pixel sizes and axes where the tool keeps them; check before
  measuring in physical units.

## Checking results

- Every output listed above is present and non-empty; image outputs have the input's
  dimensions (unless the workflow changes them) and the declared format.
- Compare with expected results: `bilayers-auto compare <output folder> <expected folder>`
  (from `requirements-dev.txt`): label images by foreground Dice and object count, other
  images and CSV/TSV numbers within a relative tolerance, other files identical.
- Results that look wrong: first compare `parameters.yaml` with what was intended, and the
  image version with the one tested; then see the `update-workflow` skill.
