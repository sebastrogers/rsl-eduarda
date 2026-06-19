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

COUNTRY_NAMES = {
    "CN": "China", "IN": "India", "BD": "Bangladesh", "GB": "United Kingdom",
    "US": "United States", "AU": "Australia", "ET": "Ethiopia", "PK": "Pakistan",
    "CA": "Canada", "IR": "Iran", "TR": "Turkey", "KR": "South Korea",
    "SA": "Saudi Arabia", "ES": "Spain", "NO": "Norway", "NG": "Nigeria",
    "NL": "Netherlands", "DK": "Denmark", "FI": "Finland", "GH": "Ghana",
    "BR": "Brazil", "PT": "Portugal", "ZA": "South Africa", "QA": "Qatar",
    "DE": "Germany", "MX": "Mexico", "OM": "Oman", "MK": "North Macedonia",
    "HR": "Croatia", "TH": "Thailand", "PE": "Peru", "AE": "UAE",
    "SL": "Sierra Leone", "HK": "Hong Kong", "JP": "Japan", "BG": "Bulgaria",
    "GR": "Greece", "BE": "Belgium", "RU": "Russia", "CZ": "Czech Republic",
    "SE": "Sweden",
}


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
    df["keywords"] = df["keywords"].fillna("")
    df["text"] = df["title_clean"] + " " + df["abstract"] + " " + df["author_keywords"] + " " + df["keywords"]
    df["doi_link"] = df["doi"].apply(
        lambda d: f"https://doi.org/{d.lstrip('https://doi.org/')}"
        if str(d).strip() and str(d) != "nan" else ""
    )

    enrich = pd.read_csv("data/openalex_enriched.csv")
    enrich["citations"] = pd.to_numeric(enrich["citations"], errors="coerce").fillna(0).astype(int)
    df = df.merge(enrich[["doi", "citations", "countries", "institutions"]], on="doi", how="left")
    df["citations"] = df["citations"].fillna(0).astype(int)
    df["countries"] = df["countries"].fillna("")
    df["institutions"] = df["institutions"].fillna("")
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


def build_article_graph(df, sim, clusters, cluster_labels, threshold=0.18):
    net = Network(height="580px", width="100%", bgcolor="#0e1117", font_color="#ffffff")
    net.set_options(json.dumps({
        "nodes": {"borderWidth": 2, "font": {"size": 11, "face": "Inter, sans-serif"}},
        "edges": {"color": {"opacity": 0.25}, "smooth": {"type": "continuous"}, "width": 1},
        "physics": {
            "solver": "forceAtlas2Based",
            "forceAtlas2Based": {
                "gravitationalConstant": -60, "centralGravity": 0.005,
                "springLength": 160, "springConstant": 0.08, "damping": 0.4,
            },
            "stabilization": {"iterations": 300, "fit": True},
        },
        "interaction": {"hover": True, "tooltipDelay": 100},
    }))
    rows = df.reset_index(drop=True)
    for i, row in rows.iterrows():
        c = clusters[i]
        short_title = str(row["title_clean"])[:55] + "…" if len(str(row["title_clean"])) > 55 else str(row["title_clean"])
        cit = int(row.get("citations", 0))
        tooltip = (
            f"<div style='max-width:320px;font-family:sans-serif'>"
            f"<b>{row['title_clean']}</b><br><br>"
            f"<i>{str(row['author'])[:60]}{'…' if len(str(row['author'])) > 60 else ''}</i><br>"
            f"<b>{row['journal']}</b>, {row['year']}<br>"
            f"🔖 {cit} citações &nbsp;|&nbsp; "
            f"<span style='color:{CLUSTER_COLORS[c % len(CLUSTER_COLORS)]}'>"
            f"● {cluster_labels[c % len(cluster_labels)]}</span>"
            f"</div>"
        )
        base_size = 12 + min((row["year"] - 2016) * 1.2, 12)
        cit_boost = min(cit / 5, 10)
        net.add_node(
            i, label=short_title, title=tooltip,
            color={
                "background": CLUSTER_COLORS[c % len(CLUSTER_COLORS)],
                "border": "#ffffff",
                "highlight": {"background": "#ffffff", "border": "#ffd700"},
            },
            group=int(c),
            size=base_size + cit_boost,
        )
    n = len(rows)
    for i in range(n):
        for j in range(i + 1, n):
            s = float(sim[i][j])
            if s > threshold:
                net.add_edge(i, j, value=round(s, 3), width=s * 3)
    return net.generate_html(notebook=False)


