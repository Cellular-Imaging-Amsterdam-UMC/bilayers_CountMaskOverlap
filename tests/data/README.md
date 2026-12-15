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

- `in-two/`: two mask pairs, for the pairing fix (TorecLuik/W_CountMaskOverlap#1, see
  `generated-notes.md`): `in/`'s `sample1_C.tif`/`sample1_A.tif` and a second synthetic pair of
  128x128 uint16 label masks, `sample2_C.tif` (6 cells) and `sample2_A.tif` (30 aggregates),
  made the same way (generation settings not recorded).
- `expected-two/counts.csv`: the two single-pair runs (`sample1_*` alone, `sample2_*` alone) of
  this container with the fixed wrapper, concatenated: 8 `sample1` rows, then 6 `sample2` rows.
  The `sample1` rows equal `expected/counts.csv` (the original image's output). The original
  v1.0.1 cannot give a fixed table for two pairs: its row order and `Basefilename`s vary from run
  to run.

Generated data, no third-party license applies.
