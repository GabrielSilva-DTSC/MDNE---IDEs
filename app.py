"""Painel — IDEs mais citadas e sentimento sobre cada IDE nos comentários do YouTube.

Uso (na raiz do projeto, depois de rodar `python etapa1.py`):
    streamlit run app.py

O painel só lê dados/processados/*.csv e recalcula as estatísticas conforme os filtros.
"""
from pathlib import Path
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.analise import estatisticas as est, ides as an_ides

RAIZ = Path(__file__).resolve().parent
PROC = RAIZ / "dados" / "processados"
from src.interface import CORES_SENTIMENTO
CORES = CORES_SENTIMENTO
COR_BASE = "#7b1230"
COR_TEXTO_GRAFICO = "#3e1020"
ORDENS = {"Saldo (% positivo − % negativo)": "saldo", "% positivo": "pct_positivo",
          "% negativo": "pct_negativo", "Nº de comentários": "n_comentarios"}

st.set_page_config(page_title="Qual a Melhor IDE?", page_icon="🧑‍💻", layout="wide")

from src.interface import aplicar_estilos
aplicar_estilos()


# ---------------------------------------------------------------- dados
@st.cache_data(show_spinner="Carregando dados...")
def carregar(assinatura: tuple):
    """`assinatura` (data de modificação dos arquivos) faz o cache se renovar após rodar o etapa1.py."""
    mencoes = pd.read_csv(PROC / "mencoes_ides.csv")
    mencoes["lemas"] = mencoes["lemas"].fillna("")
    comentarios = pd.read_csv(PROC / "comentarios_sentimento.csv")
    return mencoes, comentarios


@st.cache_data(show_spinner=False)
def resumo(mencoes: pd.DataFrame, min_mencoes: int) -> pd.DataFrame:
    return an_ides.resumo_por_ide(mencoes, min_mencoes, n_boot=500)


def curto(texto: str, tam: int = 48) -> str:
    texto = str(texto)
    return texto if len(texto) <= tam else texto[: tam - 1] + "…"


def figura(fig: go.Figure, altura: int = None, legenda_inferior: bool = False) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#fff7f5",
        plot_bgcolor="#fff7f5",
        font=dict(family="Arial, sans-serif", color=COR_TEXTO_GRAFICO),
        margin=dict(l=18, r=18, t=62, b=24),
        height=altura,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0,
                    font=dict(color=COR_TEXTO_GRAFICO)),
    )
    if legenda_inferior:
        fig.update_layout(
            margin=dict(l=18, r=18, t=72, b=88),
            legend=dict(orientation="h", yanchor="top", y=-0.18, x=0, xanchor="left",
                        font=dict(color=COR_TEXTO_GRAFICO)),
        )
    fig.update_xaxes(gridcolor="#ead8dc", zerolinecolor="#d9c3c9")
    fig.update_yaxes(gridcolor="#ead8dc", zerolinecolor="#d9c3c9")
    return fig


arquivos = [PROC / "mencoes_ides.csv", PROC / "comentarios_sentimento.csv"]
if not all(a.exists() for a in arquivos):
    st.error("Não encontrei os dados. Rode `python etapa1.py` na raiz do projeto e recarregue esta página.")
    st.stop()
try:
    mencoes_all, comentarios = carregar(tuple(a.stat().st_mtime for a in arquivos))
    obrigatorias = {"ide", "nome_video", "video_id", "isolada", "escopo_texto", "texto", "texto_mencao", "comentario_id", "sentimento", "score", "lemas"}
    if comentarios.empty or "metodo_sentimento" not in comentarios or not obrigatorias.issubset(mencoes_all.columns):
        raise ValueError("Dados vazios ou colunas necessárias ausentes")
except Exception as erro:
    st.error(f"Não foi possível carregar os dados da Etapa 1: {erro}. Confira os arquivos processados.")
    st.stop()
if mencoes_all.empty:
    st.warning("Nenhuma IDE do catálogo foi citada nos comentários. Confira `src/preprocessamento/ides.py`.")
    st.stop()
metodo = comentarios["metodo_sentimento"].iloc[0]

