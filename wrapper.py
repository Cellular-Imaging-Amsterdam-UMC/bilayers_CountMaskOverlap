"""bilayers container entrypoint.

Resolves the values the Slurm client passes (see config.yaml), converts OME-Zarr/TIFF where the
tool needs it, runs the tool and writes RO-Crate metadata.

The tool is the original BIAFLOWS wrapper of W_CountMaskOverlap v1.0.1, unchanged in /app/biaflows/,
called BIAFLOWS style (--infolder --outfolder --gtfolder --local -nmc --<id> <value>).
"""
import json
import os
from pathlib import Path

from bilayers_auto import run
from bilayers_auto.biaflows import biaflows_tool, descriptor_from_bilayers
from bilayers_auto.labels import RESERVED_PARAMS

CONFIG = Path(__file__).with_name("config.yaml")
BIAFLOWS_WRAPPER = ["python3.7", "/app/biaflows/wrapper.py"]


def tool(ctx):
    # BiaflowsJob reads the parameter types from a descriptor.json: written from config.yaml, without
    # the parameters bilayers_auto handles itself (they are not passed to the tool)
    descriptor = descriptor_from_bilayers(ctx.spec)
    descriptor["inputs"] = [param for param in descriptor["inputs"] if param["id"] not in RESERVED_PARAMS]
    descriptor_path = ctx.workdir / "descriptor.json"
    descriptor_path.write_text(json.dumps(descriptor, indent=2), encoding="utf-8")
    # BIAFLOWS' prepare_data makes its working folders under $HOME: keep them in the staging folder
    os.environ["HOME"] = str(ctx.workdir)
    biaflows_tool([*BIAFLOWS_WRAPPER, "--descriptor", str(descriptor_path)])(ctx)


if __name__ == "__main__":
    raise SystemExit(run(spec=CONFIG, tool=tool))
