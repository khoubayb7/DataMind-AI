"""DataMind AI multipage Streamlit entry point."""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="DataMind AI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)
pages = {
    "Espace d’analyse": [
        st.Page("pages/0_Accueil.py", title="Accueil / Import", icon="🏠", default=True),
        st.Page("pages/1_Dashboard.py", title="Dashboard", icon="📈"),
        st.Page("pages/2_Data_Profiling.py", title="Data Profiling", icon="🔎"),
        st.Page("pages/3_Data_Cleaning.py", title="Data Cleaning", icon="🧹"),
        st.Page("pages/4_AI_Assistant.py", title="AI Assistant", icon="💬"),
    ]
}

st.navigation(pages, position="sidebar").run()
