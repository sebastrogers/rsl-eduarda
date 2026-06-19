"use client";
import { ComposableMap, Geographies, Geography, ZoomableGroup } from "react-simple-maps";
import { scaleLinear } from "d3-scale";
import { useMemo } from "react";
import type { Article } from "@/lib/types";

const GEO_URL = "https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json";

const ISO_TO_NUMERIC: Record<string, string> = {
  CN: "156", IN: "356", BD: "050", GB: "826", US: "840", AU: "036", ET: "231",
  PK: "586", CA: "124", IR: "364", TR: "792", KR: "410", SA: "682", ES: "724",
  NO: "578", NG: "566", NL: "528", DK: "208", FI: "246", GH: "288", BR: "076",
  PT: "620", ZA: "710", QA: "634", DE: "276", MX: "484", OM: "512", MK: "807",
  HR: "191", TH: "764", PE: "604", AE: "784", SL: "694", HK: "344", JP: "392",
  BG: "100", GR: "300", BE: "056", RU: "643", CZ: "203", SE: "752",
};

interface Props { articles: Article[] }

export default function GeoMap({ articles }: Props) {
  const countryCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    articles.forEach((a) =>
      a.countries.forEach(({ iso }) => {
        counts[iso] = (counts[iso] || 0) + 1;
      })
    );
    return counts;
  }, [articles]);

  const numericCounts: Record<string, number> = {};
  Object.entries(countryCounts).forEach(([iso, count]) => {
    const num = ISO_TO_NUMERIC[iso];
    if (num) numericCounts[num] = count;
  });

  const maxCount = Math.max(...Object.values(countryCounts), 1);
  const colorScale = scaleLinear<string>()
    .domain([0, 1, maxCount])
    .range(["#1e1e35", "#1d4ed8", "#60a5fa"]);

  const countryRanking = Object.entries(countryCounts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 12);

  return (
    <div className="space-y-6">
      <div className="bg-surface rounded-xl border border-border overflow-hidden">
        <ComposableMap
          projectionConfig={{ scale: 140, center: [15, 10] }}
          style={{ width: "100%", height: "420px" }}
        >
          <ZoomableGroup>
            <Geographies geography={GEO_URL}>
              {({ geographies }: { geographies: any[] }) =>
                geographies.map((geo: any) => {
                  const numId = geo.id;
                  const count = numericCounts[numId] || 0;
                  return (
                    <Geography
                      key={geo.rsmKey}
                      geography={geo}
                      fill={count > 0 ? colorScale(count) : "#1a1a2e"}
                      stroke="#0a0a14"
                      strokeWidth={0.5}
                      style={{
                        default: { outline: "none" },
                        hover: { fill: count > 0 ? "#93c5fd" : "#22223a", outline: "none" },
                      }}
                    />
                  );
                })
              }
            </Geographies>
          </ZoomableGroup>
        </ComposableMap>
        <div className="px-4 pb-3 flex items-center gap-2 text-xs text-muted">
          <span>Menos</span>
          <div className="flex-1 h-2 rounded" style={{ background: "linear-gradient(to right, #1d4ed8, #60a5fa)" }} />
          <span>Mais artigos</span>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-6">
        <div className="bg-surface rounded-xl border border-border p-4">
          <h3 className="text-sm font-semibold text-slate-300 mb-3">Ranking por país</h3>
          <div className="space-y-2">
            {countryRanking.map(([iso, count]) => {
              const name = articles.find(a => a.countries.some(c => c.iso === iso))?.countries.find(c => c.iso === iso)?.name || iso;
              return (
                <div key={iso} className="flex items-center gap-2">
                  <span className="text-xs text-muted w-24 truncate">{name}</span>
                  <div className="flex-1 bg-border rounded-full h-2 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-blue-500"
                      style={{ width: `${(count / maxCount) * 100}%` }}
                    />
                  </div>
                  <span className="text-xs font-mono text-blue-400 w-5 text-right">{count}</span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="bg-surface rounded-xl border border-border p-4">
          <h3 className="text-sm font-semibold text-slate-300 mb-3">Top instituições</h3>
          <div className="space-y-2">
            {(() => {
              const instCounts: Record<string, number> = {};
              articles.forEach((a) => a.institutions.forEach((inst) => {
                if (inst) instCounts[inst] = (instCounts[inst] || 0) + 1;
              }));
              return Object.entries(instCounts)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 10)
                .map(([inst, count]) => (
                  <div key={inst} className="flex items-center gap-2">
                    <span className="text-xs text-muted flex-1 truncate">{inst}</span>
                    <span className="text-xs font-mono text-emerald-400">{count}</span>
                  </div>
                ));
            })()}
          </div>
        </div>
      </div>
    </div>
  );
}
