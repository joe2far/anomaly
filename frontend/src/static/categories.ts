// Category colours, shared by the map layer and the legend. Colours for the
// original categories match the local app's Map.tsx.

export const CATEGORY_COLOURS: Record<string, string> = {
  ringfort: "#d97706",
  enclosure: "#facc15",
  barrow: "#be185d",
  earthwork: "#7c3aed",
  fulacht_fiadh: "#0891b2",
  souterrain: "#0d9488",
  mound: "#f472b6",
  field_system: "#84cc16",
  ground_impression: "#60a5fa",
  geometric_anomaly: "#22d3ee",
  structure: "#a3a3a3",
  dumping: "#65a30d",
  geological: "#9a3412",
  other: "#dc2626",
};

export const FALLBACK_COLOUR = "#dc2626";

export function categoryColour(category: string): string {
  return CATEGORY_COLOURS[category] ?? FALLBACK_COLOUR;
}

export function categoryLabel(category: string): string {
  const s = category.replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

// MapLibre "match" expression over the category property.
export function categoryColourExpression(categories: string[]): any {
  const pairs = categories.flatMap((c) => [c, categoryColour(c)]);
  return pairs.length ? ["match", ["get", "category"], ...pairs, FALLBACK_COLOUR] : FALLBACK_COLOUR;
}
