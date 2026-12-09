import streamlit as st


paginas = [
    st.Page(
        "app.py",
        title="Etapa 1 — Análise de sentimentos",
        icon=":material/analytics:",
        default=True,
    ),
    st.Page(
        "app_etapa2.py",
        title="Etapa 2 — Análise semântica",
        icon=":material/hub:",
        url_path="Etapa_2",
    ),
    st.Page("app_etapa3.py", title="Etapa 3 — Áudio e vídeo", icon=":material/movie:", url_path="Etapa_3"),
]

pagina = st.navigation(paginas, position="sidebar")
pagina.run()
