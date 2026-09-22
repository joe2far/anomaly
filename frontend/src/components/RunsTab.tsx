import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/api";

interface Props {
  selectedRunId: string | null;
  onSelect: (id: string) => void;
}

export function RunsTab({ selectedRunId, onSelect }: Props) {
  const qc = useQueryClient();
  const runs = useQuery({
    queryKey: ["runs"],
    queryFn: api.listRuns,
    refetchInterval: 3000,
  });

  const ingest = useMutation({
    mutationFn: (id: string) => api.triggerIngest(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["runs"] });
      qc.invalidateQueries({ queryKey: ["findings"] });
    },
  });

  return (
    <div className="p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-slate-200">Runs</h2>
        <span className="text-xs text-slate-500">{runs.data?.length ?? 0} total</span>
      </div>

      {(runs.data ?? []).map((r) => (
        <button
          key={r.id}
          onClick={() => onSelect(r.id)}
          className={`block w-full text-left p-3 rounded border ${
            selectedRunId === r.id
              ? "border-cyan-500 bg-slate-800"
              : "border-slate-700 hover:border-slate-500"
          }`}
        >
          <div className="flex items-center justify-between mb-1">
            <div className="font-medium text-sm">{r.label}</div>
            <Status status={r.status} />
          </div>
          <div className="text-xs text-slate-400 flex gap-3">
            <span>{r.area_km2.toFixed(2)} km²</span>
            <span>{r.jurisdiction}</span>
            <span>{r.analyser}</span>
          </div>
          <div className="text-xs text-slate-500 mt-1">
            tiles {r.completed_count}/{r.tile_count} · findings {r.finding_count}
          </div>
          {r.status !== "complete" && r.status !== "refused" && (
            <div
              role="button"
              onClick={(e) => {
                e.stopPropagation();
                ingest.mutate(r.id);
              }}
              className="text-xs text-cyan-400 hover:underline mt-2"
            >
              {ingest.isPending && ingest.variables === r.id ? "ingesting…" : "ingest results now"}
            </div>
          )}
        </button>
      ))}
      {!runs.data?.length && <p className="text-xs text-slate-500">No runs yet.</p>}
    </div>
  );
}

function Status({ status }: { status: string }) {
  const colour =
    status === "complete"
      ? "bg-emerald-700"
      : status === "refused" || status === "failed"
      ? "bg-red-700"
      : status === "aggregating"
      ? "bg-amber-700"
      : status === "running"
      ? "bg-cyan-700"
      : "bg-slate-700";
  return <span className={`text-[10px] px-1.5 py-0.5 rounded ${colour}`}>{status}</span>;
}