def build_coauthor_graph(df):
    from collections import Counter
    author_papers: dict = {}
    pairs: dict = {}
    for _, row in df.iterrows():
        authors = [a.strip() for a in str(row["author"]).split(" and ") if a.strip() and a.strip() != "nan"]
        for a in authors:
            author_papers[a] = author_papers.get(a, 0) + 1
        for i in range(len(authors)):
            for j in range(i + 1, len(authors)):
                pair = tuple(sorted([authors[i], authors[j]]))
                pairs[pair] = pairs.get(pair, 0) + 1

    # Only show authors with 2+ papers or part of repeated collaboration
    top_authors = {a for a, c in author_papers.items() if c >= 2}
    top_pairs = {p: c for p, c in pairs.items() if c >= 2 or (p[0] in top_authors and p[1] in top_authors)}

    if not top_authors and not top_pairs:
        return None, author_papers

    net = Network(height="500px", width="100%", bgcolor="#0e1117", font_color="#ffffff")
    net.set_options(json.dumps({
        "nodes": {"font": {"size": 12}},
        "edges": {"color": {"opacity": 0.5}, "smooth": False},
        "physics": {
            "solver": "forceAtlas2Based",
            "forceAtlas2Based": {"gravitationalConstant": -80, "springLength": 120},
            "stabilization": {"iterations": 200},
        },
        "interaction": {"hover": True},
    }))
    node_ids = {}
    node_idx = 0
    all_nodes = top_authors | {a for p in top_pairs for a in p}
    for author in all_nodes:
        count = author_papers.get(author, 1)
        net.add_node(node_idx, label=author, title=f"{author}\n{count} artigo(s)", size=10 + count * 5, color="#4f8ef7")
        node_ids[author] = node_idx
        node_idx += 1
    for (a1, a2), weight in top_pairs.items():
        if a1 in node_ids and a2 in node_ids:
            net.add_edge(node_ids[a1], node_ids[a2], value=weight, width=weight * 2, title=f"{weight} artigo(s) em comum")
    return net.generate_html(notebook=False), author_papers


# ── Load ──────────────────────────────────────────────────────────────────────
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
    threshold = st.slider("Limiar de similaridade", 0.05, 0.45, 0.18, 0.01,
                          help="Conexão entre artigos quando similaridade TF-IDF ≥ limiar")
    st.markdown("---")
    st.caption("Dados: RSL por Eduarda Ferro · enriquecido via OpenAlex")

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

# ── Metrics ───────────────────────────────────────────────────────────────────
st.title("RSL — Inteligência Artificial em Saúde Materna")
st.markdown("Mapa interativo dos artigos selecionados na revisão sistemática da literatura.")

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Artigos", len(df))
col2.metric("Período", f"{df['year'].min()}–{df['year'].max()}" if len(df) else "—")
col3.metric("Países", len(set(c for row in df["countries"] for c in str(row).split(";") if c and c != "nan")))
col4.metric("Citações totais", int(df["citations"].sum()))
col5.metric("Revistas", df["journal"].nunique())

st.markdown("---")

if len(df) < 3:
    st.warning("Poucos artigos. Ajuste os filtros.")
    st.stop()

sim, clusters, cluster_labels = compute_graph_data(tuple(df["text"].tolist()))

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_graph, tab_geo, tab_authors, tab_timeline, tab_keywords, tab_table = st.tabs([
    "🕸️ Grafo de Similaridade",
    "🌍 Geografia",
    "👥 Autores",
    "📅 Timeline",
    "🏷️ Temas & Keywords",
    "📋 Tabela",
])

