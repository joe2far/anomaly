import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";

export function SettingsTab() {
  const s = useQuery({ queryKey: ["settings"], queryFn: api.settings });
  const a = useQuery({ queryKey: ["attribution"], queryFn: api.attribution });

  return (
    <div className="p-4 space-y-4 text-sm">
      <div>
        <h2 className="text-sm font-semibold text-slate-200 mb-2">Runtime</h2>
        <pre className="text-xs bg-slate-800 p-2 rounded text-slate-300 overflow-auto">
{JSON.stringify(s.data ?? {}, null, 2)}
        </pre>
        <p className="text-[11px] text-slate-500 mt-2">
          Adjust via <code className="bg-slate-800 px-1 rounded">.env</code> with the{" "}
          <code className="bg-slate-800 px-1 rounded">ANOMALY_</code> prefix, then restart the API.
        </p>
      </div>

      <div>
        <h2 className="text-sm font-semibold text-slate-200 mb-2">Data sources</h2>
        <div className="space-y-2">
          {(a.data?.sources ?? []).map((src) => (
            <div key={src.name} className="text-xs bg-slate-800 rounded p-2 border border-slate-700">
              <div className="font-medium text-slate-200">{src.name}</div>
              <div className="text-slate-400">
                {src.data_type} · {src.coverage}
              </div>
              <div className="text-slate-500 mt-1">{src.attribution}</div>
              <a className="text-cyan-400 hover:underline" href={src.licence_url} target="_blank">
                {src.licence}
              </a>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
