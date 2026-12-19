"""WildlifeMapper / Mara-Wildlife (Kumar et al., CVPR 2024).

https://github.com/UCSB-VRL/WildlifeMapper

The repository describes one JSON file per image::

    {"image": {"image_id", "width", "height", "file_name"},
     "annotations": [{"id", "bbox": [x, y, w, h], "predicted_iou", "stability_score", ...}]}

Only a sample is public so far (full download scripts are "approvals under review"). Class
names, when present, are read from ``category`` / ``category_name`` / ``label`` /
``category_id`` on each annotation.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Optional

import pandas as pd

from .. import schema
from ..formats import _label_for

SOURCE = "Kumar et al. 2024 WildlifeMapper"
_CLASS_KEYS = ("category", "category_name", "label", "category_id")


def convert(json_dir,
            images_dir=None,
            source: str = SOURCE,
            label: Optional[str] = schema.DEFAULT_LABEL,
            label_map: Optional[Dict[str, str]] = None) -> pd.DataFrame:
    rows = []
    for path in sorted(Path(json_dir).glob("*.json")):
        with open(path) as f:
            doc = json.load(f)
        image = doc.get("image", {})
        name = image.get("file_name") or path.stem + ".jpg"
        image_path = schema.resolve_image_path(name, images_dir)
        for ann in doc.get("annotations", []):
            bbox = ann.get("bbox")
            if not bbox or bbox[2] <= 0 or bbox[3] <= 0:
                continue
            original = next((ann[k] for k in _CLASS_KEYS if k in ann), None)
            out_label = _label_for(original, label, label_map)
            if out_label is None:
                continue
            rows.append(schema.record(schema.xywh_wkt(*bbox), image_path, source, out_label,
                                      original))
    return schema.to_frame(rows)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--json-dir", required=True, type=Path)
    p.add_argument("--images-dir", type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args(argv)
    df = convert(args.json_dir, args.images_dir)
    schema.write_annotations(df, args.output)
    print(f"Wrote {len(df)} annotations to {args.output}")


if __name__ == "__main__":
    main()