# ---------------------------------------------------------------- filtros
with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="brand-mark">&lt;/&gt;</div>'
        '<div class="brand-name">Qual a Melhor<br><em>IDE?</em></div>'
        '<div class="brand-description">Análise de sentimentos com dados reais da comunidade de desenvolvedores.</div>'
        '</div><div class="section-label">Explorar a pesquisa</div>',
        unsafe_allow_html=True,
    )
    st.header("Filtros")
    min_mencoes = st.slider("Mínimo de comentários por IDE", 1, 50, 10,
                            help="IDEs com menos comentários que isso ficam fora dos gráficos de sentimento: "
                                 "percentuais com poucas menções variam demais.")
    contagem = mencoes_all["ide"].value_counts()
    opcoes_ide = contagem.index.tolist()
    padrao_ide = contagem[contagem >= min_mencoes].index.tolist() or opcoes_ide[:5]
    ides_sel = st.multiselect("IDEs", opcoes_ide, default=padrao_ide,
                              format_func=lambda i: f"{i} ({contagem[i]})")
    videos = (mencoes_all.groupby("nome_video")["video_id"].size().sort_values(ascending=False))
    with st.expander("Vídeos", expanded=False):
        videos_sel = st.multiselect("Vídeos incluídos", videos.index.tolist(), default=videos.index.tolist(),
                                    format_func=curto, label_visibility="collapsed")
    so_isoladas = st.toggle("Só citações isoladas", value=False,
                            help="Tira os trechos que citam outra IDE na mesma frase (comparações e listas), "
                                 "onde o sentimento fica ambíguo.")
    st.caption(f"Método de sentimento: **{metodo}**")

mask = mencoes_all["ide"].isin(ides_sel) & mencoes_all["nome_video"].isin(videos_sel)
if so_isoladas:
    mask &= mencoes_all["isolada"]
m = mencoes_all[mask].reset_index(drop=True)

# ---------------------------------------------------------------- cabeçalho
if metodo != "pysentimiento":
    st.warning("O modelo pysentimiento não foi usado (léxico de reserva). Não apresente estes resultados como finais.")
if m.empty:
    st.info("Nenhuma menção com os filtros atuais. Ajuste a barra lateral.")
    st.stop()

r = resumo(m, min_mencoes)
ok = r[r["amostra_suficiente"]]

st.markdown(
    '<section class="hero"><div class="hero-copy">'
    '<div class="section-label">Pesquisa · comunidade · desenvolvimento</div>'
    '<h1>Qual a Melhor<br><span>IDE?</span></h1>'
    '<p>Descubra o que a comunidade realmente pensa sobre as principais IDEs, '
    'a partir da análise de sentimentos em comentários públicos do YouTube.</p>'
    '</div><div class="hero-visual">'
    '<div class="hero-art"><div class="hero-art-header">'
    '<span class="hero-art-dot"></span><span class="hero-art-dot"></span><span class="hero-art-dot"></span>'
    '<span class="hero-art-filename">sentimento.py</span></div>'
    '<code class="hero-art-code"><span class="orange">sentimentos</span> = analisar(comentarios)<br>'
    '&nbsp;&nbsp;modelo = <strong>"comunidade"</strong><br>'
    '&nbsp;&nbsp;<span class="orange">resultado</span> = comparar(ides)</code></div>'
    '<svg class="hero-illustration" viewBox="0 0 320 230" aria-hidden="true" focusable="false">'
    '<defs><linearGradient id="hero-card" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#4a0b1d"/><stop offset="1" stop-color="#23040d"/></linearGradient>'
    '<linearGradient id="hero-trend" x1="0" y1="0" x2="1" y2="0">'
    '<stop offset="0" stop-color="#f15a24"/><stop offset="1" stop-color="#ff9a72"/></linearGradient></defs>'
    '<g fill="none" stroke="#f15a24" stroke-width="1.2" opacity=".34">'
    '<path d="M2 190C48 178 31 130 72 117s32 5 49-19 42-19 57-3"/>'
    '<path d="M0 204c58-8 43-59 83-75s42 4 58-19 40-19 58-3"/>'
    '<path d="M35 221c47-11 38-41 73-58s41 2 58-19 37-18 54-3 43 12 86-27"/></g>'
    '<g fill="#ff9a72" opacity=".75"><circle cx="18" cy="185" r="2.5"/><circle cx="42" cy="196" r="2"/>'
    '<circle cx="288" cy="116" r="2.5"/><circle cx="306" cy="103" r="2"/></g>'
    '<rect x="70" y="35" width="226" height="154" rx="14" fill="url(#hero-card)" stroke="#713244"/>'
    '<circle cx="88" cy="53" r="3.5" fill="#f15a24"/><circle cx="100" cy="53" r="3.5" fill="#b94a5f"/>'
    '<circle cx="112" cy="53" r="3.5" fill="#765a62"/>'
    '<text x="128" y="56" fill="#d6c3c7" font-size="8" font-family="Arial, sans-serif" letter-spacing="1">ANÁLISE DE SENTIMENTO</text>'
    '<path d="M84 67h198" stroke="#713244"/>'
    '<g stroke="#713244" stroke-width=".8" opacity=".75"><path d="M94 94h180M94 122h180M94 150h180"/>'
    '<path d="M94 82v78M139 82v78M184 82v78M229 82v78M274 82v78"/></g>'
    '<g><rect x="105" y="125" width="19" height="35" rx="3" fill="#79122d"/>'
    '<rect x="145" y="108" width="19" height="52" rx="3" fill="#f15a24"/>'
    '<rect x="185" y="91" width="19" height="69" rx="3" fill="#5c9e80"/>'
    '<rect x="225" y="115" width="19" height="45" rx="3" fill="#e9cbd1"/></g>'
    '<path d="M105 111c22-21 34 8 51-8s25-24 39-12 25 14 43-8" fill="none" stroke="url(#hero-trend)" stroke-width="2.5" stroke-linecap="round"/>'
    '<circle cx="238" cy="83" r="3.5" fill="#ff9a72"/>'
    '<text x="96" y="177" fill="#bfa8ae" font-size="7" font-family="Arial, sans-serif">POSITIVO</text>'
    '<text x="155" y="177" fill="#bfa8ae" font-size="7" font-family="Arial, sans-serif">NEUTRO</text>'
    '<text x="222" y="177" fill="#bfa8ae" font-size="7" font-family="Arial, sans-serif">NEGATIVO</text>'
    '</svg></div></section>',
    unsafe_allow_html=True,
)

