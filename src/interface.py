"""Estilos compartilhados da interface Streamlit."""
import streamlit as st

CORES_SENTIMENTO = {"positivo": "#157750", "neutro": "#f15a24", "negativo": "#e9cbd1", "sem classificação": "#b9a6c8", "indefinido": "#b9a6c8"}


def aplicar_estilos():
    st.markdown("""
    <style>
    :root {
        --wine-950: #23040d;
        --wine-900: #310713;
        --wine-800: #4a0b1d;
        --wine-700: #79122d;
        --wine-highlight: #4b0d1d;
        --wine-sidebar-top: #390916;
        --wine-sidebar-mid: #26050e;
        --wine-sidebar-bottom: #1d030a;
        --wine-border: #713244;
        --orange: #f15a24;
        --orange-deep: #bd3b19;
        --red-deep: #b92b1d;
        --paper: #fff7f5;
        --paper-border: #ead8dc;
        --ink: #3e1020;
        --ink-muted: #765a62;
        --text-primary: #f5e9e9;
        --text-secondary: #d6c3c7;
        --text-muted: #bfa8ae;
        --orange-rgb: 241, 90, 36;
    }
    
    .stApp, [data-testid="stAppViewContainer"] {
        background: radial-gradient(ellipse at 82% 0%, var(--wine-highlight) 0, var(--wine-950) 48rem);
        color: var(--text-primary);
    }
    [data-testid="stMain"] { color: var(--text-primary); }
    [data-testid="stMain"] h1,
    [data-testid="stMain"] h2,
    [data-testid="stMain"] h3,
    [data-testid="stMain"] h4 { color: var(--text-primary); }
    [data-testid="stMain"] [data-testid="stMarkdownContainer"],
    [data-testid="stMain"] [data-testid="stWidgetLabel"] {
        color: var(--text-primary);
    }
    [data-testid="stMain"] [data-testid="stCaptionContainer"] {
        color: var(--text-muted);
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stSidebar"] {
        background: linear-gradient(165deg, var(--wine-sidebar-top) 0%, var(--wine-sidebar-mid) 68%,
            var(--wine-sidebar-bottom) 100%);
        border-right: 1px solid rgba(var(--orange-rgb), .28);
    }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: var(--text-primary) !important;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"],
    [data-testid="stSidebar"] label {
        color: var(--text-primary);
    }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: var(--text-secondary);
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary,
    [data-testid="stSidebar"] [data-testid="stExpander"] button {
        color: var(--text-primary);
    }
    .main .block-container { max-width: 1600px; padding-top: 2rem; padding-bottom: 3rem; }
    [data-testid="stMetric"] {
        background: linear-gradient(145deg, rgba(117, 18, 45, .78), rgba(61, 8, 24, .88));
        border: 1px solid rgba(var(--orange-rgb), .27);
        border-radius: 15px;
        padding: 1rem 1.2rem;
        min-height: 112px;
    }
    [data-testid="stMetricLabel"] { color: var(--text-secondary) !important; }
    [data-testid="stMetricValue"] { color: var(--text-primary) !important; }
    [data-testid="stMetricDelta"] [data-testid="stMarkdownContainer"],
    [data-testid="stMetricDelta"] [data-testid="stMarkdownContainer"] * {
        color: #FF5722 !important;
        font-weight: 700 !important;
    }
    [data-testid="stMetricDelta"] [data-testid="stMarkdownContainer"]::selection,
    [data-testid="stMetricDelta"] [data-testid="stMarkdownContainer"] *::selection {
        background: #FF5722;
        color: #FFFFFF !important;
    }
    [data-testid="stTabs"] [role="tab"] {
        color: var(--text-secondary);
        border-radius: 10px 10px 0 0;
    }
    [data-testid="stTabs"] [role="tab"] [data-testid="stMarkdownContainer"] p {
        display: flex;
        align-items: center;
        gap: .4rem;
        margin: 0;
    }
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
        color: var(--text-primary);
        border-bottom-color: var(--orange);
        background-color: rgba(var(--orange-rgb), .1);
    }
    [data-testid="stTabs"] [role="tab"]:hover,
    [data-testid="stTabs"] [role="tab"]:focus-visible {
        color: var(--text-primary);
    }
    [data-testid="stTabs"] [role="tab"]:focus-visible {
        outline: 2px solid var(--orange);
        outline-offset: 2px;
    }
    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div {
        background-color: var(--paper);
        border-color: #b98594;
        color: var(--ink);
    }
    [data-baseweb="select"] input,
    [data-baseweb="input"] input {
        color: var(--ink) !important;
        -webkit-text-fill-color: var(--ink);
    }
    [data-baseweb="select"] input::placeholder,
    [data-baseweb="input"] input::placeholder {
        color: var(--ink-muted) !important;
        -webkit-text-fill-color: var(--ink-muted);
    }
    [data-baseweb="tag"] {
        background-color: #ead8dc;
        color: var(--ink);
    }
    [data-baseweb="tag"] * { color: var(--ink) !important; }
    [data-testid="stSlider"] [data-testid="stThumbValue"] {
        color: var(--text-primary);
        background-color: var(--wine-700);
    }
    [data-baseweb="select"] > div:focus-within,
    [data-baseweb="input"] > div:focus-within,
    [data-baseweb="select"] input:focus-visible,
    [data-baseweb="input"] input:focus-visible {
        outline: 2px solid var(--orange);
        outline-offset: 1px;
    }
    [data-baseweb="popover"] {
        background-color: var(--paper);
        border: 1px solid var(--paper-border);
    }
    [role="listbox"] { background-color: var(--paper); }
    [role="option"] {
        background-color: var(--paper);
        color: var(--ink);
    }
    [role="option"]:hover,
    [role="option"][aria-selected="true"] {
        background-color: #ead8dc;
        color: var(--ink);
    }
    button:disabled {
        background-color: #5a2635;
        border-color: var(--wine-border);
        color: var(--text-secondary);
        opacity: 1;
        cursor: not-allowed;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--paper);
        border-color: var(--paper-border);
        border-radius: 15px;
        color: var(--ink);
    }
    [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMarkdownContainer"],
    [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stCaptionContainer"],
    [data-testid="stVerticalBlockBorderWrapper"] label,
    [data-testid="stVerticalBlockBorderWrapper"] h1,
    [data-testid="stVerticalBlockBorderWrapper"] h2,
    [data-testid="stVerticalBlockBorderWrapper"] h3 {
        color: var(--ink);
    }
    [data-testid="stDataFrame"], [data-testid="stTable"] { color: var(--ink); }
    [data-testid="stCaptionContainer"] { opacity: 1 !important; }
    [data-testid="stAlert"] { border-radius: 12px; }
    [data-testid="stAlert"] [data-testid="stMarkdownContainer"],
    [data-testid="stAlert"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stAlert"] [data-testid="stMarkdownContainer"] li { color: #3e1020 !important; }
    [data-testid="stMain"] [data-testid="stCaptionContainer"] p,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #d6c3c7 !important; }
    button[kind="primary"], [data-testid="stDownloadButton"] button {
        background: linear-gradient(100deg, var(--orange-deep), var(--red-deep));
        border: 0;
        color: var(--text-primary);
        border-radius: 9px;
    }
    button:focus-visible,
    [data-testid="stDownloadButton"] button:focus-visible {
        outline: 2px solid var(--orange);
        outline-offset: 2px;
    }
    .brand {
        padding: .8rem .25rem 1.1rem;
        border-bottom: 1px solid rgba(var(--orange-rgb), .28);
        margin-bottom: .5rem;
    }
    .brand-mark {
        display: inline-flex;
        width: 52px;
        height: 48px;
        align-items: center;
        justify-content: center;
        border: 2px solid var(--text-primary);
        border-right-color: var(--orange);
        border-radius: 13px 13px 13px 4px;
        color: var(--orange);
        font: 800 17px ui-monospace, monospace;
        margin-bottom: .8rem;
    }
    .brand-name { color: var(--text-primary); font: 700 1.45rem Georgia, serif; line-height: 1.1; }
    .brand-name em { color: var(--orange); font: italic 800 1.6rem Arial, sans-serif; }
    .brand-description { color: var(--text-secondary); font-size: .82rem; line-height: 1.5; margin-top: .7rem; }
    .section-label {
        color: #ff9a72;
        font-size: .7rem;
        font-weight: 750;
        letter-spacing: .14em;
        text-transform: uppercase;
        margin-bottom: .45rem;
    }
    .hero {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: clamp(1rem, 2vw, 2rem);
        padding: .6rem 0 1.5rem;
    }
    .hero-copy { flex: 1 1 560px; max-width: 760px; min-width: 0; }
    .hero h1 {
        color: var(--text-primary);
        font: 700 clamp(2.4rem, 5vw, 4.5rem)/.98 Georgia, serif;
        letter-spacing: -.04em;
        margin: .25rem 0 .9rem;
    }
    .hero h1 span { color: var(--orange); font: 800 .98em Arial, sans-serif; }
    .hero p { color: var(--text-secondary); font-size: 1.04rem; line-height: 1.55; margin: 0; max-width: 690px; }
    .hero-visual {
        display: grid;
        grid-template-columns: minmax(0, 245px) minmax(0, 1fr);
        align-items: center;
        gap: 1rem;
        flex: 0 1 532px;
        min-width: 0;
    }
    .hero-art {
        position: relative;
        width: 100%;
        min-height: 142px;
        padding: .85rem 1rem;
        border: 1px solid rgba(241, 90, 36, .4);
        border-radius: 14px;
        background: linear-gradient(145deg, rgba(116, 17, 44, .75), rgba(46, 5, 17, .85));
        box-shadow: 0 18px 40px rgba(0, 0, 0, .18);
        color: var(--text-secondary);
        font: .78rem/1.8 ui-monospace, SFMono-Regular, Menlo, monospace;
    }
    .hero-art-header {
        display: flex;
        align-items: center;
        gap: .35rem;
        padding-bottom: .45rem;
        margin-bottom: .55rem;
        border-bottom: 1px solid rgba(214, 195, 199, .16);
        color: var(--text-secondary);
        font-size: .68rem;
    }
    .hero-art-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--orange); }
    .hero-art-dot:nth-child(2) { background: #b94a5f; }
    .hero-art-dot:nth-child(3) { background: #765a62; }
    .hero-art-filename { margin-left: .3rem; }
    .hero-art-code { display: block; white-space: normal; }
    .hero-art .hero-art-code {
        background: transparent !important;
        color: var(--text-secondary) !important;
        font: inherit;
    }
    .hero-art strong { color: var(--text-primary); font-weight: 600; }
    .hero-art .orange { color: var(--orange); }
    .hero-illustration {
        display: block;
        width: 100%;
        height: auto;
        max-width: 285px;
        overflow: visible;
        filter: drop-shadow(0 10px 24px rgba(0, 0, 0, .2));
        pointer-events: none;
    }
    .panel-heading {
        color: #FFFFFF !important;
        font: 700 1.2rem Georgia, serif;
        font-weight: 700 !important;
        margin: 0 0 .2rem;
    }
    .panel-copy { color: var(--ink-muted); font-size: .88rem; line-height: 1.45; margin-bottom: .7rem; }
    .insight {
        display: flex;
        align-items: flex-start;
        gap: .8rem;
        padding: .9rem 0;
        border-top: 1px solid #d9c3c9;
    }
    .insight:first-of-type { border-top: 0; }
    .insight-icon {
        display: flex; flex: 0 0 40px; height: 40px; align-items: center; justify-content: center;
        border-radius: 50%; background: var(--wine-700); color: var(--text-primary);
        font-size: 1.15rem; font-weight: 700;
    }
    .insight:nth-of-type(3) .insight-icon { background: var(--orange); color: var(--ink); }
    .insight h4 { color: #FFFFFF !important; font-size: .94rem; line-height: 1.35; margin: 0 0 .25rem; }
    .insight p { color: #FFFFFF !important; font-size: .84rem; line-height: 1.5; margin: 0; }
    [data-testid="stVerticalBlockBorderWrapper"]:has(.insight) {
        background: linear-gradient(145deg, var(--wine-900), var(--wine-950));
        border-color: var(--wine-border);
    }
    [data-testid="stVerticalBlockBorderWrapper"]:has(.insight) .panel-copy {
        color: var(--text-secondary);
    }
    .conclusion {
        display: flex; justify-content: space-between; align-items: center; gap: 2rem;
        padding: 1.1rem 1.35rem; border: 1px solid rgba(var(--orange-rgb), .32);
        border-radius: 14px; background: linear-gradient(110deg, var(--wine-800), #300713);
    }
    .conclusion strong { color: var(--text-primary); font: 700 1.1rem Georgia, serif; }
    .conclusion p { color: var(--text-secondary); margin: .4rem 0 0; font-size: .9rem; }
    .conclusion-tag { color: var(--text-primary); font: italic 700 1.2rem Georgia, serif; max-width: 220px; }
    .conclusion-tag span { color: var(--orange); }
    @media (max-width: 1250px) {
        .hero { flex-wrap: wrap; }
        .hero-copy { flex-basis: 100%; }
        .hero-visual { width: min(100%, 560px); flex-basis: min(100%, 560px); margin-left: auto; }
    }
    @media (max-width: 850px) {
        .conclusion { align-items: flex-start; flex-direction: column; gap: .8rem; }
    }
    @media (max-width: 520px) {
        .hero-visual { grid-template-columns: minmax(0, 1fr); max-width: 360px; margin: 0 auto; }
        .hero-art { max-width: 245px; justify-self: center; }
        .hero-illustration { max-width: 280px; justify-self: center; }
    }
    </style>
    """, unsafe_allow_html=True)


def tema_grafico_escuro(fig):
    """Tema explícito para preservar contraste também nos eixos."""
    fig.update_layout(template="plotly_dark", paper_bgcolor="#310713", plot_bgcolor="#310713", font=dict(color="#f5e9e9", family="Arial, sans-serif"))
    fig.update_xaxes(tickfont=dict(color="#f5e9e9"), title_font=dict(color="#f5e9e9"), gridcolor="#713244")
    fig.update_yaxes(tickfont=dict(color="#f5e9e9"), title_font=dict(color="#f5e9e9"), gridcolor="#713244")
    return fig
