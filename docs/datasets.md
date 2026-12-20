# Datasets

There are three datasets within the MillionAnimals package: AnimalBoxes, AnimalPoints, and AnimalPolygons. Each combines many source datasets from published papers and survey programs. Below, every source that is downloaded to HiPerGator is described, grouped by annotation geometry, with a sample image drawn with its annotations.

Sample images are generated from the converted annotations by `docs/scripts/make_dataset_previews.py`: one image per source, chosen at random (fixed seed) among the images with at least the median number of annotations, and cropped to the densest 1,200-pixel window so individual animals are visible. A source shows its image as soon as it is converted, and this page is rebuilt from `data_prep/source_registry/sources.yaml` at every docs build.

*The current release is pre-release and not final. See [Dataset tracking](dataset_tracking.md) for every source under consideration, the ones waiting on a download or a decision, and the ones that were rejected.*

## Dataset Filtering and Management

MillionAnimals datasets can contain very large numbers of annotations. Use source filtering to inspect and subset data before training.

### Source Filtering

List available sources:

```py
from millionanimals.datasets.AnimalPoints import AnimalPointsDataset
dataset = AnimalPointsDataset()
sources = sorted(dataset.df.source.unique())
print("Available sources:", sources[:10], "...")
```

Include only specific sources (example pattern):

```py
import pandas as pd
from millionanimals.datasets.AnimalBoxes import AnimalBoxesDataset

dataset = AnimalBoxesDataset()
subset_sources = ["Example Source Name"]
subset_df = dataset.df[dataset.df.source.isin(subset_sources)].copy()
```

### Mini-datasets

Each geometry includes mini versions intended for quick smoke tests and visualization checks. See the package release notes for the current mini split contents.

<!-- BEGIN GENERATED -->
## Boxes

### Desgarnier et al. 2022 eagle rays, New Caledonia

![Desgarnier et al. 2022 eagle rays, New Caledonia](public/datasets/desgarnier2022_eagle_rays.jpg)