total_mencoes = len(m)
contagem_sentimentos = m["sentimento"].value_counts()
k1, k2, k3, k4 = st.columns(4)
k1.metric("Menções analisadas", f"{total_mencoes:,}".replace(",", "."),
          f"{m['comentario_id'].nunique():,} comentários únicos".replace(",", "."), delta_color="off", border=True)
for coluna, sentimento, rotulo in ((k2, "positivo", "Sentimento positivo"),
                                    (k3, "neutro", "Sentimento neutro"),
                                    (k4, "negativo", "Sentimento negativo")):
    quantidade = int(contagem_sentimentos.get(sentimento, 0))
    coluna.metric(rotulo, f"{100 * quantidade / total_mencoes:.1f}%",
                  f"{quantidade:,} menções".replace(",", "."), delta_color="off", border=True)

aba_geral, aba_sent, aba_porque, aba_video, aba_explorar, aba_sobre = st.tabs(
    [":material/bar_chart: Mais citadas", ":material/sentiment_satisfied: Sentimento por IDE",
     ":material/search: Por quê?", ":material/movie: IDE × vídeo",
     ":material/forum: Comentários", ":material/info: Sobre"])

# ---------------------------------------------------------------- 1. mais citadas
with aba_geral:
    top = r.head(10)
    c1, c2, c3 = st.columns(3)
    c1.metric("IDE mais citada", top.iloc[0]["ide"], f"{top.iloc[0]['n_comentarios']} comentários", delta_color="off",
              border=True)
    if len(ok):
        melhor, pior = ok.loc[ok["saldo"].idxmax()], ok.loc[ok["saldo"].idxmin()]
        c2.metric("Melhor saldo", melhor["ide"], f"{melhor['saldo']:+.0f} p.p. (n={melhor['n_comentarios']})",
                  border=True)
        c3.metric("Pior saldo", pior["ide"], f"{pior['saldo']:+.0f} p.p. (n={pior['n_comentarios']})", border=True)
    painel_grafico, painel_insights = st.columns([1.7, 1], gap="medium")
    with painel_grafico:
        with st.container(border=True):
            st.markdown('<div class="panel-heading">Comparativo de menções</div>'
                        '<div class="panel-copy">Veja quais ferramentas aparecem com mais frequência na conversa.</div>',
                        unsafe_allow_html=True)
            fig = go.Figure(go.Bar(
                y=top["ide"], x=top["n_comentarios"], orientation="h", marker_color=COR_BASE,
                text=[f"{n} ({p:.0f}%)" for n, p in zip(top["n_comentarios"], top["pct_das_mencoes"])],
                textposition="outside", cliponaxis=False,
                customdata=top[["n_videos", "curtidas_total"]],
                hovertemplate="<b>%{y}</b><br>%{x} comentários<br>%{customdata[0]} vídeos<br>"
                              "%{customdata[1]} curtidas nos comentários<extra></extra>"))
            fig.update_yaxes(autorange="reversed")
            fig.update_xaxes(title="Comentários que citam a IDE",
                             range=[0, top["n_comentarios"].max() * 1.2])
            fig.update_layout(title="IDEs mais citadas")
            st.plotly_chart(figura(fig, 100 + 35 * len(top)), width="stretch")

    with painel_insights:
        if len(ok):
            lider_positivo = ok.loc[ok["pct_positivo"].idxmax()]
            maior_amostra = top.iloc[0]
            lider_negativo = ok.loc[ok["pct_negativo"].idxmax()]
            itens_insight = [
                ("↗", f"{escape(str(lider_positivo['ide']))}: maior proporção positiva",
                 f"{lider_positivo['pct_positivo']:.1f}% de sentimentos positivos em "
                 f"{int(lider_positivo['n_comentarios'])} menções."),
                ("◎", f"{escape(str(maior_amostra['ide']))}: mais mencionada",
                 f"{int(maior_amostra['n_comentarios'])} comentários em {int(maior_amostra['n_videos'])} vídeos."),
                ("!", f"{escape(str(lider_negativo['ide']))}: mais avaliações negativas",
                 f"{lider_negativo['pct_negativo']:.1f}% negativas; considere o tamanho da amostra ao comparar."),
            ]
        else:
            itens_insight = [
                ("!", "Amostra insuficiente",
                 f"Nenhuma IDE atingiu o mínimo de {min_mencoes} menções para comparações de sentimento.")
            ]
        html_insights = "".join(
            f'<article class="insight"><span class="insight-icon">{icone}</span>'
            f'<div><h4>{titulo}</h4><p>{descricao}</p></div></article>'
            for icone, titulo, descricao in itens_insight
        )
        with st.container(border=True):
            st.markdown(
                '<div class="panel-heading">Insights da amostra</div>'
                '<div class="panel-copy">Sinais observados nos filtros atuais, sem extrapolar a amostra.</div>'
                + html_insights,
                unsafe_allow_html=True,
            )

    if len(ok):
        destaque = ok.loc[ok["saldo"].idxmax()]
        resumo_conclusao = (
            f"{escape(str(destaque['ide']))} apresenta o maior saldo observado "
            f"({destaque['saldo']:+.1f} pontos percentuais) entre as {len(ok)} IDEs "
            f"com pelo menos {min_mencoes} menções. Isso é um sinal descritivo, não uma prova "
            "de que as diferenças sejam estatisticamente significativas."
        )
    else:
        resumo_conclusao = (
            f"Nenhuma IDE alcançou o mínimo de {min_mencoes} menções. Reduza o limite nos filtros "
            "para explorar os resultados, sempre considerando a incerteza de amostras pequenas."
        )
    st.markdown(
        '<section class="conclusion"><div><strong>Conclusão da amostra</strong>'
        f'<p>{resumo_conclusao}</p></div>'
        '<div class="conclusion-tag">Dados que ajudam<br>a escolher <span>melhor.</span></div></section>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------- 2. sentimento
with aba_sent:
    if ok.empty:
        st.info(f"Nenhuma IDE chegou a {min_mencoes} comentários. Diminua o mínimo na barra lateral.")
    else:
        ordem_nome = st.radio("Ordenar por", list(ORDENS), horizontal=True)
        o = ok.sort_values(ORDENS[ordem_nome], ascending=False)
        rotulos = [f"{i}  (n={n})" for i, n in zip(o["ide"], o["n_comentarios"])]
        fig = go.Figure()
        for s in est.ORDEM:
            fig.add_trace(go.Bar(
                y=rotulos, x=o[f"pct_{s}"], name=s, orientation="h", marker_color=CORES[s],
                text=[f"{v:.0f}%" if v >= 6 else "" for v in o[f"pct_{s}"]], textposition="inside",
                textfont_color="#fff7f5" if s == "positivo" else COR_TEXTO_GRAFICO,
                hovertemplate="<b>%{y}</b><br>" + s + ": %{x:.1f}%<extra></extra>"))
        fig.update_layout(barmode="stack", title="Sentimento sobre cada IDE")
        fig.update_yaxes(autorange="reversed", automargin=True)
        fig.update_xaxes(title="% dos comentários que citam a IDE", range=[0, 100], automargin=True)
        st.plotly_chart(figura(fig, 160 + 36 * len(o), legenda_inferior=True), width="stretch")

        st.subheader("As diferenças entre IDEs são reais?")
        st.caption("Ponto = % de positivos. Barra escura = intervalo de confiança de 95% (Wilson). "
                   "Barra amarela = intervalo sorteando **vídeos** (mais conservador; só com 5+ vídeos). "
                   "**Barras que se sobrepõem: não dá para afirmar que as IDEs diferem.**")
        mostrar_video = st.toggle("Mostrar intervalo por vídeo (bootstrap)", value=True)
        d = ok.sort_values("pct_positivo", ascending=False).reset_index(drop=True)
        fig = go.Figure()
        y = list(range(len(d)))
        fig.add_trace(go.Scatter(
            x=d["pct_positivo"], y=[i + 0.12 for i in y], mode="markers", name="IC por comentário (Wilson)",
            marker=dict(color=COR_BASE, size=10),
            error_x=dict(type="data", symmetric=False, color=COR_BASE, thickness=3, width=0,
                         array=d["ic_positivo_sup"] - d["pct_positivo"],
                         arrayminus=d["pct_positivo"] - d["ic_positivo_inf"]),
            hovertemplate="%{x:.0f}% positivos<extra></extra>"))
        if mostrar_video and d["ic_video_positivo_inf"].notna().any():
            dv = d.dropna(subset=["ic_video_positivo_inf"])
            fig.add_trace(go.Scatter(
                x=dv["pct_positivo"], y=[i - 0.12 for i in dv.index], mode="markers", name="IC por vídeo (bootstrap)",
                marker=dict(color="#e9c46a", size=10),
                error_x=dict(type="data", symmetric=False, color="#e9c46a", thickness=3, width=0,
                             array=dv["ic_video_positivo_sup"] - dv["pct_positivo"],
                             arrayminus=dv["pct_positivo"] - dv["ic_video_positivo_inf"]),
                hovertemplate="%{x:.0f}% positivos<extra></extra>"))
        fig.update_yaxes(tickmode="array", tickvals=y, ticktext=[f"{i} (n={n})" for i, n in zip(d["ide"], d["n_comentarios"])],
                         autorange="reversed", automargin=True)
        fig.update_xaxes(title="% de comentários positivos", range=[0, 100])
        st.plotly_chart(figura(fig, 160 + 44 * len(d), legenda_inferior=True), width="stretch")

        st.subheader("Tabela")
        tabela = pd.DataFrame({
            "IDE": o["ide"], "Comentários": o["n_comentarios"], "Vídeos": o["n_videos"],
            "% positivo": o["pct_positivo"], "% neutro": o["pct_neutro"], "% negativo": o["pct_negativo"],
            "Saldo": o["saldo"], "Score médio": o["score_medio"], "% citações isoladas": o["pct_isoladas"],
            "IC positivos (95%)": [f"{lo:.0f}–{hi:.0f}%" for lo, hi in zip(o["ic_positivo_inf"], o["ic_positivo_sup"])]})
        st.dataframe(
            tabela, hide_index=True, width="stretch",
            column_config={
                "% positivo": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100),
                "% neutro": st.column_config.NumberColumn(format="%.0f%%"),
                "% negativo": st.column_config.NumberColumn(format="%.0f%%"),
                "Saldo": st.column_config.NumberColumn(format="%+.0f"),
                "Score médio": st.column_config.NumberColumn(format="%.2f"),
                "% citações isoladas": st.column_config.NumberColumn(
                    format="%.0f%%", help="% das menções cujo trecho cita só essa IDE. Quanto menor, mais "
                                          "comparações no meio: leia o sentimento com cuidado.")})
        poucas = r[~r["amostra_suficiente"]]
        if len(poucas):
            st.caption("Fora por ter poucas menções: " + ", ".join(f"{i} ({n})" for i, n in zip(poucas["ide"], poucas["n_comentarios"])))

