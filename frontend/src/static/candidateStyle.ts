// Candidate marker styling by confidence. Low-confidence candidates (for example
// the faint hollows and traces restored at 0.10-0.20 in the inclusive review)
// are drawn smaller and fainter, so the stronger candidates stand out, while
// every point stays visible and clickable.

const conf = ["coalesce", ["get", "confidence"], 0.5];

/** Multiplier on the zoom-based radius: 0.6 at confidence <= 0.10, 1.0 at >= 0.40. */
export const CONFIDENCE_RADIUS_FACTOR = ["interpolate", ["linear"], conf, 0.1, 0.6, 0.4, 1.0];

/** Fill and stroke opacity: 0.45 at confidence <= 0.10, 0.95 at >= 0.40. */
export const CONFIDENCE_OPACITY = ["interpolate", ["linear"], conf, 0.1, 0.45, 0.4, 0.95];

export function candidateRadius(stops: [number, number][]): unknown[] {
  // MapLibre only allows ["zoom"] as the input to a top-level interpolate/step.
  const zoom: unknown[] = ["interpolate", ["linear"], ["zoom"]];
  for (const [z, r] of stops) zoom.push(z, ["*", r, CONFIDENCE_RADIUS_FACTOR]);
  return zoom;
}
