# Test data

The source (W_CountMaskOverlap v1.0.1) has no test data, so the inputs are synthetic and the
expected output comes from a reference run of the original workflow image.

- `in/`: one mask pair, 128x128 uint16 label masks, the ground-truth labels of `bilayers-auto
  synthetic` (bilayers-auto-container v0.2.0):
  - `sample1_C.tif` (8 cells): `bilayers-auto synthetic <tmp> --expected in --name sample1_C --format tiff --size 128 --objects 8 --radius 13 --seed 11`
  - `sample1_A.tif` (40 aggregates): `bilayers-auto synthetic <tmp> --expected in --name sample1_A --format tiff --size 128 --objects 40 --radius 2 --seed 12`
- `expected/counts.csv`: the output of the original image `torecluik/w_countmaskoverlap:v1.0.1`
  (the published image of the pinned release) on `in/`, with the default parameters:

  ```
  docker run --rm -v <job>:/data torecluik/w_countmaskoverlap:v1.0.1 --infolder /data/in \
    --outfolder /data/out --gtfolder /data/gt --local -nmc --cell_mask_suffix _C \
    --aggregate_mask_suffix _A --column_name_counts counts --column_name_cells cells
  ```

Only one pair is stored: with two or more pairs the original workflow's row order and
`Basefilename` labels vary from run to run (see `generated-notes.md`), so no fixed expected table
exists for them.

Generated data, no third-party license applies.