# ---------------------------------------------------------------- 3. por quê
with aba_porque:
    escolha = st.selectbox("Escolha uma IDE", r["ide"].tolist(),
                           format_func=lambda i: f"{i} ({int(r.loc[r['ide'] == i, 'n_comentarios'].iloc[0])} comentários)")
    sub = m[m["ide"] == escolha]
    linha = r[r["ide"] == escolha].iloc[0]
    a, b, c, d_ = st.columns(4)
    a.metric("Comentários", int(linha["n_comentarios"]), border=True)
    b.metric("Positivo", f"{linha['pct_positivo']:.0f}%", border=True)
    c.metric("Neutro", f"{linha['pct_neutro']:.0f}%", border=True)
    d_.metric("Negativo", f"{linha['pct_negativo']:.0f}%", border=True)
    if not linha["amostra_suficiente"]:
        st.warning(f"Só {int(linha['n_comentarios'])} comentários: leia com cautela.")

    freq_min = st.number_input("Frequência mínima do termo", 1, 20, 2)
    termos = an_ides.termos_por_ide(sub, [escolha], n=10, min_freq=freq_min)
    col_pos, col_neg = st.columns(2)
    for coluna, s, titulo in ((col_pos, "positivo", "👍 Palavras nos comentários positivos"),
                              (col_neg, "negativo", "👎 Palavras nos comentários negativos")):
        t = termos[termos["sentimento"] == s]
        with coluna:
            if t.empty:
                st.caption(f"{titulo}: sem termos com {freq_min}+ ocorrências.")
                continue
            fig = go.Figure(go.Bar(y=t["termo"], x=t["frequencia"], orientation="h", marker_color=CORES[s],
                                   text=t["frequencia"], textposition="outside", cliponaxis=False))
            fig.update_yaxes(autorange="reversed")
            fig.update_layout(title=titulo, showlegend=False)
            st.plotly_chart(figura(fig, 90 + 32 * len(t)), width="stretch")

    st.subheader("Comentários mais curtidos")
    ex_pos, ex_neg = st.columns(2)
    for coluna, s, titulo in ((ex_pos, "positivo", "Positivos"), (ex_neg, "negativo", "Negativos")):
        with coluna:
            st.markdown(f"**{titulo}**")
            top_ex = sub[sub["sentimento"] == s].nlargest(4, "curtidas")
            if top_ex.empty:
                st.caption("Nenhum comentário.")
            for _, l in top_ex.iterrows():
                with st.container(border=True):
                    st.write(l["texto_mencao"])
                    st.caption(f"👍 {l['curtidas']} · score {l['score']:+.2f} · {curto(l['nome_video'], 50)}"
                               + ("" if l["isolada"] else " · cita outra IDE no trecho"))

