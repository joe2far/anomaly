import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../lib/api";
import { GoogleMapsLink } from "./GoogleMapsLink";

interface Props {
  runId: string | null;
  selectedFindingId: string | null;
  onSelect: (id: string) => void;
}

const VERDICTS = ["interesting", "noise", "maybe"] as const;

export function FindingsTab({ runId, selectedFindingId, onSelect }: Props) {
  const qc = useQueryClient();
  const [filter, setFilter] = useState<"all" | "novel" | "matched">("all");
  const [onlyUnreviewed, setOnlyUnreviewed] = useState(false);

  const findings = useQuery({
    queryKey: ["findings", runId, filter, onlyUnreviewed],
    enabled: !!runId,
    queryFn: () => {
      const params: Record<string, string> = {};
      if (filter === "novel") params.smr_match = "novel";
      if (filter === "matched") params.smr_match = "matched";
      if (onlyUnreviewed) params.only_unreviewed = "true";
      return api.listFindings(runId!, params);
    },
    refetchInterval: 4000,
  });

  const feedback = useMutation({
    mutationFn: ({ id, v }: { id: string; v: "interesting" | "noise" | "maybe" }) =>
      api.postFeedback(id, v),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["findings"] }),
  });

  const selected = (findings.data ?? []).find((f) => f.id === selectedFindingId);

  if (!runId) {
    return <div className="p-4 text-xs text-slate-500">Select a run first.</div>;
  }

  return (
    <div className="flex flex-col h-full">
      <div className="p-3 border-b border-slate-700 space-y-2">
        <div className="flex items-center gap-2 text-xs">
          {(["all", "novel", "matched"] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-2 py-1 rounded ${
                filter === f
                  ? "bg-cyan-700 text-white"
                  : "bg-slate-800 text-slate-300 hover:bg-slate-700"
              }`}
            >
              {f === "novel" ? "novel (no SMR)" : f === "matched" ? "matched SMR" : "all"}
            </button>
          ))}
          <label className="flex items-center gap-1 ml-auto text-slate-300">
            <input
              type="checkbox"
              checked={onlyUnreviewed}
              onChange={(e) => setOnlyUnreviewed(e.target.checked)}
            />
            unreviewed only
          </label>
        </div>
        <div className="text-xs text-slate-500">
          {findings.data?.length ?? 0} findings · ranked by score
        </div>
      </div>

      <div className="flex-1 overflow-auto">
        {(findings.data ?? []).map((f) => {
          const isSelected = f.id === selectedFindingId;
          return (
            <button
              key={f.id}
              onClick={() => onSelect(f.id)}
              className={`block w-full text-left px-3 py-2 border-b border-slate-800 ${
                isSelected ? "bg-slate-800" : "hover:bg-slate-800/40"
              }`}
            >
              <div className="flex items-center justify-between text-sm">
                <span className="font-medium">{prettyCategory(f.category)}</span>
                <span className="text-cyan-300 font-mono text-xs">{f.score.toFixed(3)}</span>
              </div>
              <div className="text-xs text-slate-400 line-clamp-2">{f.description}</div>
              <div className="flex items-center gap-2 mt-1 text-[10px] text-slate-500">
                <span>conf {f.confidence.toFixed(2)}</span>
                {f.smr_match_classid ? (
                  <span className="text-amber-300">SMR {f.smr_match_classid} · {f.smr_match_distance_m}m</span>
                ) : (
                  <span className="text-emerald-300">novel</span>
                )}
                {f.reviewed && <span className="text-slate-400">reviewed</span>}
              </div>
            </button>
          );
        })}
      </div>

      {selected && (
        <div className="border-t border-slate-700 p-3 bg-slate-950 max-h-[55%] overflow-auto">
          <div className="flex items-center justify-between mb-2">
            <div className="font-medium text-sm">{prettyCategory(selected.category)}</div>
            <div className="text-xs font-mono text-cyan-300">score {selected.score.toFixed(3)}</div>
          </div>
          <p className="text-xs text-slate-300">{selected.description}</p>
          {selected.reasoning && (
            <details className="mt-2 text-xs text-slate-400">
              <summary className="cursor-pointer">reasoning</summary>
              <p className="mt-1 whitespace-pre-wrap">{selected.reasoning}</p>
            </details>
          )}
          <div className="mt-2 text-[11px] text-slate-500">
            <div>
              centroid (lat, lon):{" "}
              <GoogleMapsLink lat={selected.centroid_lat} lon={selected.centroid_lng} />
            </div>
            <div>best evidence: {selected.best_evidence}</div>
            {selected.smr_match_classid && (
              <div className="text-amber-300">
                near SMR {selected.smr_match_classid} ({selected.smr_match_classification}) ·{" "}
                {selected.smr_match_distance_m} m
              </div>
            )}
          </div>
          <div className="flex gap-2 mt-3">
            {VERDICTS.map((v) => (
              <button
                key={v}
                onClick={() => feedback.mutate({ id: selected.id, v })}
                className="text-xs px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700"
              >
                {v === "interesting" ? "👍" : v === "noise" ? "👎" : "🤔"} {v}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function prettyCategory(c: string): string {
  return c.replaceAll("_", " ");
}
