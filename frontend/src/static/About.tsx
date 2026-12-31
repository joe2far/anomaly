import { useEffect, type ReactNode } from "react";
import { categoryColour, categoryLabel } from "./categories";
import type { Manifest } from "./data";
import { LEGEND, type LegendEntry } from "./legend";
import { dataUrl } from "./data";

const REPO_URL = "https://github.com/joe2far/anomaly";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-6">
      <h2 className="text-lg font-semibold text-slate-100">{title}</h2>
      <div className="mt-2 space-y-2 text-sm leading-relaxed text-slate-300">{children}</div>
    </section>
  );
}

function Marker({ colour, smr = false }: { colour: string; smr?: boolean }) {
  // MapLibre draws the stroke outside the circle: 1.5 px dark, or 3 px white near an SMR record.
  return (
    <span
      aria-hidden="true"
      className="mx-[3px] mt-[3px] inline-block h-3 w-3 flex-none rounded-full"
      style={{ backgroundColor: colour, boxShadow: smr ? "0 0 0 3px #ffffff" : "0 0 0 1.5px #0f172a", opacity: 0.95 }}
    />
  );
}

const A = ({ href, children }: { href: string; children: ReactNode }) => (
  <a href={href} target="_blank" rel="noreferrer" className="text-cyan-300 underline">
    {children}
  </a>
);