# ══ TAB 1 — GRAPH ════════════════════════════════════════════════════════════
with tab_graph:
    col_graph, col_detail = st.columns([3, 1])
    with col_graph:
        with st.spinner("Construindo grafo…"):
            html_graph = build_article_graph(df, sim, clusters, cluster_labels, threshold)
        components.html(html_graph, height=600, scrolling=False)
        st.markdown("**Clusters temáticos** (KMeans + TF-IDF · título · abstract · keywords):")
        legend_cols = st.columns(min(len(cluster_labels), 3))
        for i, label in enumerate(cluster_labels):
            color = CLUSTER_COLORS[i % len(CLUSTER_COLORS)]
            with legend_cols[i % 3]:
                st.markdown(
                    f"<span class='cluster-badge' style='background:{color}22;color:{color};border:1px solid {color}'>"
                    f"● {label} ({clusters.count(i)})</span>",
                    unsafe_allow_html=True,
                )
    with col_detail:
        st.markdown("#### 📄 Detalhes")
        article_options = ["— selecione —"] + [
            f"{r['year']} · {str(r['title_clean'])[:50]}…" if len(str(r["title_clean"])) > 50
            else f"{r['year']} · {r['title_clean']}"
            for _, r in df.iterrows()
        ]
        sel = st.selectbox("Artigo", article_options, label_visibility="collapsed")
        if sel != "— selecione —":
            idx = article_options.index(sel) - 1
            row = df.iloc[idx]
            color = CLUSTER_COLORS[clusters[idx] % len(CLUSTER_COLORS)]
            st.markdown(
                f"<div class='article-card'><b>{row['title_clean']}</b><br><br>"
                f"<small>{row['author']}</small></div>",
                unsafe_allow_html=True,
            )
            st.markdown(f"**Revista:** {row['journal']}")
            st.markdown(f"**Ano:** {row['year']} · **Base:** {row['source']}")
            st.markdown(f"**Citações:** {int(row['citations'])}")
            cl = cluster_labels[clusters[idx] % len(cluster_labels)]
            st.markdown(f"**Cluster:** <span style='color:{color}'>● {cl}</span>", unsafe_allow_html=True)
            if row["countries"]:
                country_names = [COUNTRY_NAMES.get(c, c) for c in str(row["countries"]).split(";") if c]
                st.markdown(f"**Países:** {', '.join(country_names)}")
            if row["doi_link"]:
                st.markdown(f"[🔗 Acessar artigo]({row['doi_link']})")
            if row["abstract"]:
                with st.expander("Abstract"):
                    st.write(str(row["abstract"])[:1200])
        st.caption("💡 Tamanho do nó = ano + citações · cor = cluster temático")


# ══ TAB 2 — GEOGRAFIA ════════════════════════════════════════════════════════
with tab_geo:
    # Build country counts
    country_counts: dict = {}
    for _, row in df.iterrows():
        for c in str(row["countries"]).split(";"):
            c = c.strip()
            if c and c != "nan":
                country_counts[c] = country_counts.get(c, 0) + 1

    if not country_counts:
        st.info("Sem dados geográficos para a seleção atual.")
    else:
        country_df = pd.DataFrame([
            {"iso": k, "country": COUNTRY_NAMES.get(k, k), "articles": v}
            for k, v in sorted(country_counts.items(), key=lambda x: -x[1])
        ])

        fig_map = px.choropleth(
            country_df,
            locations="iso",
            color="articles",
            hover_name="country",
            hover_data={"iso": False, "articles": True},
            color_continuous_scale="Blues",
            title="Distribuição geográfica dos artigos aceitos",
            labels={"articles": "Artigos"},
        )
        fig_map.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            geo=dict(bgcolor="rgba(0,0,0,0)", showframe=False, showcoastlines=True,
                     coastlinecolor="#444", landcolor="#1a1a2e", oceancolor="#0d0d1a",
                     showocean=True),
            coloraxis_colorbar=dict(title="Artigos"),
            margin=dict(l=0, r=0, t=40, b=0),
            height=450,
        )
        st.plotly_chart(fig_map, use_container_width=True)

        col_rank, col_inst = st.columns(2)
        with col_rank:
            st.markdown("#### Ranking por país")
            fig_country = px.bar(
                country_df.head(15), x="articles", y="country",
                orientation="h", color="articles",
                color_continuous_scale="Blues",
                labels={"articles": "Artigos", "country": ""},
            )
            fig_country.update_layout(
                showlegend=False, coloraxis_showscale=False,
                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                yaxis=dict(autorange="reversed"), height=420,
            )
            st.plotly_chart(fig_country, use_container_width=True)

        with col_inst:
            st.markdown("#### Top instituições")
            inst_counts: dict = {}
            for _, row in df.iterrows():
                for inst in str(row["institutions"]).split(";"):
                    inst = inst.strip()
                    if inst and inst != "nan" and len(inst) > 3:
                        inst_counts[inst] = inst_counts.get(inst, 0) + 1
            if inst_counts:
                inst_df = pd.DataFrame(
                    sorted(inst_counts.items(), key=lambda x: -x[1])[:12],
                    columns=["institution", "count"],
                )
                fig_inst = px.bar(
                    inst_df, x="count", y="institution",
                    orientation="h", color="count",
                    color_continuous_scale="Greens",
                    labels={"count": "Artigos", "institution": ""},
                )
                fig_inst.update_layout(
                    showlegend=False, coloraxis_showscale=False,
                    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                    yaxis=dict(autorange="reversed"), height=420,
                )
                st.plotly_chart(fig_inst, use_container_width=True)

        # Most cited by country
        st.markdown("#### Artigos mais citados por país")
        cited_rows = []
        for _, row in df.iterrows():
            for c in str(row["countries"]).split(";"):
                c = c.strip()
                if c and c != "nan":
                    cited_rows.append({"country": COUNTRY_NAMES.get(c, c), "citations": int(row["citations"]), "title": str(row["title_clean"])[:60]})
        if cited_rows:
            cited_df = pd.DataFrame(cited_rows)
            top_cited = cited_df.sort_values("citations", ascending=False).drop_duplicates("title").head(10)
            st.dataframe(top_cited.rename(columns={"country": "País", "citations": "Citações", "title": "Título"}),
                         use_container_width=True, hide_index=True)


