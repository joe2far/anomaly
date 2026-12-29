import { useState } from "react";

const STORAGE_KEY = "anomaly.disclaimer.v1";

export const SHORT_DISCLAIMER =
  "Automated AI analysis of open data. Candidates are unverified, machine-generated features, not confirmed monuments. Do not enter land without the landowner's permission, and never dig or metal-detect at any site.";

function wasDismissed(): boolean {
  try {
    return window.localStorage.getItem(STORAGE_KEY) === "dismissed";
  } catch {
    return false;
  }
}

/** Shown prominently on the first visit; dismissal is remembered in localStorage. */
export function FirstVisitDisclaimer({ aboutHref }: { aboutHref: string }) {
  const [open, setOpen] = useState(() => !wasDismissed());
  if (!open) return null;
  const dismiss = () => {
    try {
      window.localStorage.setItem(STORAGE_KEY, "dismissed");
    } catch {
      /* private mode: just close for this page view */
    }
    setOpen(false);
  };
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="disclaimer-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4"
    >
      <div className="max-w-lg rounded-lg border border-amber-500 bg-slate-900 p-5 shadow-2xl">
        <h2 id="disclaimer-title" className="text-lg font-semibold text-amber-300">
          Before you look: these are not confirmed sites
        </h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-200">
          <li>
            This map is an <strong>automated AI analysis of publicly available data</strong> (GSI LiDAR and
            the NMS Sites and Monuments Record). It is not a survey, excavation or expert archaeological
            assessment.
          </li>
          <li>
            Every point is an <strong>unverified, machine-generated candidate</strong>. Most are noise; none is
            a confirmed monument.
          </li>
          <li>
            <strong>Do not enter, dig or metal-detect at any site.</strong> Interfering with monuments is an
            offence under the National Monuments Acts. You need the landowner's permission to enter land.
          </li>
        </ul>
        <div className="mt-4 flex items-center justify-between gap-3">
          <a href={aboutHref} onClick={dismiss} className="text-sm text-cyan-300 underline">
            Read the full About and disclaimer
          </a>
          <button
            type="button"
            onClick={dismiss}
            className="rounded-md bg-amber-500 px-4 py-2 text-sm font-semibold text-slate-900 hover:bg-amber-400"
          >
            I understand
          </button>
        </div>
      </div>
    </div>
  );
}
