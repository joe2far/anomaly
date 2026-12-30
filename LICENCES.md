# LICENCES.md

Anomaly's code is MIT-licensed (see LICENSE, © Joe Farrell). The published
candidate data in `data/` is CC BY 4.0 (see data/LICENSE). The data sources it consults are
each governed by their own terms. **You are responsible for complying with them**
when you wire up the real endpoints. The placeholder imagery shipped with v1
is generated locally and carries no third-party terms.

## Imagery & elevation

| Source | Coverage | Licence | Attribution required |
|---|---|---|---|
| Tailte Éireann orthophotography | ROI | **Licensed, not open.** Needs a Tailte Éireann / MapGenie licence or credentials; terms of that licence govern analysis use. Off by default in Anomaly. | "© Tailte Éireann" |
| Geological Survey Ireland — LiDAR DTM tiles and hillshade services | ROI (partial coverage) | CC BY 4.0 (stated in every tile zip and the coverage layer `LICENCE` field) | "Contains Irish Public Sector Data (Geological Survey Ireland) licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) licence." TII/OPW tiles: also credit Transport Infrastructure Ireland / Office of Public Works |
| OSi historic 6-inch / 25-inch | ROI | OSi open data (historic series) | "© Ordnance Survey Ireland" |
| OpenDataNI / LPS aerial | NI | OGL-NI v1.0 | "© Crown copyright, Land & Property Services NI" |
| DAERA / OSNI LiDAR | NI | OGL-NI v1.0 (varies by tile set) | "© Crown copyright, OSNI / DAERA" |
| OpenStreetMap (base map) | All | ODbL 1.0 | "© OpenStreetMap contributors" |

## Vector / archaeological

| Source | Coverage | Licence | Attribution required |
|---|---|---|---|
| National Monuments Service — SMR (Archaeological Survey of Ireland) | ROI | CC BY 4.0 (data.gov.ie "National Monuments Service - Archaeological Survey of Ireland"; bulk version date 01/12/2025) | "© National Monuments Service, Government of Ireland" |
| Historic Environment Record (NI) | NI | OGL-NI v1.0 | "© Crown copyright, Historic Environment Division, DfC" |

Checked 1 Nov 2026. Tailte orthophoto was previously listed here as CC-BY-style
open data; that was wrong. The only Tailte ortho endpoints found (GeoHive INSPIRE
view service, MapGenie, GSI-hosted Tailte/Imagery folders) are access-limited or
token-protected. Esri-hosted ArcGIS REST services *published by GSI or NMS
themselves* (the GSI LiDAR services, the NMS SMR FeatureServer) are the
publisher's own open data, not Esri World Imagery, and are fine to use.

## Forbidden by Anomaly

Anomaly **must not** be wired to commercial aerial providers whose terms
prohibit programmatic analysis:

- Google Maps / Google Earth
- Microsoft Bing Aerial
- Esri World Imagery (where the terms restrict bulk programmatic ML use)

These are excluded by policy, not by accident. If you want different imagery,
use Tailte Éireann + GSI + LPS — they're better data for Irish features
anyway.

## Surfacing attribution in the UI

The footer in the React app renders attribution text for every active data
source on every page. The `/api/attribution` endpoint returns the licence
text and link for inclusion in exports. **Do not** ship UI builds that strip
those attributions.

## Published data (static site)

The static GitHub Pages site publishes the committed files in `data/`
(manifest, candidate batches, queue, schemas). They are licensed **CC BY 4.0**
(`data/LICENSE`), matching the sources they are derived from:

| Component | Licence | Attribution / notice |
|---|---|---|
| Candidate batches (`data/batches/*.geojson`), manifest, queue | CC BY 4.0 | "Anomaly contributors"; plus the GSI and NMS notices below |
| GSI LiDAR (analysed imagery) | CC BY 4.0 | "Contains Irish Public Sector Data (Geological Survey Ireland) licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) licence." |
| OPW NASC 2 m LiDAR (analysed imagery, Featherbed batch) | CC BY 4.0 | "Copyright Government of Ireland. LiDAR DTM created for the Office of Public Works, distributed by Geological Survey Ireland, licensed under Creative Commons Attribution 4.0 International (CC BY 4.0)." |
| NMS SMR (nearest-record fields, recall, `data/reference/smr_index.csv.gz`) | CC BY 4.0 | "© National Monuments Service, Government of Ireland" |
| OpenStreetMap raster tiles (base map, display only) | ODbL 1.0 | "© OpenStreetMap contributors" |
| MapLibre GL JS (bundled in the site) | BSD-3-Clause | MapLibre contributors |

Only batches made from open sources (GSI LiDAR, NMS SMR) are published. A run
that used licensed Tailte orthophoto must not be published unless that licence
allows it. Both the static site's footer and its About page show the
attributions above. Joe decided on 29 Dec 2026 to publish exact candidate
points, including unrecorded ones.

## Anomaly code

The Python and TypeScript code in this repository is MIT licensed (LICENSE).