# ══ TAB 3 — AUTHORS ══════════════════════════════════════════════════════════
with tab_authors:
    from collections import Counter

    all_authors: list = []
    for _, row in df.iterrows():
        for a in str(row["author"]).split(" and "):
            a = a.strip()
            if a and a != "nan":
                all_authors.append(a)

    author_counts = Counter(all_authors)
    author_df = pd.DataFrame(author_counts.most_common(20), columns=["author", "articles"])

    col_top, col_net = st.columns([1, 2])

    with col_top:
        st.markdown("#### Top 20 autores")
        fig_auth = px.bar(
            author_df, x="articles", y="author",
            orientation="h", color="articles",
            color_continuous_scale="Purples",
            labels={"articles": "Artigos", "author": ""},
        )
        fig_auth.update_layout(
            showlegend=False, coloraxis_showscale=False,
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(autorange="reversed"), height=520,
        )
        st.plotly_chart(fig_auth, use_container_width=True)

    with col_net:
        st.markdown("#### Rede de co-autoria")
        st.caption("Nós = autores com 2+ artigos ou colaborações repetidas · arestas = artigos em comum")
        coauthor_html, _ = build_coauthor_graph(df)
        if coauthor_html:
            components.html(coauthor_html, height=520, scrolling=False)
        else:
            st.info("Poucos autores com colaborações repetidas na seleção atual.")

    # Most cited authors
    st.markdown("#### Autores com mais citações acumuladas")
    author_cit: dict = {}
    for _, row in df.iterrows():
        cit = int(row["citations"])
        for a in str(row["author"]).split(" and "):
            a = a.strip()
            if a and a != "nan":
                author_cit[a] = author_cit.get(a, 0) + cit

    cit_df = pd.DataFrame(
        sorted(author_cit.items(), key=lambda x: -x[1])[:15],
        columns=["Autor", "Citações acumuladas"],
    )
    st.dataframe(cit_df, use_container_width=True, hide_index=True, height=300)


