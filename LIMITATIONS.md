# LIMITATIONS.md

Anomaly is a *recall-with-good-ranking* tool. It's designed to surface things
worth a second look — not to make a determination. Read this before using it.

## What v1 ships with

- **Real LiDAR where GSI has it.** Hillshade and LRM are computed from open
  GSI raw DTM tiles (CC BY 4.0). GSI coverage is patchy (survey blocks, river
  catchments, road corridors); outside it, or with no network, you get a
  watermarked `STUB` placeholder. Tara, for example, has no open GSI DTM.
- **Stub RGB orthophoto.** Tailte Éireann orthophotography is licensed, not
  open. Until a licensed endpoint is configured the RGB layer is a `STUB`
  placeholder, so the analyser is effectively LiDAR-only.
- **SMR: real if downloaded.** `make smr` fetches the full NMS SMR (~140k
  located records). Without it, a five-record fixture is used.

## Expected accuracy when real data is wired up

These are honest *order-of-magnitude* expectations, not measurements:

- **Recall** (finds known SMR sites in a hidden hold-out): probably 40–70%
  depending on category. Ringforts and large barrows: better. Fulachta
  fiadh, ploughed-out enclosures, faint cropmarks: worse.
- **Precision**: low. Expect that 0.5–2% of returned findings are genuinely
  novel and interesting. The other 98% are noise (modern features mistaken
  for archaeology, drumlins flagged as barrows, lazy beds flagged as banks,
  etc.).
- **False positives at scale**: with the prefilter doing its job we expect on
  the order of 10–30 findings per km² of pasture/upland. Urban tiles are
  skipped by default and would otherwise produce many more.

## What Anomaly is bad at

- **Cropmarks in continental-style arable**: Irish agriculture is
  predominantly pasture; cropmark visibility is much lower than in eastern
  England. Even with great imagery, parchmarks are rare.
- **Megaliths** (dolmens, wedge tombs, court tombs): often too small or too
  rocky-natural for the prefilter to favour. The pipeline will see them but
  rank them lower than circular earthworks. Manual filtering on category
  helps.
- **Submerged features** (crannogs, intertidal): not reliably detectable in
  RGB; LiDAR sometimes helps but only if the survey covered shoreline.
- **Date-of-feature inference**: the analyser will guess at era; it's often
  wrong. Use the analyser's categorisation as a *hint*, not a finding.

## What Anomaly must NOT be used for

- Surveillance, stalking, tracking, or identifying individuals.
- Targeting private residences.
- Searching for evidence of crimes — that is forensics, not amateur AI.
- Face, plate, or identity recognition.
- **Excavation or metal-detecting on or near protected sites.** Ireland's
  National Monuments Acts make unauthorised disturbance of recorded
  monuments and archaeological sites a serious offence. Surfacing a possible
  site is fine. Acting on it physically without a licence from the National
  Monuments Service is not. If you spot something promising, report it to the
  NMS or your local archaeology officer; don't dig.

The refusal layer in `backend/anomaly/refusal/` blocks AOI submissions whose
notes mention any of the above, and the analyser prompt has a matching
refusal so even unfiltered requests don't get help.

## CRS caveats

Distances and areas in the pipeline are computed in **EPSG:2157 (ITM)**,
metres. Display is in **EPSG:3857 (Web Mercator)** which distorts areas at
Irish latitudes (~30% over-large compared to ITM). The numbers you see in the
UI — area, distances, prefilter scores — come from the ITM side; the map
visual is for orientation only.

## When the analyser is wrong

The vision step is a probabilistic process. It will hallucinate features,
misclassify categories, and miss obvious things — that's why feedback is the
first-class input. Every 👍 / 👎 / 🤔 is stored against the finding, and
`anomaly tune` summarises feedback to suggest category-weight adjustments.

If you can, run `anomaly validate <run_id>` against an AOI with known SMR
monuments hidden from the analyser. The rediscovery rate is the only honest
quality metric in the toolkit.