# ---------------------------------------------------------------- 4. IDE × vídeo
with aba_video:
    st.caption("Cada linha é uma IDE e cada coluna é um vídeo: onde cada IDE aparece e como é tratada.")
    metrica = st.radio("Mostrar", ["Nº de comentários", "Saldo (% positivo − % negativo)"], horizontal=True)
    base = m[m["ide"].isin(ok["ide"] if len(ok) else r["ide"])]
    nomes = base.groupby("video_id")["nome_video"].first()
    cont = base.pivot_table(index="ide", columns="video_id", values="comentario_id", aggfunc="count", fill_value=0)
    cont = cont.loc[[i for i in r["ide"] if i in cont.index]]
    cont.columns = [curto(nomes[c], 34) for c in cont.columns]
    if metrica.startswith("Nº"):
        z, escala, zmid, fmt = cont.where(cont > 0), "Blues", None, "%{z}"
        titulo = "Comentários por IDE e vídeo"
    else:
        celula_min = st.slider("Mínimo de comentários por célula", 1, 10, 3,
                               help="Células com menos comentários ficam vazias: saldo com 1 ou 2 comentários não diz nada.")
        sinal = base.assign(v=base["sentimento"].map({"positivo": 100, "neutro": 0, "negativo": -100}))
        saldo = sinal.pivot_table(index="ide", columns="video_id", values="v", aggfunc="mean")
        saldo = saldo.loc[cont.index]
        saldo.columns = cont.columns
        z, escala, zmid, fmt = saldo.where(cont >= celula_min), "RdYlGn", 0, "%{z:+.0f}"
        titulo = "Saldo por IDE e vídeo"
    fig = go.Figure(go.Heatmap(z=z.values, x=z.columns, y=z.index, colorscale=escala, zmid=zmid, xgap=2, ygap=2,
                               hovertemplate="<b>%{y}</b><br>%{x}<br>" + fmt.replace("%{z", "valor: %{z") + "<extra></extra>",
                               colorbar=dict(title="")))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(tickangle=-45)
    fig.update_layout(title=titulo)
    st.plotly_chart(figura(fig, 260 + 30 * len(z)), width="stretch")

