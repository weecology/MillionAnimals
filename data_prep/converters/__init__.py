"""Convert source annotations into the shared MillionAnimals format.

See :mod:`data_prep.converters.schema` for the format, :mod:`data_prep.converters.formats`
for readers of common formats (COCO, YOLO, Pascal VOC, Label Studio, DeepForest CSV and
other tables) and :mod:`data_prep.converters.sources` for source-specific converters.
"""

from .schema import (DEFAULT_LABEL, REQUIRED_COLUMNS, geometry_kind, to_deepforest, validate,
                     write_annotations)
from .formats import (READERS, from_coco, from_deepforest_csv, from_label_studio,
                      from_pascal_voc, from_table, from_yolo)

__all__ = [
    "DEFAULT_LABEL",
    "REQUIRED_COLUMNS",
    "READERS",
    "from_coco",
    "from_deepforest_csv",
    "from_label_studio",
    "from_pascal_voc",
    "from_table",
    "from_yolo",
    "geometry_kind",
    "to_deepforest",
    "validate",
    "write_annotations",
]
