import streamlit as st
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans
from pyvis.network import Network
import streamlit.components.v1 as components
import plotly.express as px
import plotly.graph_objects as go
import re
import json

st.set_page_config(
    page_title="RSL — IA em Saúde Materna",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
[data-testid="stMetricValue"] { font-size: 2rem; }
.cluster-badge {
    display: inline-block; padding: 2px 10px; border-radius: 12px;
    font-size: 0.75rem; font-weight: 600; margin: 2px;
}
.article-card {
    background: #1e2130; border-left: 4px solid #4f8ef7;
    border-radius: 8px; padding: 16px; margin-top: 12px;
}
</style>
""", unsafe_allow_html=True)

CLUSTER_COLORS = ["#e74c3c", "#3498db", "#2ecc71", "#f39c12", "#9b59b6", "#1abc9c"]
N_CLUSTERS = 6


# ── Data loading ──────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv("data/articles_accepted.csv")
    df["year"] = df["year"].apply(
        lambda x: int(float(x)) if str(x).replace(".", "").isdigit() else 0
    )
    df["abstract"] = df["abstract"].fillna("").str.replace(r"^Abstract\s*\r?\n", "", regex=True)
    df["title_clean"] = df["title"].str.replace(r"\{|\}", "", regex=True)
    df["author_keywords"] = df["author_keywords"].fillna("")
    df["text"] = df["title_clean"] + " " + df["abstract"] + " " + df["author_keywords"]
    df["doi_link"] = df["doi"].apply(
        lambda d: f"https://doi.org/{d}" if str(d).strip() and str(d) != "nan" else ""
    )
    return df


@st.cache_data
def compute_graph_data(text_list, n_clusters=N_CLUSTERS):
    vectorizer = TfidfVectorizer(max_features=600, stop_words="english", ngram_range=(1, 2))
    tfidf = vectorizer.fit_transform(text_list)
    terms = vectorizer.get_feature_names_out()
    sim = cosine_similarity(tfidf)

    n = min(n_clusters, len(text_list))
    kmeans = KMeans(n_clusters=n, random_state=42, n_init=10)
    clusters = kmeans.fit_predict(tfidf)

    # Auto-label clusters from top TF-IDF terms
    labels = []
    for c in range(n):
        mask = clusters == c
        if mask.sum() == 0:
            labels.append(f"Cluster {c}")
            continue
        centroid = tfidf[mask].toarray().mean(axis=0)
        top_idx = centroid.argsort()[-3:][::-1]
        label = " / ".join(
            w.title() for w in [terms[i] for i in top_idx]
            if not w.isdigit() and len(w) > 3
        )[:40]
        labels.append(label or f"Cluster {c}")

    return sim, clusters.tolist(), labels


def build_pyvis_html(df, sim, clusters, cluster_labels, threshold=0.18):
    net = Network(height="580px", width="100%", bgcolor="#0e1117", font_color="#ffffff")
    net.set_options(json.dumps({
        "nodes": {
            "borderWidth": 2,
            "size": 18,
            "font": {"size": 11, "face": "Inter, sans-serif"},
            "scaling": {"min": 14, "max": 28}
        },
        "edges": {
            "color": {"opacity": 0.25},
            "smooth": {"type": "continuous"},
            "width": 1
        },
        "physics": {
            "solver": "forceAtlas2Based",
            "forceAtlas2Based": {
                "gravitationalConstant": -60,
                "centralGravity": 0.005,
                "springLength": 160,
                "springConstant": 0.08,
                "damping": 0.4
            },
            "stabilization": {"iterations": 300, "fit": True}
        },
        "interaction": {"hover": True, "tooltipDelay": 100}
    }))

    rows = df.reset_index(drop=True)
    for i, row in rows.iterrows():
        c = clusters[i]
        short_title = (
            row["title_clean"][:55] + "…"
            if len(str(row["title_clean"])) > 55
            else row["title_clean"]
        )
        tooltip = (
            f"<div style='max-width:320px;font-family:sans-serif'>"
            f"<b>{row['title_clean']}</b><br><br>"
            f"<i>{row['author'][:60]}{'…' if len(str(row['author'])) > 60 else ''}</i><br>"
            f"<b>{row['journal']}</b>, {row['year']}<br>"
            f"<span style='color:{CLUSTER_COLORS[c % len(CLUSTER_COLORS)]}'>"
            f"● {cluster_labels[c % len(cluster_labels)]}</span>"
            f"</div>"
        )
        net.add_node(
            i,
            label=short_title,
            title=tooltip,
            color={
                "background": CLUSTER_COLORS[c % len(CLUSTER_COLORS)],
                "border": "#ffffff",
                "highlight": {"background": "#ffffff", "border": "#ffd700"},
            },
            group=int(c),
            size=14 + min((row["year"] - 2016) * 1.5, 14),
        )

    n = len(rows)
    for i in range(n):
        for j in range(i + 1, n):
            s = float(sim[i][j])
            if s > threshold:
                net.add_edge(i, j, value=round(s, 3), width=s * 3)

    return net.generate_html(notebook=False)


# ── Main app ──────────────────────────────────────────────────────────────────
df_all = load_data()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🔬 RSL — IA em Saúde Materna")
    st.markdown("---")

    year_min, year_max = int(df_all["year"].min()), int(df_all["year"].max())
    year_range = st.slider("Ano de publicação", year_min, year_max, (year_min, year_max))

    sources = sorted(df_all["source"].dropna().unique().tolist())
    selected_sources = st.multiselect("Base de dados", sources, default=sources)

    search = st.text_input("🔍 Buscar em título/abstract", placeholder="ex: diabetes, preterm…")

    st.markdown("---")
    st.markdown("**Grafo — ajustes**")
    threshold = st.slider(
        "Limiar de similaridade",
        min_value=0.05, max_value=0.45, value=0.18, step=0.01,
        help="Conexão entre artigos quando similaridade TF-IDF ≥ limiar"
    )

    st.markdown("---")
    st.caption("Dados: RSL conduzida por Eduarda Ferro (ferroeduarda)")

# ── Filter ────────────────────────────────────────────────────────────────────
df = df_all.copy()
df = df[(df["year"] >= year_range[0]) & (df["year"] <= year_range[1])]
if selected_sources:
    df = df[df["source"].isin(selected_sources)]
if search.strip():
    mask = (
        df["title_clean"].str.contains(search, case=False, na=False)
        | df["abstract"].str.contains(search, case=False, na=False)
        | df["author_keywords"].str.contains(search, case=False, na=False)
    )
    df = df[mask]

df = df.reset_index(drop=True)

# ── Top metrics ───────────────────────────────────────────────────────────────
st.title("RSL — Inteligência Artificial em Saúde Materna")
st.markdown("Mapa interativo dos artigos selecionados na revisão sistemática da literatura.")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Artigos selecionados", len(df))
col2.metric("Período", f"{df['year'].min()}–{df['year'].max()}" if len(df) > 0 else "—")
col3.metric("Bases de dados", df["source"].nunique())
col4.metric("Revistas distintas", df["journal"].nunique())

st.markdown("---")

if len(df) < 3:
    st.warning("Poucos artigos para gerar visualizações. Ajuste os filtros.")
    st.stop()

# ── Compute graph data ────────────────────────────────────────────────────────
sim, clusters, cluster_labels = compute_graph_data(tuple(df["text"].tolist()))

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_graph, tab_timeline, tab_keywords, tab_table = st.tabs(
    ["🕸️ Grafo de Similaridade", "📅 Timeline", "🏷️ Temas & Keywords", "📋 Tabela"]
)

# ══ TAB 1 — GRAPH ════════════════════════════════════════════════════════════
with tab_graph:
    col_graph, col_detail = st.columns([3, 1])

    with col_graph:
        with st.spinner("Construindo grafo…"):
            html_graph = build_pyvis_html(df, sim, clusters, cluster_labels, threshold)
        components.html(html_graph, height=600, scrolling=False)

        # Cluster legend
        st.markdown("**Clusters temáticos** (KMeans + TF-IDF sobre título · abstract · keywords):")
        legend_cols = st.columns(min(len(cluster_labels), 3))
        for i, label in enumerate(cluster_labels):
            count = clusters.count(i)
            with legend_cols[i % 3]:
                color = CLUSTER_COLORS[i % len(CLUSTER_COLORS)]
                st.markdown(
                    f"<span class='cluster-badge' style='background:{color}22;color:{color};border:1px solid {color}'>"
                    f"● {label} ({count})</span>",
                    unsafe_allow_html=True,
                )

    with col_detail:
        st.markdown("#### 📄 Detalhes do artigo")
        article_options = ["— selecione —"] + [
            f"{row['year']} · {str(row['title_clean'])[:55]}…"
            if len(str(row["title_clean"])) > 55
            else f"{row['year']} · {row['title_clean']}"
            for _, row in df.iterrows()
        ]
        selected_idx = st.selectbox(
            "Selecione um artigo", article_options, label_visibility="collapsed"
        )

        if selected_idx != "— selecione —":
            idx = article_options.index(selected_idx) - 1
            row = df.iloc[idx]
            color = CLUSTER_COLORS[clusters[idx] % len(CLUSTER_COLORS)]
            st.markdown(
                f"<div class='article-card'>"
                f"<b>{row['title_clean']}</b><br><br>"
                f"<small>{row['author']}</small>"
                f"</div>",
                unsafe_allow_html=True,
            )
            st.markdown(f"**Revista:** {row['journal']}")
            st.markdown(f"**Ano:** {row['year']} &nbsp; **Base:** {row['source']}")
            cl = cluster_labels[clusters[idx] % len(cluster_labels)]
            st.markdown(
                f"**Cluster:** <span style='color:{color}'>● {cl}</span>",
                unsafe_allow_html=True,
            )
            if row["author_keywords"] and row["author_keywords"] != "nan":
                st.markdown(f"**Keywords:** {row['author_keywords'][:120]}")
            if row["doi_link"]:
                st.markdown(f"[🔗 Acessar artigo]({row['doi_link']})")
            if row["abstract"]:
                with st.expander("Abstract"):
                    st.write(row["abstract"][:1200])

        st.markdown("---")
        st.caption(
            "💡 Nós maiores = artigos mais recentes. "
            "Arestas = similaridade acima do limiar configurado."
        )


# ══ TAB 2 — TIMELINE ══════════════════════════════════════════════════════════
with tab_timeline:
    year_source = df.groupby(["year", "source"]).size().reset_index(name="count")

    fig_bar = px.bar(
        year_source,
        x="year", y="count", color="source",
        title="Artigos aceitos por ano e base de dados",
        labels={"year": "Ano", "count": "Artigos", "source": "Base"},
        color_discrete_sequence=px.colors.qualitative.Set2,
        text="count",
    )
    fig_bar.update_traces(textposition="outside")
    fig_bar.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        legend_title="Base",
        xaxis=dict(tickmode="linear", dtick=1),
        bargap=0.25,
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    # Cumulative line
    year_total = df.groupby("year").size().reset_index(name="count")
    year_total["cumulative"] = year_total["count"].cumsum()
    fig_cum = go.Figure()
    fig_cum.add_trace(go.Scatter(
        x=year_total["year"], y=year_total["cumulative"],
        mode="lines+markers+text",
        text=year_total["cumulative"],
        textposition="top center",
        line=dict(color="#4f8ef7", width=3),
        marker=dict(size=8),
        name="Acumulado",
    ))
    fig_cum.update_layout(
        title="Crescimento acumulado de publicações aceitas",
        xaxis_title="Ano", yaxis_title="Total acumulado",
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_cum, use_container_width=True)


# ══ TAB 3 — KEYWORDS / THEMES ═════════════════════════════════════════════════
with tab_keywords:
    col_kw, col_cluster_detail = st.columns(2)

    with col_kw:
        st.markdown("#### Top keywords dos artigos aceitos")
        kw_count: dict = {}
        for _, row in df.iterrows():
            kw_raw = str(row["author_keywords"])
            if kw_raw and kw_raw != "nan":
                for kw in re.split(r"[,;]", kw_raw):
                    kw = kw.strip().lower()
                    if kw and len(kw) > 3:
                        kw_count[kw] = kw_count.get(kw, 0) + 1

        if kw_count:
            kw_df = pd.DataFrame(
                sorted(kw_count.items(), key=lambda x: -x[1])[:30],
                columns=["keyword", "count"],
            )
            fig_kw = px.bar(
                kw_df.iloc[:20], x="count", y="keyword",
                orientation="h",
                color="count",
                color_continuous_scale="Blues",
                labels={"count": "Ocorrências", "keyword": ""},
            )
            fig_kw.update_layout(
                showlegend=False, coloraxis_showscale=False,
                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                yaxis=dict(autorange="reversed"),
                height=520,
            )
            st.plotly_chart(fig_kw, use_container_width=True)
        else:
            st.info("Sem keywords disponíveis para os artigos filtrados.")

    with col_cluster_detail:
        st.markdown("#### Artigos por cluster temático")
        for c_idx, label in enumerate(cluster_labels):
            c_count = clusters.count(c_idx)
            color = CLUSTER_COLORS[c_idx % len(CLUSTER_COLORS)]
            with st.expander(f"● {label}  ({c_count} artigos)", expanded=False):
                c_df = df[[clusters[i] == c_idx for i in range(len(df))]]
                for _, row in c_df.iterrows():
                    link = f"[↗]({row['doi_link']})" if row["doi_link"] else ""
                    st.markdown(
                        f"- **{row['title_clean'][:70]}{'…' if len(str(row['title_clean'])) > 70 else ''}** "
                        f"({row['year']}) {link}"
                    )


# ══ TAB 4 — TABLE ═════════════════════════════════════════════════════════════
with tab_table:
    display_cols = {
        "title_clean": "Título",
        "author": "Autores",
        "journal": "Revista",
        "year": "Ano",
        "source": "Base",
        "author_keywords": "Keywords",
        "doi": "DOI",
    }
    df_display = df[list(display_cols.keys())].rename(columns=display_cols)
    st.dataframe(df_display, use_container_width=True, height=540)

    csv_bytes = df_display.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Baixar CSV dos artigos filtrados",
        data=csv_bytes,
        file_name="rsl_artigos_aceitos.csv",
        mime="text/csv",
    )
