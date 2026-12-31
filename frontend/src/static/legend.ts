// Public explanations of every category the pipeline and map recognise.
// Colours always come from categoryColour(), which the public map also uses.

export interface LegendEntry {
  id: string;
  name: string;
  explanation: string;
}

export const LEGEND: LegendEntry[] = [
  {
    id: "barrow",
    name: "Barrow",
    explanation: "A prehistoric burial mound, often ringed by a ditch and bank; shows in LiDAR as a small circular mound or ring.",
  },
  {
    id: "ringfort",
    name: "Ringfort (rath or cashel)",
    explanation: "An early medieval enclosed farmstead, usually a circular bank and ditch (rath) or stone wall (cashel) about 20–60 m across; shows as a circular or partly circular ring.",
  },
  {
    id: "enclosure",
    name: "Enclosure",
    explanation: "An area surrounded by a bank, ditch, wall or hedge, whose original use is often unclear; shows as a closed or partial round, oval or angular outline.",
  },
  {
    id: "fulacht_fiadh",
    name: "Fulacht fiadh",
    explanation: "A prehistoric cooking or heating site, marked by a spread of fire-cracked stone near water; shows as a low horseshoe- or kidney-shaped mound, usually 5–15 m across.",
  },
  {
    id: "souterrain",
    name: "Souterrain",
    explanation: "An underground stone-lined passage or chamber, usually built in the early medieval period, often within a ringfort; may show only as a small pit where an entrance collapsed.",
  },
  {
    id: "mound",
    name: "Mound",
    explanation: "A raised heap of earth or stone whose purpose is uncertain, which may be a burial, clearance cairn or natural rise; shows as a rounded or oval bump.",
  },
  {
    id: "earthwork",
    name: "Earthwork",
    explanation: "A bank, ditch, terrace or hollow way made by moving earth; shows as a straight or curving raised or sunken line unlike modern field boundaries.",
  },
  {
    id: "field_system",
    name: "Field system",
    explanation: "Traces of past farming, such as old field boundaries or cultivation ridges like lazy beds; shows as connected small plots or sets of parallel ridges and furrows.",
  },
  {
    id: "structure",
    name: "Building or structure",
    explanation: "Remains of a building, such as an abandoned cottage, hut or stone clochán; shows as a rectangular or circular outline of low walls, a platform or a sunken floor.",
  },
  {
    id: "ground_impression",
    name: "Hollow or disturbed ground",
    explanation: "A local hollow or patch of disturbed ground that may mark past activity, though it can also be natural; shows as a shallow pit, depression or uneven patch.",
  },
  {
    id: "vegetation_mark",
    name: "Cropmark or vegetation mark",
    explanation: "A difference in plant growth or colour that can reveal buried walls or ditches; most visible in aerial photos, while LiDAR may show only a faint rise or dip, or nothing.",
  },
  {
    id: "geometric_anomaly",
    name: "Unusual geometric shape",
    explanation: "A regular shape or arrangement with no obvious modern explanation; shows as straight lines, corners, circles or evenly spaced marks whose purpose is unknown.",
  },
  {
    id: "geological",
    name: "Natural or geological feature",
    explanation: "An unusual natural feature, such as a rock outcrop, cave entrance or landslip; shows as a rough outcrop, sudden opening or irregular scar in the terrain.",
  },
  {
    id: "dumping",
    name: "Dumped material",
    explanation: "Waste, rubble or spoil left on the ground, often in modern times; may show as an irregular heap or patch of uneven ground, though LiDAR cannot tell what the material is.",
  },
  {
    id: "other",
    name: "Other",
    explanation: "Anything else unusual that does not fit the categories above; its shape in LiDAR varies, and the candidate's description explains what was seen.",
  },
];

// Alternative names recognised by the pipeline's ranking weights.
export const CATEGORY_ALIASES: Record<string, string[]> = {
  ringfort: ["rath", "cashel"],
  field_system: ["lazy_beds"],
  vegetation_mark: ["parchmark", "cropmark"],
};