# ══ TAB 4 — TIMELINE ══════════════════════════════════════════════════════════
with tab_timeline:
    year_source = df.groupby(["year", "source"]).size().reset_index(name="count")
    fig_bar = px.bar(
        year_source, x="year", y="count", color="source",
        title="Artigos aceitos por ano e base de dados",
        labels={"year": "Ano", "count": "Artigos", "source": "Base"},
        color_discrete_sequence=px.colors.qualitative.Set2, text="count",
    )
    fig_bar.update_traces(textposition="outside")
    fig_bar.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(tickmode="linear", dtick=1), bargap=0.25,
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    col_cum, col_cit = st.columns(2)
    with col_cum:
        year_total = df.groupby("year").size().reset_index(name="count")
        year_total["cumulative"] = year_total["count"].cumsum()
        fig_cum = go.Figure()
        fig_cum.add_trace(go.Scatter(
            x=year_total["year"], y=year_total["cumulative"],
            mode="lines+markers+text", text=year_total["cumulative"],
            textposition="top center",
            line=dict(color="#4f8ef7", width=3), marker=dict(size=8),
        ))
        fig_cum.update_layout(
            title="Publicações acumuladas", xaxis_title="Ano", yaxis_title="Total",
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_cum, use_container_width=True)

    with col_cit:
        year_cit = df.groupby("year")["citations"].sum().reset_index()
        fig_cit = px.bar(
            year_cit, x="year", y="citations",
            title="Citações acumuladas por ano de publicação",
            labels={"year": "Ano", "citations": "Citações"},
            color="citations", color_continuous_scale="Reds",
        )
        fig_cit.update_layout(
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            showlegend=False, coloraxis_showscale=False,
            xaxis=dict(tickmode="linear", dtick=1),
        )
        st.plotly_chart(fig_cit, use_container_width=True)


# ══ TAB 5 — KEYWORDS / THEMES ════════════════════════════════════════════════
with tab_keywords:
    col_kw, col_cluster_detail = st.columns(2)
    with col_kw:
        st.markdown("#### Top keywords")
        kw_count: dict = {}
        for _, row in df.iterrows():
            for field in [row["author_keywords"], row["keywords"]]:
                for kw in re.split(r"[,;|]", str(field)):
                    kw = kw.strip().lower()
                    if kw and kw != "nan" and len(kw) > 3:
                        kw_count[kw] = kw_count.get(kw, 0) + 1
        if kw_count:
            kw_df = pd.DataFrame(sorted(kw_count.items(), key=lambda x: -x[1])[:25], columns=["keyword", "count"])
            fig_kw = px.bar(
                kw_df.head(20), x="count", y="keyword", orientation="h",
                color="count", color_continuous_scale="Blues",
                labels={"count": "Ocorrências", "keyword": ""},
            )
            fig_kw.update_layout(
                showlegend=False, coloraxis_showscale=False,
                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                yaxis=dict(autorange="reversed"), height=520,
            )
            st.plotly_chart(fig_kw, use_container_width=True)
        else:
            st.info("Sem keywords disponíveis para a seleção atual.")

    with col_cluster_detail:
        st.markdown("#### Artigos por cluster")
        for c_idx, label in enumerate(cluster_labels):
            color = CLUSTER_COLORS[c_idx % len(CLUSTER_COLORS)]
            c_df = df[[clusters[i] == c_idx for i in range(len(df))]]
            with st.expander(f"● {label}  ({len(c_df)} artigos)", expanded=False):
                for _, row in c_df.iterrows():
                    link = f"[↗]({row['doi_link']})" if row["doi_link"] else ""
                    cit = int(row["citations"])
                    cit_badge = f" · {cit} cit." if cit else ""
                    st.markdown(
                        f"- **{str(row['title_clean'])[:65]}{'…' if len(str(row['title_clean'])) > 65 else ''}** "
                        f"({row['year']}{cit_badge}) {link}"
                    )


# ══ TAB 6 — TABLE ════════════════════════════════════════════════════════════
with tab_table:
    # Most cited at top
    df_display = df[["title_clean", "author", "journal", "year", "source", "citations", "countries", "doi"]].copy()
    df_display["countries"] = df_display["countries"].apply(
        lambda x: ", ".join(COUNTRY_NAMES.get(c.strip(), c.strip()) for c in str(x).split(";") if c.strip() and c.strip() != "nan")
    )
    df_display = df_display.rename(columns={
        "title_clean": "Título", "author": "Autores", "journal": "Revista",
        "year": "Ano", "source": "Base", "citations": "Citações",
        "countries": "Países", "doi": "DOI",
    })
    st.dataframe(df_display.sort_values("Citações", ascending=False), use_container_width=True, height=540, hide_index=True)
    st.download_button(
        "⬇️ Baixar CSV dos artigos filtrados",
        data=df_display.to_csv(index=False).encode("utf-8"),
        file_name="rsl_artigos_aceitos.csv",
        mime="text/csv",
    )
