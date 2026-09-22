import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Map } from "./components/Map";
import { AOIPanel } from "./components/AOIPanel";
import { RunsTab } from "./components/RunsTab";
import { FindingsTab } from "./components/FindingsTab";
import { SettingsTab } from "./components/SettingsTab";
import { AttributionFooter } from "./components/AttributionFooter";
import { api } from "./lib/api";

type Tab = "draw" | "runs" | "findings" | "settings";

export function App() {
  const [tab, setTab] = useState<Tab>("draw");
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [selectedFindingId, setSelectedFindingId] = useState<string | null>(null);
  const [aoiGeoJSON, setAoiGeoJSON] = useState<any | null>(null);
  const [drawMode, setDrawMode] = useState(false);

  const health = useQuery({ queryKey: ["health"], queryFn: api.health });

  return (
    <div className="h-screen w-screen grid grid-cols-[1fr_440px] grid-rows-[48px_1fr_36px]">
      <header className="col-span-2 flex items-center justify-between px-4 border-b border-slate-700 bg-slate-900">
        <div className="flex items-center gap-3">
          <div className="w-6 h-6 rounded-md bg-cyan-400" />
          <span className="font-semibold">Anomaly · Ireland</span>
          <span className="text-xs text-slate-400">
            analyser: <code className="bg-slate-800 px-1 rounded">{health.data?.analyser ?? "…"}</code>
          </span>
        </div>
        <div className="text-xs text-slate-400">
          v0.1 · local · Tailte + GSI + NMS (stub imagery)
        </div>
      </header>

      <main className="row-start-2 row-end-3 col-start-1 col-end-2 relative">
        <Map
          aoiGeoJSON={aoiGeoJSON}
          onAOIDrawn={setAoiGeoJSON}
          drawMode={drawMode}
          onDrawModeChange={setDrawMode}
          selectedRunId={selectedRunId}
          selectedFindingId={selectedFindingId}
          onFindingClick={(id) => {
            setSelectedFindingId(id);
            setTab("findings");
          }}
        />
      </main>

      <aside className="row-start-2 row-end-3 col-start-2 col-end-3 flex flex-col border-l border-slate-700 bg-slate-900 overflow-hidden">
        <nav className="flex border-b border-slate-700 text-sm">
          {(["draw", "runs", "findings", "settings"] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`flex-1 px-3 py-2 capitalize ${
                tab === t ? "bg-slate-800 text-cyan-300" : "text-slate-400 hover:text-slate-200"
              }`}
            >
              {t}
            </button>
          ))}
        </nav>
        <div className="flex-1 overflow-auto">
          {tab === "draw" && (
            <AOIPanel
              aoiGeoJSON={aoiGeoJSON}
              drawMode={drawMode}
              onStartDrawing={() => setDrawMode(true)}
              onSetAOI={setAoiGeoJSON}
              onClear={() => setAoiGeoJSON(null)}
              onCreated={(run) => {
                setSelectedRunId(run.id);
                setTab("runs");
              }}
            />
          )}
          {tab === "runs" && (
            <RunsTab
              selectedRunId={selectedRunId}
              onSelect={setSelectedRunId}
            />
          )}
          {tab === "findings" && (
            <FindingsTab
              runId={selectedRunId}
              selectedFindingId={selectedFindingId}
              onSelect={setSelectedFindingId}
            />
          )}
          {tab === "settings" && <SettingsTab />}
        </div>
      </aside>

      <AttributionFooter />
    </div>
  );
}
