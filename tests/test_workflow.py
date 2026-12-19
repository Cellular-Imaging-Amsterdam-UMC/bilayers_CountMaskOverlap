"""Checks for this workflow: the config, the arguments the Slurm client sends, the BIAFLOWS call the
tool hook makes, the Dockerfile, and (marker ``container``, needs Docker) the container itself on
the test data in tests/data, compared within margins (text cells equal, numbers within rtol) with
reference runs (tests/data/README.md)."""
import csv
import json
import shutil
import sys
from pathlib import Path, PurePosixPath

import pytest

from bilayers_auto import BilayersSpec, run
from bilayers_auto.cli import main as bilayers_auto_cli
from bilayers_auto.contract import add_omero_metadata, slurm_argv

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config.yaml"
DATA = Path(__file__).resolve().parent / "data"
TEMPLATE_TAG = "v0.3.0"
DEFAULTS = {"cell_mask_suffix": "_C", "aggregate_mask_suffix": "_A", "column_name_counts": "counts",
            "column_name_cells": "cells"}

sys.path.insert(0, str(ROOT))
import wrapper  # noqa: E402 - the container entrypoint, for its tool hook


def test_config_is_valid_for_bilayers_and_the_slurm_client():
    assert bilayers_auto_cli(["validate", str(CONFIG), "--slurm"]) == 0


def test_slurm_arguments_resolve(tmp_path):
    spec = BilayersSpec(CONFIG)
    values = spec.parse_args(slurm_argv(CONFIG, tmp_path))
    assert values.inputs["infolder"] == tmp_path / "data" / "in"
    assert values.outputs["outfolder"] == tmp_path / "data" / "out"
    assert values.params == DEFAULTS
    custom = {"cell_mask_suffix": "_cells", "aggregate_mask_suffix": "_granules", "column_name_counts": "granules",
              "column_name_cells": "cell"}
    assert spec.parse_args(slurm_argv(CONFIG, PurePosixPath("/"), **custom)).params == custom


def _fake_biaflows_wrapper(tmp_path: Path) -> tuple[Path, Path]:
    record = tmp_path / "record.json"
    fake = tmp_path / "fake_wrapper.py"
    fake.write_text(
        "import json, os, pathlib, sys\n"
        "argv = sys.argv[1:]\n"
        "descriptor = json.loads(pathlib.Path(argv[argv.index('--descriptor') + 1]).read_text())\n"
        f"pathlib.Path({str(record)!r}).write_text(json.dumps("
        "{'argv': argv, 'descriptor': descriptor, 'home': os.environ['HOME']}))\n"
        "out = pathlib.Path(argv[argv.index('--outfolder') + 1])\n"
        "(out / 'counts.csv').write_text('done')\n"
    )
    return fake, record


@pytest.mark.parametrize("user_params", [{}, {"cell_mask_suffix": "_cells", "column_name_counts": "granules"}])
def test_tool_hook_calls_the_biaflows_wrapper(tmp_path, monkeypatch, user_params):
    """wrapper.py calls the BIAFLOWS wrapper with BIAFLOWS arguments, the descriptor biaflows_tool
    writes (parameter types) and HOME in the work folder."""
    fake, record = _fake_biaflows_wrapper(tmp_path)
    monkeypatch.setattr(wrapper, "BIAFLOWS_WRAPPER", [sys.executable, str(fake)])
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    job = tmp_path / "job"
    shutil.copytree(DATA / "in", job / "data" / "in")
    assert run(slurm_argv(CONFIG, job, **user_params), spec=CONFIG, tool=wrapper.tool, ro_crate=False) == 0
    received = json.loads(record.read_text())
    argv = received["argv"]
    assert argv[argv.index("--infolder") + 1] == str(job / "data" / "in")
    assert argv[argv.index("--outfolder") + 1] == str(job / "data" / "out")
    assert "--local" in argv and "-nmc" in argv
    expected = [entry for name, value in {**DEFAULTS, **user_params}.items() for entry in (f"--{name}", value)]
    assert argv[-8:] == expected
    types = {param["id"]: param["type"] for param in received["descriptor"]["inputs"]}
    assert types == {name: "String" for name in DEFAULTS}
    assert Path(received["home"]).name == "home"
    assert Path(received["home"]).parent.name.startswith("bilayers-work-")
    assert (job / "data" / "out" / "counts.csv").read_text() == "done"


