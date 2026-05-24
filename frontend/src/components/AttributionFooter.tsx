import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";

export function AttributionFooter() {
  const a = useQuery({ queryKey: ["attribution"], queryFn: api.attribution });
  const text = (a.data?.sources ?? [])
    .map((s) => s.attribution)
    .join(" · ");

  return (
    <footer className="col-span-2 row-start-3 row-end-4 border-t border-slate-700 bg-slate-900 text-[11px] text-slate-500 flex items-center px-4 truncate">
      {text || "Attribution loads when API is reachable."}
    </footer>
  );
}
