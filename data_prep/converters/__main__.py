"""Command line entry point.

Examples::

    python -m data_prep.converters coco --input instances.json --images-dir images \
        --source "Smith et al. 2023" --output annotations/smith2023.csv
    python -m data_prep.converters yolo --input labels/ --images-dir images \
        --class-names zebra wildebeest --source "..." --output out.csv
    python -m data_prep.converters label_studio --input export.json --source "..." \
        --output out.csv --keep-class-labels
"""

from __future__ import annotations

import argparse
from pathlib import Path

from . import formats, schema


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m data_prep.converters",
                                description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("format", choices=sorted(formats.READERS))
    p.add_argument("--input", required=True, type=Path,
                   help="COCO/Label Studio JSON, DeepForest CSV, or YOLO/VOC folder")
    p.add_argument("--source", required=True, help="Dataset name for the source column")
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--images-dir", type=Path)
    p.add_argument("--geometry", choices=sorted(schema.GEOMETRY_TYPES), default="box",
                   help="COCO only: which geometry to read")
    p.add_argument("--class-names", nargs="+", help="YOLO only: class names by index")
    p.add_argument("--keep-class-labels", action="store_true",
                   help="Write the published class as label instead of 'Animal'")
    p.add_argument("--check-files", action="store_true",
                   help="Fail if any image_path does not exist")
    args = p.parse_args(argv)

    label = None if args.keep_class_labels else schema.DEFAULT_LABEL
    if args.format == "coco":
        df = formats.from_coco(args.input, args.source, args.images_dir, args.geometry, label)
    elif args.format == "yolo":
        if args.images_dir is None:
            p.error("yolo needs --images-dir to read image sizes")
        df = formats.from_yolo(args.input, args.images_dir, args.source, args.class_names, label)
    else:
        df = formats.READERS[args.format](args.input, args.source, args.images_dir, label)

    schema.write_annotations(df, args.output, check_files=args.check_files)
    print(f"Wrote {len(df)} {schema.geometry_kind(df)} annotations to {args.output}")


if __name__ == "__main__":
    main()
