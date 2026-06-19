"use client";
import { X, ExternalLink, BookOpen, Globe, Building2, Tag } from "lucide-react";
import type { Article } from "@/lib/types";

interface Props {
  article: Article | null;
  onClose: () => void;
}

export default function ArticlePanel({ article, onClose }: Props) {
  if (!article) return null;

  return (
    <div className="fixed inset-y-0 right-0 w-[420px] bg-surface border-l border-border shadow-2xl z-50 flex flex-col overflow-hidden animate-in slide-in-from-right duration-200">
      <div className="flex items-start justify-between p-5 border-b border-border">
        <div className="flex-1 pr-4">
          <div
            className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-medium mb-2"
            style={{ background: article.clusterColor + "22", color: article.clusterColor, border: `1px solid ${article.clusterColor}44` }}
          >
            <span>●</span> {article.clusterLabel}
          </div>
          <h2 className="text-sm font-semibold text-slate-100 leading-snug">{article.title}</h2>
        </div>
        <button onClick={onClose} className="text-muted hover:text-slate-300 transition-colors mt-0.5">
          <X size={18} />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-5 space-y-5">
        <div className="space-y-2 text-sm">
          <div className="flex items-start gap-2 text-muted">
            <BookOpen size={14} className="mt-0.5 shrink-0" />
            <div>
              <span className="text-slate-300">{article.author}</span>
            </div>
          </div>
          <div className="flex gap-4 text-xs">
            <span className="text-muted">📰 <span className="text-slate-300">{article.journal || "—"}</span></span>
            <span className="text-muted">📅 <span className="text-slate-300">{article.year}</span></span>
            <span className="text-muted">🔖 <span className="text-slate-300">{article.citations} citações</span></span>
          </div>
          <div className="text-xs text-muted">Base: <span className="text-slate-400">{article.source}</span></div>
        </div>

        {article.countries.length > 0 && (
          <div>
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-400 mb-2">
              <Globe size={13} /> Países
            </div>
            <div className="flex flex-wrap gap-1.5">
              {article.countries.map(({ iso, name }) => (
                <span key={iso} className="px-2 py-0.5 bg-blue-950 text-blue-300 rounded text-xs border border-blue-900">
                  {name}
                </span>
              ))}
            </div>
          </div>
        )}

        {article.institutions.length > 0 && (
          <div>
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-400 mb-2">
              <Building2 size={13} /> Instituições
            </div>
            <div className="space-y-1">
              {article.institutions.slice(0, 4).map((inst) => (
                <p key={inst} className="text-xs text-slate-400 truncate">· {inst}</p>
              ))}
            </div>
          </div>
        )}

        {article.keywords.length > 0 && (
          <div>
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-400 mb-2">
              <Tag size={13} /> Keywords
            </div>
            <div className="flex flex-wrap gap-1.5">
              {[...new Set(article.keywords)].slice(0, 12).map((kw) => (
                <span key={kw} className="px-2 py-0.5 bg-border text-slate-400 rounded text-xs">{kw}</span>
              ))}
            </div>
          </div>
        )}

        {article.abstract && (
          <div>
            <p className="text-xs font-semibold text-slate-400 mb-2">Abstract</p>
            <p className="text-xs text-slate-400 leading-relaxed">{article.abstract}</p>
          </div>
        )}
      </div>

      {article.doi && (
        <div className="p-4 border-t border-border">
          <a
            href={article.doi}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center justify-center gap-2 w-full py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium transition-colors"
          >
            <ExternalLink size={15} /> Acessar artigo
          </a>
        </div>
      )}
    </div>
  );
}
