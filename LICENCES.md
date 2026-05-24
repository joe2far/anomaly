# LICENCES.md

Anomaly itself is MIT-licensed (see LICENSE). The data sources it consults are
each governed by their own terms. **You are responsible for complying with them**
when you wire up the real endpoints. The placeholder imagery shipped with v1
is generated locally and carries no third-party terms.

## Imagery & elevation

| Source | Coverage | Licence | Attribution required |
|---|---|---|---|
| Tailte Éireann orthophotography | ROI | Tailte Éireann open data licence (CC-BY-style) | "© Tailte Éireann" |
| Geological Survey Ireland — National LiDAR DTM | ROI | GSI open data licence (CC-BY 4.0 typically) | "© Geological Survey Ireland" |
| OSi historic 6-inch / 25-inch | ROI | OSi open data (historic series) | "© Ordnance Survey Ireland" |
| OpenDataNI / LPS aerial | NI | OGL-NI v1.0 | "© Crown copyright, Land & Property Services NI" |
| DAERA / OSNI LiDAR | NI | OGL-NI v1.0 (varies by tile set) | "© Crown copyright, OSNI / DAERA" |
| OpenStreetMap (base map) | All | ODbL 1.0 | "© OpenStreetMap contributors" |

## Vector / archaeological

| Source | Coverage | Licence | Attribution required |
|---|---|---|---|
| National Monuments Service — SMR | ROI | Open data; check terms on archaeology.ie | "© National Monuments Service, Government of Ireland" |
| Historic Environment Record (NI) | NI | OGL-NI v1.0 | "© Crown copyright, Historic Environment Division, DfC" |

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

## Anomaly code

The Python and TypeScript code in this repository is MIT licensed.