# ---------------------------------------------------------------- 5. comentários
with aba_explorar:
    f1, f2, f3 = st.columns([2, 2, 3])
    sent_sel = f1.multiselect("Sentimento", est.ORDEM, default=est.ORDEM)
    ide_ex = f2.multiselect("IDE", r["ide"].tolist(), placeholder="Todas")
    busca = f3.text_input("Contém o texto", placeholder="ex.: lento, plugin, autocomplete")
    t = m[m["sentimento"].isin(sent_sel)]
    if ide_ex:
        t = t[t["ide"].isin(ide_ex)]
    if busca.strip():
        t = t[t["texto_mencao"].str.contains(busca.strip(), case=False, regex=False, na=False)]
    t = t.sort_values("curtidas", ascending=False)
    st.caption(f"{len(t)} menções")
    mostrar = t[["ide", "sentimento", "score", "curtidas", "nome_video", "texto_mencao", "escopo_texto"]].rename(columns={
        "ide": "IDE", "sentimento": "Sentimento", "score": "Score", "curtidas": "Curtidas", "nome_video": "Vídeo",
        "texto_mencao": "Trecho analisado", "escopo_texto": "Escopo"})
    st.dataframe(mostrar, hide_index=True, width="stretch",
                 column_config={"Score": st.column_config.NumberColumn(format="%+.2f"),
                                "Trecho analisado": st.column_config.TextColumn(width="large")})
    st.download_button("Baixar estas menções (CSV)", mostrar.to_csv(index=False).encode("utf-8-sig"),
                       "mencoes_filtradas.csv", "text/csv")

