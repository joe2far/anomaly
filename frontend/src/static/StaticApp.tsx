import type { ReactNode } from "react";
import { useEffect, useMemo, useRef, useState } from "react";
import { GoogleMapsLink } from "../components/GoogleMapsLink";
import { About } from "./About";
import { categoryColour, categoryLabel } from "./categories";
import type { Candidate, SiteData } from "./data";
import { loadSiteData } from "./data";
import { FirstVisitDisclaimer, SHORT_DISCLAIMER } from "./Disclaimer";
import { StaticMap } from "./StaticMap";

type SmrFilter = "all" | "matched" | "new";

// Hash routes (GitHub Pages has no SPA fallback): #/ map, #/about, #/c/<candidate id>
function useHashRoute(): string {
  const [hash, setHash] = useState(() => window.location.hash);
  useEffect(() => {
    const on = () => setHash(window.location.hash);
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return hash.replace(/^#/, "") || "/";
}

const ABOUT_HREF = "#/about";
const MAP_HREF = "#/";

const fmt = (v: number, d = 1) => v.toLocaleString("en-IE", { maximumFractionDigits: d, minimumFractionDigits: d });

export function StaticApp() {
  const route = useHashRoute();
  const [data, setData] = useState<SiteData | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [hiddenCats, setHiddenCats] = useState<Set<string>>(new Set());
  const [minConf, setMinConf] = useState(0);
  const [smrFilter, setSmrFilter] = useState<SmrFilter>("all");
  const [batchFilter, setBatchFilter] = useState("all");
  const [showAnalysed, setShowAnalysed] = useState(true);
  const [showQueue, setShowQueue] = useState(true);

  useEffect(() => {
    loadSiteData().then(setData, (e: Error) => setLoadError(e.message));
  }, []);

  const selectedId = route.startsWith("/c/") ? decodeURIComponent(route.slice(3)) : null;
  const select = (id: string | null) => {
    window.location.hash = id ? `#/c/${encodeURIComponent(id)}` : MAP_HREF;
  };

  const all = data?.candidates ?? [];
  const categories = useMemo(() => {
    const counts = new Map<string, number>();
    for (const c of all) counts.set(c.props.category, (counts.get(c.props.category) ?? 0) + 1);
    return [...counts.entries()].sort((a, b) => b[1] - a[1]);
  }, [all]);
  const categoryNames = useMemo(() => categories.map(([c]) => c), [categories]);

  const filtered = useMemo(
    () =>
      all.filter(
        (c) =>
          !hiddenCats.has(c.props.category) &&
          c.props.confidence >= minConf - 1e-9 &&
          (smrFilter === "all" || (smrFilter === "matched") === c.props.smr_matched) &&
          (batchFilter === "all" || c.batch.id === batchFilter),
      ),
    [all, hiddenCats, minConf, smrFilter, batchFilter],
  );
  const listed = useMemo(
    () => [...filtered].sort((a, b) => (b.props.score ?? 0) - (a.props.score ?? 0)),
    [filtered],
  );
  const selected = all.find((c) => c.id === selectedId) ?? null;

  // The detail panel renders at the top of the scrollable sidebar. When a candidate
  // is selected (from the list lower down, from the map, or via a #/c/<id> link once
  // data has loaded), scroll the sidebar to the top so the detail is visible;
  // otherwise on mobile it sits off-screen above the list. Keyed on the resolved
  // candidate id so it also fires when a deep-linked candidate first appears.
  const asideRef = useRef<HTMLElement>(null);
  const shownId = selected?.id ?? null;
  useEffect(() => {
    if (shownId) asideRef.current?.scrollTo({ top: 0 });
  }, [shownId]);
  const nMatched = all.filter((c) => c.props.smr_matched).length;

  const isAbout = route === "/about";

  return (
    <div className="grid h-screen w-screen grid-rows-[48px_1fr_auto]">
      <header className="flex items-center justify-between border-b border-slate-700 bg-slate-900 px-4">
        <div className="flex items-center gap-3">
          <div className="h-6 w-6 rounded-md bg-cyan-400" />
          <a href={MAP_HREF} className="font-semibold">
            Anomaly · Ireland
          </a>
          <span className="hidden text-xs text-slate-400 sm:inline">
            AI-flagged landscape candidates from open LiDAR — unverified
          </span>
        </div>
        <nav className="flex gap-4 text-sm">
          <a href={MAP_HREF} className={!isAbout ? "text-cyan-300" : "text-slate-300 hover:text-white"}>
            Map
          </a>
          <a href={ABOUT_HREF} className={isAbout ? "text-cyan-300" : "text-slate-300 hover:text-white"}>
            About &amp; disclaimer
          </a>
        </nav>
      </header>

      {isAbout ? (
        <main className="min-h-0">
          <About manifest={data?.manifest ?? null} mapHref={MAP_HREF} />
        </main>
      ) : (
        // Mobile: map on top (55%), scrollable filters/list below (45%). Desktop: map | sidebar.
        <main className="grid min-h-0 grid-cols-1 grid-rows-[minmax(0,55fr)_minmax(0,45fr)] md:grid-cols-[1fr_380px] md:grid-rows-1">
          <div className="relative min-h-0">
            <StaticMap
              candidates={filtered}
              categories={categoryNames}
              batches={data?.manifest.batches ?? []}
              queue={data?.queue ?? []}
              showAnalysed={showAnalysed}
              showQueue={showQueue}
              selectedId={selectedId}
              onSelect={select}
            />
            <div className="pointer-events-none absolute left-1/2 top-3 -translate-x-1/2 rounded-md border border-amber-500/70 bg-slate-900/90 px-3 py-1.5 text-center text-[11px] text-amber-200">
              Unverified AI candidates, not confirmed monuments.{" "}
              <a href={ABOUT_HREF} className="pointer-events-auto underline">
                Read before visiting any site
              </a>
            </div>
          </div>

          <aside ref={asideRef} className="flex min-h-0 flex-col overflow-auto border-t border-slate-700 md:border-l md:border-t-0 bg-slate-900 text-sm">
            {loadError && <div className="m-3 rounded bg-red-900/50 p-2 text-red-200">Could not load data: {loadError}</div>}
            {data?.errors.map((e) => (
              <div key={e} className="m-3 rounded bg-amber-900/40 p-2 text-amber-200">
                {e}
              </div>
            ))}
            {!data && !loadError && <div className="p-3 text-slate-400">Loading…</div>}

            {selected && <Detail c={selected} onClose={() => select(null)} />}

            {data && (
              <>
                <section className="border-b border-slate-800 p-3">
                  <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">Filters</h2>
                  <div className="mb-3">
                    <div className="mb-1 text-xs text-slate-400">Category</div>
                    <div className="grid grid-cols-2 gap-x-2 gap-y-1">
                      {categories.map(([cat, n]) => (
                        <label key={cat} className="flex cursor-pointer items-center gap-2 text-xs">
                          <input
                            type="checkbox"
                            checked={!hiddenCats.has(cat)}
                            onChange={() => {
                              const next = new Set(hiddenCats);
                              if (next.has(cat)) next.delete(cat);
                              else next.add(cat);
                              setHiddenCats(next);
                            }}
                          />
                          <span className="inline-block h-3 w-3 rounded-full" style={{ background: categoryColour(cat) }} />
                          <span>
                            {categoryLabel(cat)} <span className="text-slate-500">({n})</span>
                          </span>
                        </label>
                      ))}
                    </div>
                    <div className="mt-1 flex gap-3 text-[11px]">
                      <button type="button" className="text-cyan-300" onClick={() => setHiddenCats(new Set())}>
                        all
                      </button>
                      <button type="button" className="text-cyan-300" onClick={() => setHiddenCats(new Set(categoryNames))}>
                        none
                      </button>
                    </div>
                  </div>
                  <label className="mb-3 block">
                    <div className="mb-1 flex justify-between text-xs text-slate-400">
                      <span>Minimum confidence</span>
                      <span className="text-slate-200">{minConf.toFixed(2)}</span>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={1}
                      step={0.05}
                      value={minConf}
                      onChange={(e) => setMinConf(Number(e.target.value))}
                      className="w-full"
                    />
                  </label>
                  <div className="mb-3">
                    <div className="mb-1 text-xs text-slate-400">Recorded monument nearby (SMR, ≤60 m)</div>
                    <div className="flex flex-wrap gap-1">
                      {(
                        [
                          ["all", `All (${all.length})`],
                          ["matched", `Near SMR record (${nMatched})`],
                          ["new", `New / unrecorded (${all.length - nMatched})`],
                        ] as [SmrFilter, string][]
                      ).map(([k, label]) => (
                        <button
                          key={k}
                          type="button"
                          onClick={() => setSmrFilter(k)}
                          className={`rounded border px-2 py-1 text-xs ${
                            smrFilter === k ? "border-cyan-400 bg-slate-800 text-cyan-200" : "border-slate-700 text-slate-300"
                          }`}
                        >
                          {label}
                        </button>
                      ))}
                    </div>
                  </div>
                  {data.manifest.batches.length > 1 && (
                    <label className="block text-xs">
                      <span className="mb-1 block text-slate-400">Batch</span>
                      <select
                        value={batchFilter}
                        onChange={(e) => setBatchFilter(e.target.value)}
                        className="w-full rounded border border-slate-700 bg-slate-800 p-1"
                      >
                        <option value="all">All batches</option>
                        {data.manifest.batches.map((b) => (
                          <option key={b.id} value={b.id}>
                            {b.area_name} ({b.analysis_date})
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                  <div className="mt-2 text-xs text-slate-400">
                    Showing {filtered.length} of {all.length} candidates
                  </div>
                </section>

                <section className="border-b border-slate-800 p-3">
                  <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">Layers &amp; legend</h2>
                  <label className="flex items-center gap-2 text-xs">
                    <input type="checkbox" checked={showAnalysed} onChange={(e) => setShowAnalysed(e.target.checked)} />
                    <span className="inline-block h-3 w-4 border-2 border-green-600 bg-green-500/20" />
                    Analysed 1 km cells ({new Set(data.manifest.batches.flatMap((b) => b.cells)).size})
                  </label>
                  <label className="mt-1 flex items-center gap-2 text-xs">
                    <input type="checkbox" checked={showQueue} onChange={(e) => setShowQueue(e.target.checked)} />
                    <span className="inline-block h-3 w-4 border-2 border-dashed border-amber-500" />
                    Queued, not yet analysed ({data.queue.filter((q) => q.status !== "analysed").length})
                  </label>
                  <div className="mt-2 flex items-center gap-2 text-xs">
                    <span className="inline-block h-3 w-3 rounded-full border-[3px] border-white bg-slate-500" />
                    Within 60 m of a recorded SMR monument
                  </div>
                  <div className="mt-1 flex items-center gap-2 text-xs">
                    <span className="inline-block h-3 w-3 rounded-full border border-slate-950 bg-slate-500 ring-1 ring-slate-600" />
                    New: no SMR record within 60 m
                  </div>
                  <div className="mt-1 text-[11px] text-slate-500">Fill colour = category (see filters).</div>
                </section>

                <section className="p-3">
                  <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">Candidates</h2>
                  <ul className="space-y-1">
                    {listed.map((c) => (
                      <li key={c.id}>
                        <button
                          type="button"
                          onClick={() => select(c.id)}
                          className={`flex w-full items-start gap-2 rounded px-2 py-1 text-left hover:bg-slate-800 ${
                            c.id === selectedId ? "bg-slate-800" : ""
                          }`}
                        >
                          <span
                            className={`mt-1 inline-block h-3 w-3 flex-none rounded-full ${c.props.smr_matched ? "border-2 border-white" : ""}`}
                            style={{ background: categoryColour(c.props.category) }}
                          />
                          <span className="min-w-0">
                            <span className="text-xs text-slate-200">
                              {categoryLabel(c.props.category)} · conf {c.props.confidence.toFixed(2)}
                            </span>
                            <span className="block truncate text-[11px] text-slate-500">{c.props.description}</span>
                          </span>
                        </button>
                      </li>
                    ))}
                  </ul>
                </section>
              </>
            )}
          </aside>
        </main>
      )}

      <footer className="border-t border-slate-700 bg-slate-900 px-4 py-1.5 text-[11px] text-slate-400">
        <span className="text-amber-300">{SHORT_DISCLAIMER}</span>{" "}
        <a href={ABOUT_HREF} className="text-cyan-300 underline">
          About &amp; disclaimer
        </a>
        <span className="block text-slate-500 sm:inline sm:pl-2">
          LiDAR: Geological Survey Ireland (CC BY 4.0) · SMR: © National Monuments Service, Government of Ireland
          (CC BY 4.0) · © OpenStreetMap contributors · MapLibre GL JS
        </span>
      </footer>

      <FirstVisitDisclaimer aboutHref={ABOUT_HREF} />
    </div>
  );
}

function Row({ k, children }: { k: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[110px_1fr] gap-2 py-0.5">
      <dt className="text-slate-400">{k}</dt>
      <dd className="min-w-0 break-words text-slate-200">{children}</dd>
    </div>
  );
}

function Detail({ c, onClose }: { c: Candidate; onClose: () => void }) {
  const p = c.props;
  return (
    <section className="border-b border-slate-700 bg-slate-950/60 p-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <span className="inline-block h-3 w-3 rounded-full" style={{ background: categoryColour(p.category) }} />
            <h2 className="font-semibold">{categoryLabel(p.category)}</h2>
          </div>
          <div className="text-[11px] text-slate-500">{p.id}</div>
        </div>
        <button type="button" onClick={onClose} className="text-slate-400 hover:text-white" aria-label="Close details">
          ✕
        </button>
      </div>
      <p className="mt-2 rounded border border-amber-600/60 bg-amber-500/10 px-2 py-1 text-[11px] text-amber-200">
        Unverified machine-generated candidate, not a confirmed monument. Do not enter land without permission;
        never dig or metal-detect.
      </p>
      <dl className="mt-2 text-xs">
        <Row k="Confidence">
          {p.confidence.toFixed(2)}
          {p.score != null && <span className="text-slate-500"> · score {p.score.toFixed(3)}</span>}
        </Row>
        <Row k="Description">{p.description}</Row>
        <Row k="Rationale">{p.rationale || "—"}</Row>
        <Row k="ITM (EPSG:2157)">
          {fmt(p.itm_e)} E, {fmt(p.itm_n)} N
        </Row>
        <Row k="Lat / lon (WGS84)">
          <GoogleMapsLink lat={c.lat} lon={c.lng} />
        </Row>
        <Row k="Nearest SMR">
          {p.nearest_smr ? (
            <>
              {p.nearest_smr.smrs} · {p.nearest_smr.monument_class} · {fmt(p.nearest_smr.distance_m)} m
            </>
          ) : (
            "None within 60 m (not in the SMR)"
          )}
        </Row>
        <Row k="Batch">
          {c.batch.area_name}
          <div className="text-slate-500">{c.batch.id}</div>
        </Row>
        <Row k="Contributor">{c.batch.contributor}</Row>
        <Row k="Analysed">
          {c.batch.analysis_date} · {c.batch.analyser}
          {c.batch.model ? ` (${c.batch.model})` : ""}
        </Row>
        <Row k="Tile">{p.tile_stack_id}</Row>
      </dl>
    </section>
  );
}
