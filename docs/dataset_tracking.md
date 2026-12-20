# Dataset tracking

Every dataset considered for MillionAnimals, where it is in the pipeline, and why the rejected ones were turned down. This page is generated from [`data_prep/source_registry/sources.yaml`](https://github.com/weecology/MillionAnimals/blob/main/data_prep/source_registry/sources.yaml) at every docs build; sizes and counts were measured on HiPerGator on 2026-12-20.

To propose a dataset, open an issue with the `new-data` label ([examples](https://github.com/weecology/MillionAnimals/issues?q=label%3Anew-data)).

::::{grid} 2 3 3 6
:gutter: 2

:::{grid-item-card}
:class-card: ma-tile

<span class="ma-tile-value">53</span>

**Tracked**

<span class="ma-tile-note">every source considered</span>

:::

:::{grid-item-card}
:class-card: ma-tile

<span class="ma-tile-value">20</span>

**On HiPerGator**

<span class="ma-tile-note">426 GB</span>

:::

:::{grid-item-card}
:class-card: ma-tile

<span class="ma-tile-value">3</span>

**Converted**

<span class="ma-tile-note">5,976 annotations, 1,325 images</span>

:::

:::{grid-item-card}
:class-card: ma-tile

<span class="ma-tile-value">0</span>

**Released**

<span class="ma-tile-note">in a packaged dataset</span>

:::

:::{grid-item-card}
:class-card: ma-tile

<span class="ma-tile-value">26</span>

**Waiting**

<span class="ma-tile-note">blocked, requested, undecided or not fetched</span>

:::

:::{grid-item-card}
:class-card: ma-tile

<span class="ma-tile-value">7</span>

**Rejected**

<span class="ma-tile-note">with the reason logged</span>

:::

::::

## Pipeline

| Status | Sources | Meaning |
|---|---|---|
| {bdg-success}`released` | 0 | Packaged into an AnimalBoxes, AnimalPoints or AnimalPolygons release |
| {bdg-info}`converted` | 3 | Annotations written in the shared format |
| {bdg-primary}`downloaded` | 17 | Raw files on HiPerGator; converter not run yet |
| {bdg-danger}`blocked` | 3 | Public, but the download fails from HiPerGator |
| {bdg-warning}`requested` | 7 | Not public; waiting on the authors |
| {bdg-warning}`needs-decision` | 9 | Open, but a licence, format or scope question is unsettled |
| {bdg-secondary}`candidate` | 7 | Evaluated and open; not downloaded yet |
| {bdg-dark}`rejected` | 7 | Will not be added |

## On HiPerGator

Sources whose raw files are downloaded. Images and annotations are counted from the converted `annotations.csv`; see [Datasets](datasets.md) for taxa, licences and sample images.

| Source | Status | Geometry | On disk | Images | Annotations | Issue |
|---|---|---|--:|--:|--:|---|
| [Desgarnier et al. 2022 eagle rays, New Caledonia](https://zenodo.org/records/6388595) | {bdg-info}`converted` | box | 0.6 GB | 254 | 319 | [#16](https://github.com/weecology/MillionAnimals/issues/16) |
| [Duporge et al. 2021 African elephants in WorldView satellite imagery](https://zenodo.org/records/17360762) | {bdg-info}`converted` | box | 0.4 GB | 211 | 1,434 | [#21](https://github.com/weecology/MillionAnimals/issues/21) |
| [white rhino detection in WorldView satellite imagery](https://zenodo.org/records/17360632) | {bdg-info}`converted` | box | 0.1 GB | 860 | 4,223 | [#22](https://github.com/weecology/MillionAnimals/issues/22) |
| [AUTH-Sheep drone video](https://zenodo.org/records/13843376) | {bdg-primary}`downloaded` | box | 2.3 GB |  |  | [#25](https://github.com/weecology/MillionAnimals/issues/25) |
| [Aerial Elephant Dataset](https://zenodo.org/records/3234780) | {bdg-primary}`downloaded` | point | 16 GB |  |  | [#14](https://github.com/weecology/MillionAnimals/issues/14) |
| [Antarctic penguin colonies density-map dataset](https://zenodo.org/records/7702635) | {bdg-primary}`downloaded` | point | 0.4 GB |  |  | [#18](https://github.com/weecology/MillionAnimals/issues/18) |
| [BIRDSAI / Conservation Drones thermal video](https://lila.science/datasets/conservationdrones) | {bdg-primary}`downloaded` | box | 4.0 GB |  |  | [#13](https://github.com/weecology/MillionAnimals/issues/13) |
| [Delplanque et al. 2022 African mammals](https://doi.org/10.58119/ULG/MIRUU5) | {bdg-primary}`downloaded` | box | 13 GB |  |  | [#9](https://github.com/weecology/MillionAnimals/issues/9) |
| [Duke olive ridley sea turtles, Ostional](https://zenodo.org/records/5004596) | {bdg-primary}`downloaded` | box | 7.8 GB |  |  | [#28](https://github.com/weecology/MillionAnimals/issues/28) |
| [Eikelboom et al. 2019 savanna mammals, aerial survey](https://data.4tu.nl/articles/_/12713903/1) | {bdg-primary}`downloaded` | box | 6.1 GB |  |  | [#20](https://github.com/weecology/MillionAnimals/issues/20) |
| [Gray et al. 2019 cetacean drone imagery](https://zenodo.org/records/4933008) | {bdg-primary}`downloaded` | polygon | 2.3 GB |  |  | [#15](https://github.com/weecology/MillionAnimals/issues/15) |
| [Hinke et al. 2022 penguins and fur seals, thermal + RGB](https://zenodo.org/records/6714100) | {bdg-primary}`downloaded` | box | 0.2 GB |  |  | [#17](https://github.com/weecology/MillionAnimals/issues/17) |
| [ICAERUS annotated goats, France](https://zenodo.org/records/14929694) | {bdg-primary}`downloaded` | box | 0.2 GB |  |  | [#24](https://github.com/weecology/MillionAnimals/issues/24) |
| [ICAERUS grazing cattle, France](https://zenodo.org/records/11048412) | {bdg-primary}`downloaded` | box | 17 GB |  |  | [#23](https://github.com/weecology/MillionAnimals/issues/23) |
| Iguanas from Above (Galápagos marine iguanas) | {bdg-primary}`downloaded` | point | 0.3 GB |  |  |  |
| [Izembek Lagoon waterfowl](https://lila.science/datasets/izembek-lagoon-waterfowl/) | {bdg-primary}`downloaded` | box | 133 GB |  |  | [#11](https://github.com/weecology/MillionAnimals/issues/11) |
| [NOAA Arctic Seals 2019](https://lila.science/datasets/noaa-arctic-seals-2019/) | {bdg-primary}`downloaded` | box | 185 GB |  |  | [#12](https://github.com/weecology/MillionAnimals/issues/12) |
| [SAVMAP Kuzikus savanna mammals](https://zenodo.org/records/1204408) | {bdg-primary}`downloaded` | polygon | 3.5 GB |  |  | [#19](https://github.com/weecology/MillionAnimals/issues/19) |
| [WAID wildlife aerial images from drone](https://github.com/xiaohuicui/WAID) | {bdg-primary}`downloaded` | box | 3.3 GB |  |  | [#26](https://github.com/weecology/MillionAnimals/issues/26) |
| [Weecology global bird detection benchmark](https://zenodo.org/records/5033174) | {bdg-primary}`downloaded` | box | 31 GB |  |  | [#8](https://github.com/weecology/MillionAnimals/issues/8) |

### Size on disk

<table class="ma-sizes">
<thead><tr><th>Source</th><th>Status</th><th>On disk</th><th></th></tr></thead>
<tbody>
<tr><td>NOAA Arctic Seals 2019</td><td>downloaded</td><td class="ma-num">185 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:100.0%" title="NOAA Arctic Seals 2019: 185 GB"></div></td></tr>
<tr><td>Izembek Lagoon waterfowl</td><td>downloaded</td><td class="ma-num">133 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:71.9%" title="Izembek Lagoon waterfowl: 133 GB"></div></td></tr>
<tr><td>Weecology global bird detection benchmark</td><td>downloaded</td><td class="ma-num">31 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:16.9%" title="Weecology global bird detection benchmark: 31 GB"></div></td></tr>
<tr><td>ICAERUS grazing cattle, France</td><td>downloaded</td><td class="ma-num">17 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:9.0%" title="ICAERUS grazing cattle, France: 17 GB"></div></td></tr>
<tr><td>Aerial Elephant Dataset</td><td>downloaded</td><td class="ma-num">16 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:8.8%" title="Aerial Elephant Dataset: 16 GB"></div></td></tr>
<tr><td>Delplanque et al. 2022 African mammals</td><td>downloaded</td><td class="ma-num">13 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:7.1%" title="Delplanque et al. 2022 African mammals: 13 GB"></div></td></tr>
<tr><td>Duke olive ridley sea turtles, Ostional</td><td>downloaded</td><td class="ma-num">7.8 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:4.2%" title="Duke olive ridley sea turtles, Ostional: 7.8 GB"></div></td></tr>
<tr><td>Eikelboom et al. 2019 savanna mammals, aerial survey</td><td>downloaded</td><td class="ma-num">6.1 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:3.3%" title="Eikelboom et al. 2019 savanna mammals, aerial survey: 6.1 GB"></div></td></tr>
<tr><td>BIRDSAI / Conservation Drones thermal video</td><td>downloaded</td><td class="ma-num">4.0 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:2.2%" title="BIRDSAI / Conservation Drones thermal video: 4.0 GB"></div></td></tr>
<tr><td>SAVMAP Kuzikus savanna mammals</td><td>downloaded</td><td class="ma-num">3.5 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:1.9%" title="SAVMAP Kuzikus savanna mammals: 3.5 GB"></div></td></tr>
<tr><td>WAID wildlife aerial images from drone</td><td>downloaded</td><td class="ma-num">3.3 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:1.8%" title="WAID wildlife aerial images from drone: 3.3 GB"></div></td></tr>
<tr><td>Gray et al. 2019 cetacean drone imagery</td><td>downloaded</td><td class="ma-num">2.3 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:1.3%" title="Gray et al. 2019 cetacean drone imagery: 2.3 GB"></div></td></tr>
<tr><td>AUTH-Sheep drone video</td><td>downloaded</td><td class="ma-num">2.3 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:1.3%" title="AUTH-Sheep drone video: 2.3 GB"></div></td></tr>
<tr><td>Desgarnier et al. 2022 eagle rays, New Caledonia</td><td>converted</td><td class="ma-num">0.6 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:0.5%" title="Desgarnier et al. 2022 eagle rays, New Caledonia: 0.6 GB"></div></td></tr>
<tr><td>Duporge et al. 2021 African elephants in WorldView satellite imagery</td><td>converted</td><td class="ma-num">0.4 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:0.5%" title="Duporge et al. 2021 African elephants in WorldView satellite imagery: 0.4 GB"></div></td></tr>
<tr><td>Antarctic penguin colonies density-map dataset</td><td>downloaded</td><td class="ma-num">0.4 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:0.5%" title="Antarctic penguin colonies density-map dataset: 0.4 GB"></div></td></tr>
<tr><td>Iguanas from Above (Galápagos marine iguanas)</td><td>downloaded</td><td class="ma-num">0.3 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:0.5%" title="Iguanas from Above (Galápagos marine iguanas): 0.3 GB"></div></td></tr>
<tr><td>Hinke et al. 2022 penguins and fur seals, thermal + RGB</td><td>downloaded</td><td class="ma-num">0.2 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:0.5%" title="Hinke et al. 2022 penguins and fur seals, thermal + RGB: 0.2 GB"></div></td></tr>
<tr><td>ICAERUS annotated goats, France</td><td>downloaded</td><td class="ma-num">0.2 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:0.5%" title="ICAERUS annotated goats, France: 0.2 GB"></div></td></tr>
<tr><td>white rhino detection in WorldView satellite imagery</td><td>converted</td><td class="ma-num">0.1 GB</td><td class="ma-barcell"><div class="ma-bar" style="width:0.5%" title="white rhino detection in WorldView satellite imagery: 0.1 GB"></div></td></tr>
</tbody></table>

### Open questions on downloaded sources

| Source | Question | Issue |
|---|---|---|
| [Delplanque et al. 2022 African mammals](https://doi.org/10.58119/ULG/MIRUU5) | CC BY-NC-SA 4.0. Decide whether non-commercial share-alike sources can be redistributed. | [#9](https://github.com/weecology/MillionAnimals/issues/9) |
| [Hinke et al. 2022 penguins and fur seals, thermal + RGB](https://zenodo.org/records/6714100) | Only 84 images are in the archive; check the annotation geometry before converting. | [#17](https://github.com/weecology/MillionAnimals/issues/17) |
| [WAID wildlife aerial images from drone](https://github.com/xiaohuicui/WAID) | The repo has no licence file, and some images are reused from other datasets. Ask the authors before redistributing. | [#26](https://github.com/weecology/MillionAnimals/issues/26) |
| [Duke olive ridley sea turtles, Ostional](https://zenodo.org/records/5004596) | The annotation format is unclear; inspect turtle_image_metadata.csv before writing a converter. | [#28](https://github.com/weecology/MillionAnimals/issues/28) |
| Iguanas from Above (Galápagos marine iguanas) | The download holds the gold-standard CSVs only; the images must be fetched before the converter can run. |  |

## Waiting

Sources not on HiPerGator yet, and what is holding each one up.

| Source | Status | Published size | What is needed | Issue |
|---|---|---|---|---|
| [AWIR aerial wildlife image repository, Mississippi State](https://scholarsjunction.msstate.edu/gri-publications/2/) | {bdg-danger}`blocked` | about 186 MB (AWIR-Cow 71 MB, AWIR-Deer 60 MB, AWIR-Horse 56 MB) | The zip links are built by JavaScript, so they cannot be fetched from HiPerGator. Download from a browser. | [#27](https://github.com/weecology/MillionAnimals/issues/27) |
| [BuckTales blackbuck drone dataset](https://doi.org/10.17617/3.JCZ9WK (Edmond)) | {bdg-danger}`blocked` | `Detection_Dataset.zip` 3.3 GB; `MOT_Dataset.zip` 17 GB; Re-ID set 65 GB (not needed) | Edmond returns 403 behind a bot check from HiPerGator. Download from a browser and copy over. | [#32](https://github.com/weecology/MillionAnimals/issues/32) |
| [Koger et al. 2023 Kenya ungulates and geladas](https://edmond.mpg.de/dataset.xhtml?persistentId=doi:10.17617/3.EMRZGH) | {bdg-danger}`blocked` | 67.1 GB, single `data-repo.zip` | Edmond returns 403 behind a bot check from HiPerGator. Download from a browser and copy over. | [#10](https://github.com/weecology/MillionAnimals/issues/10) |
| Delplanque, Linchant et al. 2024, Comoé NP oblique survey | {bdg-warning}`requested` |  | The data statement says the data are confidential. | [#31](https://github.com/weecology/MillionAnimals/issues/31) |
| DroneMegaDetector hippopotamus test set | {bdg-warning}`requested` |  | No citation or link; ask who collected it. | [#31](https://github.com/weecology/MillionAnimals/issues/31) |
| LJMU / Conservation Drones proprietary field data | {bdg-warning}`requested` |  | Proprietary DroneMegaDetector training data; ask Wich and Elchik what it contains and whether it can be shared. | [#31](https://github.com/weecology/MillionAnimals/issues/31) |
| [Multi-species wildlife, South African savanna (Allin et al. 2026)](https://datadryad.org/dataset/doi:10.5061/dryad.9ghx3ffvc) | {bdg-warning}`requested` | 446 GB | Confirm the licence and access with the authors; a draft email is in issue 5. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| Price, Khandelwal et al. 2025 zebra behaviour, Mpala | {bdg-warning}`requested` |  | The paper says the data are public, but the host has not been found. | [#31](https://github.com/weecology/MillionAnimals/issues/31) |
| [Shao et al. 2020 cattle](http://bird.nae-lab.org/cattle/) | {bdg-warning}`requested` |  | The plain-HTTP host would not load; ask the coauthors for their copy. | [#31](https://github.com/weecology/MillionAnimals/issues/31) |
| WildlifeMapper multi-species savanna dataset | {bdg-warning}`requested` |  | The boxes have not been released (pending WRTI approval). Ask the DroneMegaDetector coauthors for their copy. | [#31](https://github.com/weecology/MillionAnimals/issues/31) |
| An experimental approach to evaluate drones in terrestrial mammal research | {bdg-warning}`needs-decision` |  | The download is two supplementary spreadsheets, with no imagery. Proposed reject. |  |
| [BAMBI Part 2, OWL-transferred RGB annotations](https://zenodo.org/records/22271042) | {bdg-warning}`needs-decision` |  | Boxes were machine-transferred from thermal and not reviewed by hand. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| [BAMBI Re-ID](https://zenodo.org/records/15532500) | {bdg-warning}`needs-decision` | 75.4 MB | Unknown whether it has per-frame boxes or only identity crops. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| [Big Bird (LILA)](https://lila.science/datasets/big-bird/) | {bdg-warning}`needs-decision` |  | Confirm the UQ licence allows redistribution in a benchmark. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| [Caribou Aerial Patches (OWL)](https://zenodo.org/records/20767534) | {bdg-warning}`needs-decision` | 13.2 GB | Points only, and non-commercial share-alike. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| [Cattle growth monitoring, UAV LiDAR + RGB (WUR)](https://doi.org/10.5281/zenodo.13364663) | {bdg-warning}`needs-decision` | 26.5 GB | Whether dataShare.zip holds usable annotations has not been checked. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| Detecting African hoofed animals in aerial imagery using CNNs | {bdg-warning}`needs-decision` |  | The record holds only the paper PDF. Proposed reject unless the authors share the data. |  |
| Drone and ground-truth data collection protocol | {bdg-warning}`needs-decision` |  | The repo holds code, class definitions and Quarto files; no annotated imagery found yet. |  |
| Thermal drones vs camera traps, Sitka black-tailed deer | {bdg-warning}`needs-decision` |  | The Dryad files are capture histories and trap nights, not annotated imagery, and the API download fails. Proposed reject. |  |
| [BAMBI family (thermal + RGB UAV deer and wild boar)](https://zenodo.org/records/15773102) | {bdg-secondary}`candidate` | 9.4 GB (detection set); 18.7 GB RGB/thermal pairs; 63.6 GB MOT; 44.5 GB geo-referenced part 6 | Lead with the 19,252-frame detection set. Parts 3, 4, 5, 7 and 8 have not been checked. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| [Brent and barnacle geese, Terschelling](https://zenodo.org/records/25185058) | {bdg-secondary}`candidate` | 25.2 GB | The archive also holds a camera-trap subset that data_prep must drop. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| [CAMEL-UAV llamas and alpacas, Peru](https://zenodo.org/records/23600593) | {bdg-secondary}`candidate` |  | Small and clean; the easiest first data_prep PR. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| [Drone images of sheep (Idele / ICAERUS)](https://zenodo.org/records/18889623) | {bdg-secondary}`candidate` | 8.4 GB | Download | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| [MMLA (Imageomics)](https://huggingface.co/imageomics) | {bdg-secondary}`candidate` |  | Now on Hugging Face; also see the SmartWilds collection (#4). | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| [NOAA right whale recognition (Kaggle)](https://www.kaggle.com/c/noaa-right-whale-recognition) | {bdg-secondary}`candidate` |  | Kaggle competition terms; check that they allow redistribution. |  |
| [WildBox African savanna video frames](https://huggingface.co/datasets/3DOMFBK/WildBox) | {bdg-secondary}`candidate` | about 39 GB | Boxes are 3D oriented; needs a 3D-to-2D conversion. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |

## Rejected

| Source | Reason | Issue |
|---|---|---|
| [BAMBI Environment Annotations, Part 1](https://zenodo.org/records/22299388) | Environment masks only, no animals. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| Delplanque, Lamprey et al. 2023, Uganda oblique survey | Cited only in an introduction, and no public data were found. | [#31](https://github.com/weecology/MillionAnimals/issues/31) |
| [From Noise to Nature](https://zenodo.org/records/21401889) | Diffusion-generated synthetic whale images built on an already-tracked dataset. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| Manipal-UAV (Akshatha et al. 2023) | People only; out of scope. | [#31](https://github.com/weecology/MillionAnimals/issues/31) |
| Songdo Vision (Fonod et al. 2025) | Vehicles only; out of scope. | [#31](https://github.com/weecology/MillionAnimals/issues/31) |
| [Three-branch detection framework, South Sudan antelope](https://arxiv.org/pdf/2610.17067) | Methods paper; no dataset released. | [#5](https://github.com/weecology/MillionAnimals/issues/5) |
| Wildlife Aerial Imagery Dataset (Kaggle, sugamg 2026) | A repack of WAID-style classes; use the original sources instead. | [#31](https://github.com/weecology/MillionAnimals/issues/31) |

## Screened from the collection spreadsheet

The [dataset collection spreadsheet](https://docs.google.com/spreadsheets/d/12D3BnlE1car_CzngrwoPG7uySKoaKweYkneEBkgrRKw) lists 366 airborne papers. A first pass (`data_prep/source_registry/generate_airborne_registry.py`) sorted them by how the data can be obtained; promising ones become entries above.

| Access | Papers |
|---|---|
| Data only on request; contact the authors | 292 |
| Needs a manual look (no clear data link) | 68 |
| Link to an open data repository | 6 |
