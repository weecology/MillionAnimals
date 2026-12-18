"""Iguanas from Above gold standard (Varela-Jaramillo et al.), Galápagos marine iguanas.

Figshare: https://figshare.com/articles/dataset/Gold_Standard_Dataset_-_Iguanas_from_Above_Project/25196306

The point labels are in the Zooniverse classification export
``iguanas-from-above-classifications_anonymized_GoldStandard.csv``
(https://ndownloader.figshare.com/files/46863763). Each row is one person's classification
of one image; rows with ``expert == "expert"`` are the experts' own marks. Iguanas are
marked in task ``T2`` as points in the image's natural pixel coordinates, with
``tool_label`` giving the class ("Adult Male alone", "Others (females, young males,
juveniles)", "Partial iguana", ...). The image file name is in ``subject_data``.

This converter keeps the most recent expert classification of each Zooniverse subject
(image) and writes one
point per iguana mark. Images an expert saw with no iguanas produce no rows.

Caveats checked against ``iguanas-from-above-aggregateddataset-GoldStandard.csv``: expert
marks exist for 1,593 of its 4,345 images, and the number of marks equals its
``expert_count`` for about 91% of those, so ``expert_count`` was partly tallied outside
Zooniverse. The images themselves are not in the figshare record.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Optional, Sequence

import pandas as pd

from .. import schema
from ..formats import _label_for

SOURCE = "Varela-Jaramillo et al. 2024 Iguanas from Above"
IGUANA_TASKS = ("T2",)
USECOLS = [
    "classification_id", "expert", "created_at", "annotations", "subject_data", "subject_ids"
]


def _image_name(subject_data: str) -> Optional[str]:
    # The key is "image_name" in the 1st launch and "Image_name" in later launches.
    for subject in json.loads(subject_data).values():
        for key, value in subject.items():
            if key.lower() in ("image_name", "filename") and value:
                return value
    return None


def convert(classifications_csv,
            images_dir=None,
            source: str = SOURCE,
            tasks: Sequence[str] = IGUANA_TASKS,
            label: Optional[str] = schema.DEFAULT_LABEL,
            label_map: Optional[Dict[str, str]] = None) -> pd.DataFrame:
    df = pd.read_csv(classifications_csv, usecols=USECOLS)
    experts = df[df["expert"].astype(str).str.lower() == "expert"].copy()
    experts["image_name"] = experts["subject_data"].map(_image_name)
    experts = (experts.dropna(subset=["image_name"]).sort_values(
        ["created_at", "classification_id"]).drop_duplicates("subject_ids", keep="last"))

    rows = []
    for _, row in experts.iterrows():
        image_path = schema.resolve_image_path(row["image_name"], images_dir)
        for task in json.loads(row["annotations"]):
            if task.get("task") not in tasks or not isinstance(task.get("value"), list):
                continue
            for mark in task["value"]:
                if "x" not in mark or "y" not in mark:
                    continue
                original = mark.get("tool_label")
                out_label = _label_for(original, label, label_map)
                if out_label is None:
                    continue
                rows.append(
                    schema.record(schema.point_wkt(mark["x"], mark["y"]), image_path, source,
                                  out_label, original))
    return schema.to_frame(rows)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--classifications-csv", required=True, type=Path)
    p.add_argument("--images-dir", type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args(argv)
    df = convert(args.classifications_csv, args.images_dir)
    schema.write_annotations(df, args.output)
    print(f"Wrote {len(df)} annotations on {df.image_path.nunique()} images to {args.output}")


if __name__ == "__main__":
    main()
