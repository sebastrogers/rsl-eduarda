"use client";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  LineChart, Line, CartesianGrid, Legend, Cell,
} from "recharts";
import { useMemo } from "react";
import type { Article, ClusterMeta } from "@/lib/types";

const TOOLTIP_STYLE = {
  backgroundColor: "#12121f",
  border: "1px solid #1e1e35",
  borderRadius: "8px",
  color: "#e2e8f0",
  fontSize: 12,
};

interface TimelineProps { articles: Article[] }

export function TimelineChart({ articles }: TimelineProps) {
  const byYear = useMemo(() => {
    const counts: Record<number, Record<string, number>> = {};
    articles.forEach((a) => {
      if (!counts[a.year]) counts[a.year] = {};
      counts[a.year][a.source] = (counts[a.year][a.source] || 0) + 1;
    });
    const sources = [...new Set(articles.map((a) => a.source))];
    return Object.entries(counts)
      .sort(([a], [b]) => Number(a) - Number(b))
      .map(([year, data]) => ({ year: Number(year), ...data }));
  }, [articles]);

  const sources = [...new Set(articles.map((a) => a.source))];
  const SOURCE_COLORS: Record<string, string> = {
    "Springer Nature": "#3b82f6",
    ScienceDirect: "#22c55e",
    IEEE: "#f59e0b",
    "ACM Digital Library": "#a855f7",
  };

  const cumulative = useMemo(() => {
    let acc = 0;
    return byYear.map((d) => {
      const total = sources.reduce((s, src) => s + ((d as any)[src] || 0), 0);
      acc += total;
      return { year: d.year, total, cumulative: acc };
    });
  }, [byYear, sources]);

  return (
    <div className="space-y-6">
      <div className="bg-surface rounded-xl border border-border p-5">
        <h3 className="text-sm font-semibold text-slate-300 mb-4">Artigos por ano e base</h3>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={byYear} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e1e35" />
            <XAxis dataKey="year" tick={{ fill: "#6b7280", fontSize: 12 }} />
            <YAxis tick={{ fill: "#6b7280", fontSize: 12 }} />
            <Tooltip contentStyle={TOOLTIP_STYLE} />
            <Legend wrapperStyle={{ fontSize: 12, color: "#6b7280" }} />
            {sources.map((src) => (
              <Bar key={src} dataKey={src} stackId="a" fill={SOURCE_COLORS[src] || "#64748b"} radius={[0, 0, 0, 0]} />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-cols-2 gap-6">
        <div className="bg-surface rounded-xl border border-border p-5">
          <h3 className="text-sm font-semibold text-slate-300 mb-4">Crescimento acumulado</h3>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={cumulative}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e1e35" />
              <XAxis dataKey="year" tick={{ fill: "#6b7280", fontSize: 11 }} />
              <YAxis tick={{ fill: "#6b7280", fontSize: 11 }} />
              <Tooltip contentStyle={TOOLTIP_STYLE} />
              <Line type="monotone" dataKey="cumulative" stroke="#3b82f6" strokeWidth={2} dot={{ r: 4, fill: "#3b82f6" }} name="Acumulado" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-surface rounded-xl border border-border p-5">
          <h3 className="text-sm font-semibold text-slate-300 mb-4">Citações por ano</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={(() => {
              const d: Record<number, number> = {};
              articles.forEach((a) => { d[a.year] = (d[a.year] || 0) + a.citations; });
              return Object.entries(d).sort(([a], [b]) => Number(a) - Number(b)).map(([y, c]) => ({ year: Number(y), citations: c }));
            })()}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e1e35" />
              <XAxis dataKey="year" tick={{ fill: "#6b7280", fontSize: 11 }} />
              <YAxis tick={{ fill: "#6b7280", fontSize: 11 }} />
              <Tooltip contentStyle={TOOLTIP_STYLE} />
              <Bar dataKey="citations" name="Citações" radius={[4, 4, 0, 0]}>
                {articles.map((_, i) => <Cell key={i} fill="#ef4444" />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}

interface KeywordsProps { articles: Article[]; clusters: ClusterMeta[] }

export function KeywordsChart({ articles, clusters }: KeywordsProps) {
  const topKeywords = useMemo(() => {
    const counts: Record<string, number> = {};
    articles.forEach((a) => a.keywords.forEach((k) => {
      if (k.length > 3) counts[k] = (counts[k] || 0) + 1;
    }));
    return Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 20)
      .map(([kw, count]) => ({ kw: kw.length > 35 ? kw.slice(0, 35) + "…" : kw, count }));
  }, [articles]);

  const clusterData = clusters.map((c) => ({
    ...c,
    articles: articles.filter((a) => a.cluster === c.id),
  }));

  return (
    <div className="grid grid-cols-2 gap-6">
      <div className="bg-surface rounded-xl border border-border p-5">
        <h3 className="text-sm font-semibold text-slate-300 mb-4">Top 20 keywords</h3>
        <ResponsiveContainer width="100%" height={460}>
          <BarChart data={topKeywords} layout="vertical" margin={{ left: 0, right: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e1e35" horizontal={false} />
            <XAxis type="number" tick={{ fill: "#6b7280", fontSize: 11 }} />
            <YAxis type="category" dataKey="kw" tick={{ fill: "#94a3b8", fontSize: 11 }} width={160} />
            <Tooltip contentStyle={TOOLTIP_STYLE} />
            <Bar dataKey="count" name="Ocorrências" radius={[0, 4, 4, 0]}>
              {topKeywords.map((_, i) => (
                <Cell key={i} fill={`hsl(${210 + i * 5}, 70%, ${60 - i}%)`} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="bg-surface rounded-xl border border-border p-5">
        <h3 className="text-sm font-semibold text-slate-300 mb-4">Artigos por cluster temático</h3>
        <div className="space-y-3 mt-2">
          {clusterData.map((c) => (
            <div key={c.id}>
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-medium" style={{ color: c.color }}>● {c.label}</span>
                <span className="text-xs text-muted">{c.articles.length}</span>
              </div>
              <div className="w-full bg-border rounded-full h-1.5">
                <div className="h-1.5 rounded-full" style={{ width: `${(c.articles.length / articles.length) * 100}%`, background: c.color }} />
              </div>
              <div className="mt-1 space-y-0.5">
                {c.articles.slice(0, 3).map((a) => (
                  <p key={a.id} className="text-xs text-muted truncate pl-2">
                    · {a.title.slice(0, 60)}{a.title.length > 60 ? "…" : ""}
                  </p>
                ))}
                {c.articles.length > 3 && (
                  <p className="text-xs text-muted pl-2">…e mais {c.articles.length - 3}</p>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

interface AuthorsProps { articles: Article[] }

export function AuthorsChart({ articles }: AuthorsProps) {
  const authorData = useMemo(() => {
    const counts: Record<string, number> = {};
    const citations: Record<string, number> = {};
    articles.forEach((a) => {
      a.authors.forEach((auth) => {
        counts[auth] = (counts[auth] || 0) + 1;
        citations[auth] = (citations[auth] || 0) + a.citations;
      });
    });
    return Object.entries(counts)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 15)
      .map(([author, count]) => ({
        author: author.length > 25 ? author.slice(0, 25) + "…" : author,
        articles: count,
        citations: citations[author] || 0,
      }));
  }, [articles]);

  return (
    <div className="grid grid-cols-2 gap-6">
      <div className="bg-surface rounded-xl border border-border p-5">
        <h3 className="text-sm font-semibold text-slate-300 mb-4">Top autores por nº de artigos</h3>
        <ResponsiveContainer width="100%" height={380}>
          <BarChart data={authorData} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" stroke="#1e1e35" horizontal={false} />
            <XAxis type="number" tick={{ fill: "#6b7280", fontSize: 11 }} />
            <YAxis type="category" dataKey="author" tick={{ fill: "#94a3b8", fontSize: 11 }} width={150} />
            <Tooltip contentStyle={TOOLTIP_STYLE} />
            <Bar dataKey="articles" name="Artigos" fill="#a855f7" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="bg-surface rounded-xl border border-border p-5">
        <h3 className="text-sm font-semibold text-slate-300 mb-4">Citações acumuladas por autor</h3>
        <ResponsiveContainer width="100%" height={380}>
          <BarChart data={[...authorData].sort((a, b) => b.citations - a.citations)} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" stroke="#1e1e35" horizontal={false} />
            <XAxis type="number" tick={{ fill: "#6b7280", fontSize: 11 }} />
            <YAxis type="category" dataKey="author" tick={{ fill: "#94a3b8", fontSize: 11 }} width={150} />
            <Tooltip contentStyle={TOOLTIP_STYLE} />
            <Bar dataKey="citations" name="Citações" fill="#f59e0b" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