- **Status:** {bdg-info}`converted`
- **Citation:** Desgarnier et al. 2022, Putting eagle rays on the map by coupling aerial video-surveys and deep learning (Biological Conservation)
- **Taxa:** Spotted eagle rays; New Caledonia lagoon
- **Platform:** Manned aircraft (ULM), video frames, RGB
- **Labels:** One `.txt` per image (YOLO-style boxes, to confirm); 254 annotated JPEGs
- **Licence:** CC BY 4.0
- **Converted:** 319 annotations on 254 images
- **Data:** [download](https://zenodo.org/records/6388595)
- **Tracking:** [#16](https://github.com/weecology/MillionAnimals/issues/16)

### Duporge et al. 2021 African elephants in WorldView satellite imagery

![Duporge et al. 2021 African elephants in WorldView satellite imagery](public/datasets/duporge2021_elephants_worldview.jpg)

- **Status:** {bdg-info}`converted`
- **Citation:** Duporge et al. 2021, Using very-high-resolution satellite imagery and deep learning to detect and count African elephants in heterogeneous landscapes (RSEC)
- **Taxa:** African elephant; Addo, South Africa and Botswana
- **Platform:** Satellite (WorldView-3/4), 600x600 chips
- **Labels:** Bounding boxes, `train_labels.csv` / `test_labels.csv`; 212 PNG chips
- **Licence:** CC BY 4.0 (imagery (c) Maxar; credit required)
- **Converted:** 1,434 annotations on 211 images
- **Data:** [download](https://zenodo.org/records/17360762)
- **Tracking:** [#21](https://github.com/weecology/MillionAnimals/issues/21)

### white rhino detection in WorldView satellite imagery

![white rhino detection in WorldView satellite imagery](public/datasets/white_rhino_worldview.jpg)

- **Status:** {bdg-info}`converted`
- **Citation:** Automated Rhinoceros Detection in Satellite Imagery using Deep Learning (Scientific Reports)
- **Taxa:** White rhinoceros; rhino farm, South Africa
- **Platform:** Satellite (WorldView-3), 512x512 chips
- **Labels:** YOLO boxes; `Real_Labels.zip` has 860 real images + labels; separate synthetic set
- **Licence:** CC BY 4.0 (imagery (c) Maxar)
- **Converted:** 4,223 annotations on 860 images
- **Data:** [download](https://zenodo.org/records/17360632)
- **Tracking:** [#22](https://github.com/weecology/MillionAnimals/issues/22)

### AUTH-Sheep drone video

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Doll et al. 2024, AUTH-Sheep: An Annotated Video Dataset for Detection and Tracking of Sheep in UAV Imagery (CamTrap workshop)
- **Taxa:** Sheep; Greece
- **Platform:** Drone video, RGB
- **Labels:** Oriented bounding boxes per frame (`videoN_annotations_obb.json`), 4 videos
- **Licence:** CC BY 4.0
- **Data:** [download](https://zenodo.org/records/13843376)
- **Tracking:** [#25](https://github.com/weecology/MillionAnimals/issues/25)

### BIRDSAI / Conservation Drones thermal video

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Bondi et al. 2020, BIRDSAI: A Dataset for Detection and Tracking in Aerial Thermal Infrared Videos (WACV)
- **Taxa:** Elephants, giraffes, lions, other mammals and humans; southern Africa
- **Platform:** Fixed-wing drone, thermal infrared video
- **Labels:** Bounding boxes in MOT CSV (frame, id, x, y, w, h, class, species); real and synthetic sequences
- **Licence:** CDLA-Permissive-1.0
- **Data:** [download](https://lila.science/datasets/conservationdrones)
- **Tracking:** [#13](https://github.com/weecology/MillionAnimals/issues/13)

### Delplanque et al. 2022 African mammals

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Delplanque et al. 2022, Multispecies detection and identification of African mammals in aerial imagery using CNNs (Remote Sensing in Ecology and Conservation)
- **Taxa:** Alcelaphinae (topi, hartebeest), buffalo, elephant, kob, warthog, waterbuck; DRC / Tanzania / Kenya
- **Platform:** Manned aircraft, oblique RGB
- **Labels:** Bounding boxes, COCO JSON (`train/val/test_big_size_A_B_E_K_WH_WB.json` and `*_subframes_*.json`)
- **Licence:** CC BY-NC-SA 4.0 (non-commercial, share-alike)
- **Data:** [download](https://doi.org/10.58119/ULG/MIRUU5)
- **Tracking:** [#9](https://github.com/weecology/MillionAnimals/issues/9)

### Duke olive ridley sea turtles, Ostional

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Gray et al. 2019, A convolutional neural network for detecting sea turtles in drone imagery (MEE); Dryad doi:10.5061/dryad.5h06vv2
- **Taxa:** Olive ridley sea turtles; Ostional, Costa Rica
- **Platform:** Drone, nadir RGB
- **Labels:** Unclear: `turtle_image_metadata.csv` (41 MB) holds detections/validated false positives; `duke_turtles_r1.zip` holds 390 JPGs (likely crops)
- **Licence:** CC0 1.0
- **Data:** [download](https://zenodo.org/records/5004596)
- **Tracking:** [#28](https://github.com/weecology/MillionAnimals/issues/28)

### Eikelboom et al. 2019 savanna mammals, aerial survey

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Eikelboom et al. 2019, Improving the precision and accuracy of animal population estimates with aerial image object detection (MEE)
- **Taxa:** Zebra, elephant, giraffe; Tsavo, Kenya
- **Platform:** Manned aircraft, oblique RGB
- **Labels:** Bounding boxes; about 4,300 annotations (3,003 / 452 / 850)
- **Licence:** CC0
- **Data:** [download](https://data.4tu.nl/articles/_/12713903/1)
- **Tracking:** [#20](https://github.com/weecology/MillionAnimals/issues/20)

### Hinke et al. 2022 penguins and fur seals, thermal + RGB

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Hinke et al. 2022, Evaluating thermal and color sensors for automating detection of penguins and pinnipeds in images collected with an unoccupied aerial system (Drones)
- **Taxa:** Gentoo and chinstrap penguins, Antarctic fur seals; Cape Shirreff, Antarctica
- **Platform:** Drone, paired thermal + RGB (FLIR Duo Pro R)
- **Labels:** CSV annotations per species/sensor (e.g. `Peng_RGB_MC_Training.csv`); 84 images in the archive; sheet lists 6,314 objects
- **Licence:** CC BY 4.0
- **Data:** [download](https://zenodo.org/records/6714100)
- **Tracking:** [#17](https://github.com/weecology/MillionAnimals/issues/17)

### ICAERUS annotated goats, France

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** ICAERUS Horizon project (Idele), small ruminants use case
- **Taxa:** Goats; France
- **Platform:** Drone, low altitude, nadir and oblique RGB
- **Labels:** Bounding boxes, 2,790 boxes; 287 JPGs plus nested zips
- **Licence:** CC BY 4.0
- **Data:** [download](https://zenodo.org/records/14929694)
- **Tracking:** [#24](https://github.com/weecology/MillionAnimals/issues/24)

### ICAERUS grazing cattle, France

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** ICAERUS Horizon project (Idele), livestock monitoring use case
- **Taxa:** Cattle; farms in western France
- **Platform:** Drone (DJI Mavic 3 Enterprise/Thermal), nadir RGB
- **Labels:** Bounding boxes, Pascal VOC XML + YOLO TXT; 4,941 boxes on 1,385 images
- **Licence:** CC BY 4.0
- **Data:** [download](https://zenodo.org/records/11048412)
- **Tracking:** [#23](https://github.com/weecology/MillionAnimals/issues/23)

### Izembek Lagoon waterfowl

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Weiser et al. 2022 (USGS), Izembek Lagoon fall waterfowl survey
- **Taxa:** Brant, Canada goose, emperor goose, gulls; Alaska
- **Platform:** Manned aircraft, nadir RGB (8688x5792)
- **Labels:** Points converted to fixed-size boxes, COCO Camera Traps JSON; 521,270 boxes on 9,267 images (about 4,281 empty)
- **Licence:** CC0 1.0
- **Data:** [download](https://lila.science/datasets/izembek-lagoon-waterfowl/)
- **Tracking:** [#11](https://github.com/weecology/MillionAnimals/issues/11)

### NOAA Arctic Seals 2019

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** NOAA Alaska Fisheries Science Center, Kotzebue Sound 2019 survey
- **Taxa:** Ringed seals and pups, bearded seals; Alaska sea ice
- **Platform:** Manned aircraft, paired RGB + thermal
- **Labels:** Bounding boxes, about 14,000 on RGB and 14,000 on thermal; detections CSV
- **Licence:** CDLA-Permissive-1.0
- **Data:** [download](https://lila.science/datasets/noaa-arctic-seals-2019/)
- **Tracking:** [#12](https://github.com/weecology/MillionAnimals/issues/12)

### WAID wildlife aerial images from drone

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Mou et al. 2023, WAID: A Large-Scale Dataset for Wildlife Detection with Drones (Applied Sciences)
- **Taxa:** Sheep, cattle, seal, camel, kiang, zebra
- **Platform:** Drone, RGB
- **Labels:** YOLO boxes; about 14,000 images and 14,275 objects
- **Licence:** None stated: repo has no LICENSE file
- **Data:** [download](https://github.com/xiaohuicui/WAID)
- **Tracking:** [#26](https://github.com/weecology/MillionAnimals/issues/26)

### Weecology global bird detection benchmark

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Weinstein et al. 2022, A general deep learning model for bird detection in high-resolution airborne imagery (Ecological Applications)
- **Taxa:** Birds worldwide: terns (Senegal), penguins (Antarctica), albatross/rockhopper (Falklands), waterfowl (New Mexico, Michigan), eiders/geese (Eastern Canada), Everglades wading birds, Palmyra seabirds, Poland, Monash, SeabirdWatch, Neill
- **Platform:** Drone and manned aircraft, RGB
- **Labels:** Bounding boxes, CSV `image_path, xmin, xmax, ymin, ymax, label`, already split into train/test per dataset
- **Licence:** CC BY 4.0
- **Data:** [download](https://zenodo.org/records/5033174)
- **Tracking:** [#8](https://github.com/weecology/MillionAnimals/issues/8)

## Points

### Aerial Elephant Dataset

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Naudé & Joubert 2019, The Aerial Elephant Dataset (CVPR workshops)
- **Taxa:** African bush elephant; southern Africa
- **Platform:** Manned aircraft, oblique RGB
- **Labels:** Points; 15,581 elephants on 2,074 images
- **Licence:** CC0 1.0
- **Data:** [download](https://zenodo.org/records/3234780)
- **Tracking:** [#14](https://github.com/weecology/MillionAnimals/issues/14)

### Antarctic penguin colonies density-map dataset

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Counting animals in aerial images with a density map estimation model (Ecological Informatics); Dryad mirror doi:10.5061/dryad.8931zcrv8
- **Taxa:** Pygoscelis penguins; Antarctica
- **Platform:** Drone / aerial, RGB, low resolution
- **Labels:** Point annotations exported as JSON per annotator set (JACK, LUKE, MAISIE, THOMAS); sheet lists 137,365 objects
- **Licence:** CC0 1.0
- **Data:** [download](https://zenodo.org/records/7702635)
- **Tracking:** [#18](https://github.com/weecology/MillionAnimals/issues/18)

### Iguanas from Above (Galápagos marine iguanas)

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Varela-Jaramillo et al. 2024, Iguanas from Above
- **Taxa:** Galápagos marine iguana
- **Platform:** Drone, RGB
- **Labels:** Expert point marks (gold standard), Zooniverse CSV

## Polygons

### Gray et al. 2019 cetacean drone imagery

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Gray et al. 2019, Drones and convolutional neural networks facilitate automated and accurate cetacean species identification and photogrammetry (MEE)
- **Taxa:** Humpback, Antarctic minke and blue whales; Antarctica
- **Platform:** Drone, nadir RGB
- **Labels:** Polygon masks with species, VIA JSON (`via_region_data.json` per split)
- **Licence:** CC0 1.0
- **Data:** [download](https://zenodo.org/records/4933008)
- **Tracking:** [#15](https://github.com/weecology/MillionAnimals/issues/15)

### SAVMAP Kuzikus savanna mammals

*Sample image appears once this source is converted.*

- **Status:** {bdg-primary}`downloaded`
- **Citation:** Reinhard et al. / Ofli et al. 2016 SAVMAP, Kuzikus reserve
- **Taxa:** Large mammals (rhino, eland, kudu, oryx and others, mostly labelled 'animal'); Namibia
- **Platform:** Drone (eBee), nadir RGB
- **Labels:** Polygons, GeoJSON/shapefile (`savmap_annotations_2014.geojson`), 654 JPGs, about 1,183 objects
- **Licence:** Academic Free License 3.0
- **Data:** [download](https://zenodo.org/records/1204408)
- **Tracking:** [#19](https://github.com/weecology/MillionAnimals/issues/19)

<!-- END GENERATED -->
