"use client";
import { useEffect, useRef, useState, useCallback } from "react";
import type { Article, GraphLink } from "@/lib/types";

interface Props {
  nodes: Article[];
  links: GraphLink[];
  threshold: number;
  onSelect: (a: Article | null) => void;
  selected: Article | null;
}

export default function ArticleGraph({ nodes, links, threshold, onSelect, selected }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const fgRef = useRef<any>(null);
  const [ForceGraph, setForceGraph] = useState<any>(null);

  useEffect(() => {
    import("react-force-graph-2d").then((m) => setForceGraph(() => m.default));
  }, []);

  const filteredLinks = links.filter((l) => l.value >= threshold);

  const nodeCanvasObject = useCallback(
    (node: any, ctx: CanvasRenderingContext2D, globalScale: number) => {
      const article = node as Article & { x: number; y: number };
      const isSelected = selected?.id === article.id;
      const baseSize = 4 + Math.min((article.year - 2016) * 0.6, 5) + Math.min(article.citations / 8, 6);
      const r = isSelected ? baseSize * 1.5 : baseSize;

      ctx.beginPath();
      ctx.arc(article.x, article.y, r, 0, 2 * Math.PI);
      ctx.fillStyle = isSelected ? "#ffffff" : article.clusterColor;
      ctx.fill();

      if (isSelected) {
        ctx.strokeStyle = article.clusterColor;
        ctx.lineWidth = 2 / globalScale;
        ctx.stroke();
      }

      if (globalScale > 1.8 || isSelected) {
        const label = article.title.length > 30 ? article.title.slice(0, 30) + "…" : article.title;
        ctx.font = `${Math.max(3, 5 / globalScale)}px sans-serif`;
        ctx.fillStyle = "#cbd5e1";
        ctx.textAlign = "center";
        ctx.fillText(label, article.x, article.y + r + 3 / globalScale);
      }
    },
    [selected]
  );

  if (!ForceGraph) {
    return (
      <div className="flex items-center justify-center h-full text-muted">
        Carregando grafo…
      </div>
    );
  }

  return (
    <div ref={containerRef} className="w-full h-full">
      <ForceGraph
        ref={fgRef}
        graphData={{ nodes, links: filteredLinks }}
        nodeId="id"
        nodeCanvasObject={nodeCanvasObject}
        nodeCanvasObjectMode={() => "replace"}
        linkColor={(l: any) => `rgba(255,255,255,${Math.min(l.value * 0.6, 0.3)})`}
        linkWidth={(l: any) => l.value * 2}
        backgroundColor="#0a0a14"
        onNodeClick={(node: any) => onSelect(selected?.id === node.id ? null : (node as Article))}
        nodeLabel={(node: any) => `${(node as Article).title}\n${(node as Article).year} · ${(node as Article).citations} citações`}
        cooldownTicks={120}
        d3AlphaDecay={0.02}
        d3VelocityDecay={0.3}
        width={containerRef.current?.clientWidth}
        height={containerRef.current?.clientHeight}
      />
    </div>
  );
}
