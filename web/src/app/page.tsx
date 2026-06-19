"use client";
import { useState, useEffect, useMemo } from "react";
import dynamic from "next/dynamic";
import { Search, SlidersHorizontal, X } from "lucide-react";
import type { Article, GraphData, ClusterMeta } from "@/lib/types";
import ArticlePanel from "@/components/ArticlePanel";
import { TimelineChart, KeywordsChart, AuthorsChart } from "@/components/Charts";
import GeoMap from "@/components/GeoMap";

const ArticleGraph = dynamic(() => import("@/components/ArticleGraph"), { ssr: false });

const TABS = ["🕸️ Grafo", "🌍 Geografia", "👥 Autores", "📅 Timeline", "🏷️ Temas", "📋 Tabela"] as const;
type Tab = (typeof TABS)[number];

export default function Home() {
  const [data, setData] = useState<GraphData | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>("🕸️ Grafo");
  const [search, setSearch] = useState("");
  const [yearRange, setYearRange] = useState<[number, number]>([2017, 2026]);
  const [selectedSources, setSelectedSources] = useState<string[]>([]);
  const [threshold, setThreshold] = useState(0.18);
  const [selectedArticle, setSelectedArticle] = useState<Article | null>(null);
  const [showFilters, setShowFilters] = useState(false);
  const [sortBy, setSortBy] = useState<"year" | "citations">("citations");

  useEffect(() => {
    fetch("/data/graph_data.json")
      .then((r) => r.json())
      .then((d: GraphData) => {
        setData(d);
        const sources = [...new Set(d.nodes.map((n) => n.source))];
        setSelectedSources(sources);
      });
  }, []);

  const filtered = useMemo(() => {
    if (!data) return [];
    return data.nodes.filter((a) => {
      const matchYear = a.year >= yearRange[0] && a.year <= yearRange[1];
      const matchSource = selectedSources.includes(a.source);
      const matchSearch = !search || a.title.toLowerCase().includes(search.toLowerCase()) || a.abstract.toLowerCase().includes(search.toLowerCase());
      return matchYear && matchSource && matchSearch;
    });
  }, [data, yearRange, selectedSources, search]);

  const filteredLinks = useMemo(() => {
    if (!data) return [];
    const ids = new Set(filtered.map((a) => a.id));
    return data.links.filter((l) => ids.has(l.source as number) && ids.has(l.target as number));
  }, [data, filtered]);

  const sources = useMemo(() => (data ? [...new Set(data.nodes.map((n) => n.source))] : []), [data]);

  if (!data) {
    return (
      <div className="flex items-center justify-center h-screen bg-bg text-slate-400">
        <div className="text-center space-y-3">
          <div className="w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-sm">Carregando dados…</p>
        </div>
      </div>
    );
  }

  const totalCitations = filtered.reduce((s, a) => s + a.citations, 0);
  const countries = new Set(filtered.flatMap((a) => a.countries.map((c) => c.iso)));

  return (
    <div className="min-h-screen bg-bg flex flex-col">
      {/* Header */}
      <header className="border-b border-border bg-surface/80 backdrop-blur-sm sticky top-0 z-30">
        <div className="max-w-screen-xl mx-auto px-6 py-3 flex items-center justify-between gap-4">
          <div>
            <h1 className="text-base font-bold text-slate-100">RSL — IA em Saúde Materna</h1>
            <p className="text-xs text-muted hidden sm:block">Revisão sistemática da literatura</p>
          </div>

          <div className="flex items-center gap-2 flex-1 max-w-sm">
            <div className="relative flex-1">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
              <input
                className="w-full bg-bg border border-border rounded-lg pl-8 pr-3 py-1.5 text-sm text-slate-200 placeholder-muted focus:outline-none focus:border-blue-600"
                placeholder="Buscar artigo…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              {search && (
                <button onClick={() => setSearch("")} className="absolute right-2 top-1/2 -translate-y-1/2 text-muted hover:text-slate-300">
                  <X size={12} />
                </button>
              )}
            </div>
            <button
              onClick={() => setShowFilters(!showFilters)}
              className={`p-1.5 rounded-lg border transition-colors ${showFilters ? "border-blue-600 text-blue-400 bg-blue-950/50" : "border-border text-muted hover:text-slate-300"}`}
            >
              <SlidersHorizontal size={15} />
            </button>
          </div>

          <div className="flex items-center gap-4 text-center">
            {[
              { label: "Artigos", value: filtered.length },
              { label: "Países", value: countries.size },
              { label: "Citações", value: totalCitations },
            ].map(({ label, value }) => (
              <div key={label} className="hidden sm:block">
                <p className="text-lg font-bold text-slate-100">{value}</p>
                <p className="text-xs text-muted">{label}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Filter bar */}
        {showFilters && (
          <div className="border-t border-border px-6 py-3 flex flex-wrap items-center gap-6 bg-surface/60">
            <div className="flex items-center gap-2">
              <span className="text-xs text-muted whitespace-nowrap">Ano: {yearRange[0]}–{yearRange[1]}</span>
              <input type="range" min={2017} max={2026} value={yearRange[0]} onChange={(e) => setYearRange([Number(e.target.value), yearRange[1]])} className="w-20 accent-blue-500" />
              <input type="range" min={2017} max={2026} value={yearRange[1]} onChange={(e) => setYearRange([yearRange[0], Number(e.target.value)])} className="w-20 accent-blue-500" />
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-muted">Base:</span>
              {sources.map((src) => (
                <button
                  key={src}
                  onClick={() => setSelectedSources((prev) => prev.includes(src) ? prev.filter((s) => s !== src) : [...prev, src])}
                  className={`px-2 py-0.5 rounded text-xs border transition-colors ${selectedSources.includes(src) ? "border-blue-600 bg-blue-950/50 text-blue-300" : "border-border text-muted"}`}
                >
                  {src}
                </button>
              ))}
            </div>
            {activeTab === "🕸️ Grafo" && (
              <div className="flex items-center gap-2">
                <span className="text-xs text-muted whitespace-nowrap">Similaridade ≥ {threshold.toFixed(2)}</span>
                <input type="range" min={0.05} max={0.45} step={0.01} value={threshold} onChange={(e) => setThreshold(Number(e.target.value))} className="w-28 accent-blue-500" />
              </div>
            )}
          </div>
        )}

        {/* Tabs */}
        <div className="flex gap-0 border-t border-border overflow-x-auto">
          {TABS.map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-5 py-2.5 text-sm whitespace-nowrap transition-colors border-b-2 ${activeTab === tab ? "border-blue-500 text-blue-400 bg-blue-950/20" : "border-transparent text-muted hover:text-slate-300 hover:bg-white/5"}`}
            >
              {tab}
            </button>
          ))}
        </div>
      </header>

      {/* Content */}
      <main className="flex-1 max-w-screen-xl mx-auto w-full px-6 py-6">

        {activeTab === "🕸️ Grafo" && (
          <div className="space-y-4">
            <div className="rounded-xl border border-border overflow-hidden" style={{ height: "calc(100vh - 280px)", minHeight: 500 }}>
              <ArticleGraph
                nodes={filtered}
                links={filteredLinks}
                threshold={threshold}
                onSelect={setSelectedArticle}
                selected={selectedArticle}
              />
            </div>
            <div className="flex flex-wrap gap-2">
              {data.clusters.map((c) => (
                <span key={c.id} className="flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium border" style={{ background: c.color + "18", color: c.color, borderColor: c.color + "40" }}>
                  ● {c.label} ({filtered.filter((a) => a.cluster === c.id).length})
                </span>
              ))}
            </div>
            <p className="text-xs text-muted">💡 Clique num nó para ver detalhes · arraste para mover · scroll para zoom · nós maiores = mais recentes e mais citados</p>
          </div>
        )}

        {activeTab === "🌍 Geografia" && <GeoMap articles={filtered} />}

        {activeTab === "👥 Autores" && <AuthorsChart articles={filtered} />}

        {activeTab === "📅 Timeline" && <TimelineChart articles={filtered} />}

        {activeTab === "🏷️ Temas" && <KeywordsChart articles={filtered} clusters={data.clusters} />}

        {activeTab === "📋 Tabela" && (
          <div className="bg-surface rounded-xl border border-border overflow-hidden">
            <div className="p-4 border-b border-border flex items-center justify-between">
              <span className="text-sm text-muted">{filtered.length} artigos</span>
              <select
                className="bg-bg border border-border rounded px-2 py-1 text-xs text-slate-300"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as any)}
              >
                <option value="citations">Ordenar por citações</option>
                <option value="year">Ordenar por ano</option>
              </select>
            </div>
            <div className="overflow-auto" style={{ maxHeight: "calc(100vh - 320px)" }}>
              <table className="w-full text-sm">
                <thead className="sticky top-0 bg-surface border-b border-border">
                  <tr>
                    {["Título", "Autores", "Revista", "Ano", "Base", "Países", "Citações"].map((h) => (
                      <th key={h} className="text-left px-4 py-3 text-xs font-semibold text-muted whitespace-nowrap">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {[...filtered]
                    .sort((a, b) => sortBy === "citations" ? b.citations - a.citations : b.year - a.year)
                    .map((a) => (
                      <tr
                        key={a.id}
                        onClick={() => setSelectedArticle(a)}
                        className="hover:bg-white/5 cursor-pointer transition-colors"
                      >
                        <td className="px-4 py-3 max-w-xs">
                          <p className="text-slate-200 text-xs leading-snug line-clamp-2">{a.title}</p>
                          {a.doi && (
                            <a href={a.doi} target="_blank" rel="noopener noreferrer" onClick={(e) => e.stopPropagation()} className="text-blue-400 text-xs hover:underline">↗ DOI</a>
                          )}
                        </td>
                        <td className="px-4 py-3 text-xs text-muted max-w-[180px] truncate">{a.author.split(" and ")[0]}{a.authors.length > 1 ? ` +${a.authors.length - 1}` : ""}</td>
                        <td className="px-4 py-3 text-xs text-muted max-w-[160px] truncate">{a.journal}</td>
                        <td className="px-4 py-3 text-xs text-slate-300 whitespace-nowrap">{a.year}</td>
                        <td className="px-4 py-3 text-xs text-muted whitespace-nowrap">{a.source}</td>
                        <td className="px-4 py-3 text-xs text-muted">{a.countries.map((c) => c.name).slice(0, 2).join(", ")}</td>
                        <td className="px-4 py-3 text-xs text-amber-400 font-mono text-right">{a.citations}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </main>

      {/* Article detail panel */}
      <ArticlePanel article={selectedArticle} onClose={() => setSelectedArticle(null)} />
    </div>
  );
}