export function About({
  manifest,
  mapHref,
  categories = [],
  focusLegend = false,
}: {
  manifest: Manifest | null;
  mapHref: string;
  categories?: string[];
  focusLegend?: boolean;
}) {
  // Any additional category that arrives in published data still gets a row.
  const extra: LegendEntry[] = [...new Set(categories)]
    .filter((c) => !LEGEND.some((entry) => entry.id === c))
    .map((c) => ({
      id: c,
      name: categoryLabel(c),
      explanation: "An additional category used in the published data; select a candidate to read its description.",
    }));
  const legend = [...LEGEND, ...extra];
  useEffect(() => {
    if (focusLegend) document.getElementById("category-legend")?.scrollIntoView({ block: "start" });
  }, [focusLegend]);
  const batches = manifest?.batches ?? [];
  const total = batches.reduce((n, b) => n + b.candidate_count, 0);
  const cells = new Set(batches.flatMap((b) => b.cells)).size;
  return (
    <div className="h-full overflow-auto">
      <article className="mx-auto max-w-3xl px-5 py-6">
        <a href={mapHref} className="text-sm text-cyan-300 underline">
          ← Back to the map
        </a>
        <h1 className="mt-3 text-2xl font-semibold">About Anomaly · Ireland</h1>

        <div
          role="note"
          className="mt-4 rounded-lg border-2 border-amber-500 bg-amber-500/10 p-4 text-sm leading-relaxed text-amber-100"
        >
          <p className="font-semibold text-amber-300">Important: read before using this map</p>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            <li>
              This site is <strong>just an automated AI analysis of publicly available data</strong>: Geological
              Survey Ireland LiDAR and the National Monuments Service Sites and Monuments Record (SMR), both
              open data under CC BY 4.0.
            </li>
            <li>
              It is <strong>not a survey, an excavation or an expert archaeological assessment</strong>, and the
              candidates are <strong>not confirmed findings</strong>.
            </li>
            <li>
              Every candidate is an <strong>unverified, machine-generated feature, not a confirmed
              monument</strong>. Most are expected to be noise: modern farm features, drains, natural ground.
            </li>
            <li>
              <strong>Do not enter, dig or metal-detect at any site.</strong> Interfering with monuments is an
              offence under the National Monuments Acts, and using a detection device to search for
              archaeological objects without a licence is also an offence.
            </li>
            <li>
              Nearly all of these locations are on private land. <strong>You need the landowner's permission
              to enter land.</strong>
            </li>
          </ul>
        </div>

        <Section title="If you think you have found something">
          <p>
            Do not disturb the site or remove anything. Report a possible new monument to the{" "}
            <strong>National Monuments Service</strong> (Department of Housing, Local Government and
            Heritage); contact details and guidance are on <A href="https://www.archaeology.ie">archaeology.ie</A>.
            Archaeological objects that are found must be reported to the{" "}
            <strong>National Museum of Ireland</strong> (<A href="https://www.museum.ie">museum.ie</A>) or a
            Garda station, as the National Monuments Acts require. Check archaeology.ie for the current
            reporting guidance.
          </p>
          <p>
            A candidate on this map is not, by itself, evidence of a monument. Please do not report candidates
            in bulk; they have not been checked by anyone.
          </p>
        </Section>

        <Section title="What this is">
          <p>
            Anomaly runs an AI vision model (Claude, via Claude Code) over LiDAR-derived terrain images
            (multi-azimuth hillshade and a local relief model) of small areas of Ireland and asks it to flag
            anything that might be an earthwork, ringfort, barrow, fulacht fiadh, enclosure or other unusual
            feature. The analysis is done offline by contributors on their own machines; this site is a static
            published map of the results, with no server and no AI running behind it.
          </p>
          <p>
            Areas are analysed in batches of whole 1 km × 1 km grid cells on the Irish Transverse Mercator
            grid (EPSG:2157). {batches.length} batch{batches.length === 1 ? "" : "es"} covering {cells} cell
            {cells === 1 ? "" : "s"} and {total} candidates are published so far.
          </p>
          <p>
            Points are published at the exact location the pipeline computed (the owner's decision, 29 Dec
            2026), including candidates that are not near any recorded monument. Location accuracy is limited
            by the method: each point is the centre of a box the model drew on a ~1 m/pixel image.
          </p>
        </Section>

        <section id="category-legend" aria-labelledby="category-legend-title" className="mt-6">
          <h2 id="category-legend-title" className="text-lg font-semibold text-slate-100">
            Legend: what the categories mean
          </h2>
          <div className="mt-2 space-y-3 text-sm leading-relaxed text-slate-300">
            <p>
              The colour of each dot shows the category the AI suggested. This lists every category it can use,
              including ones with no candidates on the map yet.
            </p>
            <table className="w-full table-fixed border-collapse text-left text-xs sm:text-sm">
              <caption className="sr-only">Map colours and explanations for each candidate category</caption>
              <thead className="text-slate-400">
                <tr>
                  <th scope="col" className="w-[36%] py-2 pr-3 font-medium sm:w-[34%]">Map marker and category</th>
                  <th scope="col" className="py-2 font-medium">What it is and how it appears in LiDAR</th>
                </tr>
              </thead>
              <tbody>
                {legend.map((entry) => (
                  <tr key={entry.id} data-category={entry.id} className="border-t border-slate-800 align-top">
                    <th scope="row" className="py-2 pr-3 font-medium text-slate-100">
                      <span className="flex items-start gap-2.5">
                        <Marker colour={categoryColour(entry.id)} />
                        <span className="min-w-0">{entry.name}</span>
                      </span>
                    </th>
                    <td className="py-2">{entry.explanation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="flex flex-col gap-1 sm:flex-row sm:gap-6">
              <span className="flex items-center gap-2">
                <Marker colour="#64748b" />
                Dark outline: no recorded SMR monument within 60 m
              </span>
              <span className="flex items-center gap-2">
                <Marker colour="#64748b" smr />
                White ring: within 60 m of a recorded SMR monument
              </span>
            </p>
            <p>
              A few older or alternative category names may appear as fallback red dots: rath and cashel
              (ringfort), lazy beds (field system), and cropmark and parchmark (vegetation mark).
            </p>
            <p>
              <strong>Confidence</strong> is the AI's own rating from 0 to 1 of how sure it is about a candidate:
              higher means more certain, but it is not a verified probability, and every candidate still needs checking.
            </p>
          </div>
        </section>

        <Section title="How good is it?">
          <p>
            Each batch is scored against the SMR: the share of recorded monuments inside the batch area that
            have a candidate within 50 m and within 60 m. This measures proximity only: it does not show the
            category was right, nearby records can share one candidate, and it says nothing about how many
            unrecorded candidates are real (that needs expert review).
          </p>
          {batches.length > 0 && (
            <div className="overflow-x-auto">
              <table className="mt-2 w-full text-left text-xs">
                <thead className="text-slate-400">
                  <tr>
                    <th className="py-1 pr-3">Batch</th>
                    <th className="py-1 pr-3">Candidates</th>
                    <th className="py-1 pr-3">SMR records</th>
                    <th className="py-1 pr-3">≤50 m</th>
                    <th className="py-1 pr-3">≤60 m</th>
                  </tr>
                </thead>
                <tbody>
                  {batches.map((b) => (
                    <tr key={b.id} className="border-t border-slate-800">
                      <td className="py-1 pr-3">
                        {b.area_name}
                        <div className="text-slate-500">{b.id}</div>
                      </td>
                      <td className="py-1 pr-3">{b.candidate_count}</td>
                      <td className="py-1 pr-3">{b.smr_recall?.smr_records ?? "n/a"}</td>
                      <td className="py-1 pr-3">
                        {b.smr_recall ? `${b.smr_recall.within_50m} of ${b.smr_recall.smr_records}` : "n/a"}
                      </td>
                      <td className="py-1 pr-3">
                        {b.smr_recall ? `${b.smr_recall.within_60m} of ${b.smr_recall.smr_records}` : "n/a"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Section>

        <Section title="Data and downloads">
          <p>
            All published data is plain files in the repository: the{" "}
            <A href={dataUrl("manifest.json")}>batch manifest</A>, one GeoJSON file per batch, and the{" "}
            <A href={dataUrl("queue.csv")}>queue of grid cells</A>. The data is licensed CC BY 4.0 (
            <A href={dataUrl("LICENSE")}>data licence</A>).
          </p>
          <p>Page visits are counted with Cloudflare Web Analytics, which is cookieless and does not track you across sites.</p>
        </Section>

        <Section title="Contributing">
          <p>
            Anyone can analyse an unanalysed cell on their own Claude plan and open a pull request adding a
            batch. See CONTRIBUTING.md in the <A href={REPO_URL}>repository</A>.
          </p>
        </Section>

        <Section title="Attribution and licences">
          <ul className="list-disc space-y-1 pl-5">
            <li>
              LiDAR: Contains Irish Public Sector Data (Geological Survey Ireland) licensed under a{" "}
              <A href="https://creativecommons.org/licenses/by/4.0/">Creative Commons Attribution 4.0
              International (CC BY 4.0)</A> licence.
            </li>
            <li>
              OPW NASC 2 m LiDAR (Dublin Mountains, including Featherbed, Kilakee, Glenasmole and Lugg): copyright Government of Ireland,
              created for the Office of Public Works, distributed by Geological Survey Ireland, licensed under{" "}
              <A href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</A>.
            </li>
            <li>
              Sites and Monuments Record: © National Monuments Service, Government of Ireland, licensed under
              CC BY 4.0 (<A href="https://data.gov.ie/dataset/national-monuments-service-archaeological-survey-of-ireland">data.gov.ie</A>).
            </li>
            <li>
              Base map: © <A href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</A>{" "}
              (ODbL).
            </li>
            <li>
              Map library: <A href="https://maplibre.org/">MapLibre GL JS</A> (BSD-3-Clause).
            </li>
            <li>
              Anomaly code: MIT licence. Published candidate data: CC BY 4.0. See LICENCES.md in the
              repository.
            </li>
          </ul>
        </Section>
      </article>
    </div>
  );
}
