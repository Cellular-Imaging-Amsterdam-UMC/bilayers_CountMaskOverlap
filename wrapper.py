"""bilayers container entrypoint.

Resolves the values the Slurm client passes (see config.yaml), converts OME-Zarr/TIFF where the
tool needs it, runs the tool and writes RO-Crate metadata.

The tool is the BIAFLOWS wrapper of W_CountMaskOverlap v1.0.1 with the mask-pairing fix of
https://github.com/TorecLuik/W_CountMaskOverlap/pull/1 (see generated-notes.md), in /app/biaflows/,
called BIAFLOWS style (--infolder --outfolder --gtfolder --local -nmc --<id> <value>);
biaflows_tool writes the descriptor it reads from config.yaml and gives it its own HOME.
"""
from pathlib import Path

from bilayers_auto import run
from bilayers_auto.biaflows import biaflows_tool

CONFIG = Path(__file__).with_name("config.yaml")
BIAFLOWS_WRAPPER = ["python3.7", "/app/biaflows/wrapper.py"]


def tool(ctx):
    biaflows_tool(BIAFLOWS_WRAPPER)(ctx)


if __name__ == "__main__":
    raise SystemExit(run(spec=CONFIG, tool=tool))