# ---------------------------------------------------------------- 6. sobre
with aba_sobre:
    st.subheader("Como ler")
    st.markdown(
        "- **Menção** = um comentário que cita a IDE. Se cita só uma, vale o comentário inteiro; se cita várias, "
        "vale a frase (ou o trecho entre vírgulas/\"mas\") em que ela aparece.\n"
        "- **Saldo** = % positivo − % negativo. **Intervalos que se sobrepõem** = não dá para afirmar diferença.\n"
        "- **Citação isolada** = o trecho analisado cita só aquela IDE (sem comparação).")
    st.subheader("Qualidade da detecção")
    e1, e2 = st.columns(2)
    esc = mencoes_all["escopo_texto"].value_counts()
    e1.dataframe(esc.rename_axis("Escopo do texto").rename("Menções").reset_index(), hide_index=True, width="stretch")
    e2.metric("Citações isoladas (todas as menções)", f"{100 * mencoes_all['isolada'].mean():.0f}%", border=True)
    amb = mencoes_all[mencoes_all["ide"].isin(["Cursor", "Atom", "Zed", "Rider"])]
    if len(amb):
        with st.expander("Nomes ambíguos (Cursor, Atom, Zed, Rider): confira se falam da IDE"):
            st.dataframe(amb.groupby("ide").head(5)[["ide", "texto_mencao"]], hide_index=True, width="stretch")
    st.subheader("Limitações")
    st.markdown(
        "- Só entram comentários que **citam o nome** da IDE; IDEs fora do catálogo "
        "(`src/preprocessamento/ides.py`) não aparecem.\n"
        "- O sentimento é do **trecho**, não uma opinião estruturada: reflete também tom, ironia e elogio ao criador. "
        "Em comparações (\"X é melhor que Y\"), o modelo tende a dar o mesmo rótulo às duas.\n"
        "- Poucas menções por IDE e comentários do mesmo vídeo parecidos entre si: use os intervalos de confiança.\n"
        "- Vários vídeos são dos mesmos canais; o público de cada vídeo pode favorecer certas IDEs.\n"
        "- A amostra são os comentários mais recentes de cada vídeo.")