def _instructions(keyword: str) -> list[str]:
    lines = (ROOT / "Dockerfile").read_text().splitlines()
    return [line.split(None, 1)[1] for line in lines if line.upper().startswith(keyword + " ")]


def test_dockerfile_entrypoint_is_wrapper():
    assert _instructions("ENTRYPOINT")[-1] == '["/opt/bilayers/bin/python", "/app/wrapper.py"]'


def test_dockerfile_base_images_are_fully_qualified_and_no_user():
    for base in _instructions("FROM"):
        assert "." in base.split()[0].split("/")[0], base
    assert _instructions("USER") == []


def test_template_is_pinned_to_its_release_tag():
    pin = f"bilayers-auto-container.git@{TEMPLATE_TAG}"
    assert pin in (ROOT / "Dockerfile").read_text()
    assert pin in (ROOT / "requirements-dev.txt").read_text()


def test_no_descriptor_shadows_config():
    """The Slurm client reads descriptor.json/descriptor.yaml before config.yaml."""
    assert not [name for name in ("descriptor.json", "descriptor.yaml") if (ROOT / name).exists()]


# --- the container (needs Docker) ----------------------------------------------------------------

def _rows(path: Path) -> list[list[str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.reader(handle))


@pytest.mark.container
def test_container_on_tiff_input(tmp_path):
    from bilayers_auto.container_test import container_test

    container_test(CONFIG, sample=DATA / "in", expected=DATA / "expected", keep=tmp_path / "job")
    assert (tmp_path / "job" / "data" / "out" / "ro-crate-metadata.json").exists()


@pytest.mark.container
def test_container_on_two_pairs(tmp_path):
    """Two mask pairs: each pair's rows under its own base name, in base-name order (the pairing fix
    of TorecLuik/W_CountMaskOverlap#1); the expected table is the single-pair runs concatenated."""
    from bilayers_auto.container_test import container_test

    container_test(CONFIG, sample=DATA / "in-two", expected=DATA / "expected-two", keep=tmp_path / "job")
    rows = _rows(tmp_path / "job" / "data" / "out" / "counts.csv")
    assert [row[0] for row in rows[1:]] == ["sample1"] * 8 + ["sample2"] * 6


@pytest.mark.container
def test_container_on_export_like_ome_zarr(tmp_path):
    """OME-Zarr as the Slurm client exports it: converted to TIFF for the tool, same table."""
    from bilayers_auto.container_test import container_test
    from bilayers_auto.conversion import ZARR, convert

    sample = tmp_path / "in"
    for tiff in sorted((DATA / "in").glob("*.tif")):
        for store in convert(tiff, sample, ZARR):
            add_omero_metadata(store)
    container_test(CONFIG, sample=sample, expected=DATA / "expected", keep=tmp_path / "job")


@pytest.mark.container
def test_container_with_other_suffixes_and_column_names(tmp_path):
    from bilayers_auto.container_test import container_test

    sample = tmp_path / "in"
    sample.mkdir()
    shutil.copy(DATA / "in" / "sample1_C.tif", sample / "sample1_cells.tif")
    shutil.copy(DATA / "in" / "sample1_A.tif", sample / "sample1_granules.tif")
    params = {"cell_mask_suffix": "_cells", "aggregate_mask_suffix": "_granules", "column_name_counts": "granules",
              "column_name_cells": "cell"}
    expected = _rows(DATA / "expected" / "counts.csv")
    expected[0] = ["Basefilename", "cell", "granules"]
    (tmp_path / "expected").mkdir()
    with (tmp_path / "expected" / "counts.csv").open("w", newline="", encoding="utf-8") as handle:
        csv.writer(handle, lineterminator="\n").writerows(expected)
    container_test(CONFIG, sample=sample, keep=tmp_path / "job", params=params, expected=tmp_path / "expected")
