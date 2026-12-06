"""Reusable presentation helpers shared by every Streamlit page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.database.duckdb_manager import DuckDBManager
from src.ui.session_state import clear_dataset
from src.ui.theme import PALETTE


# A light, neutral canvas keeps long analytical sessions comfortable. Sage
# accents retain DataMind's identity, while text and data surfaces stay dark
# enough to meet practical contrast needs.
def format_count(value: int) -> str:
    """Format counts with French-style narrow spaces."""
    return f"{int(value):,}".replace(",", "\u202f")


def format_number(value: float, decimals: int = 2) -> str:
    """Format decimal values with French separators."""
    rendered = f"{float(value):,.{decimals}f}"
    return rendered.replace(",", "\u202f").replace(".", ",")


def light_table(dataframe: pd.DataFrame):
    """Give read-only dataframes a consistent, high-contrast table surface."""
    return (
        dataframe.style
        .set_properties(**{"background-color": PALETTE["surface"], "color": PALETTE["text"]})
        .set_table_styles(
            [
                {
                    "selector": "th",
                    "props": [
                        ("background-color", PALETTE["accent_light"]),
                        ("color", PALETTE["accent_dark"]),
                        ("font-weight", "600"),
                        ("text-align", "left"),
                    ],
                },
                {
                    "selector": "caption",
                    "props": [("color", PALETTE["text"]), ("font-weight", "600")],
                },
            ],
            overwrite=False,
        )
    )


def apply_theme() -> None:
    """Apply the shared light SaaS theme using Streamlit's stable UI hooks."""
    st.markdown(
        f"""
        <style>
        :root {{
            color-scheme: light;
            --dm-canvas: {PALETTE['canvas']};
            --dm-surface: {PALETTE['surface']};
            --dm-surface-alt: {PALETTE['surface_alt']};
            --dm-text: {PALETTE['text']};
            --dm-muted: {PALETTE['muted']};
            --dm-border: {PALETTE['border']};
            --dm-accent: {PALETTE['accent']};
            --dm-accent-dark: {PALETTE['accent_dark']};
            --dm-accent-light: {PALETTE['accent_light']};
            --dm-sage: {PALETTE['sage']};
        }}
        .stApp, [data-testid="stAppViewContainer"] {{
            background: var(--dm-canvas);
            color: var(--dm-text);
        }}
        [data-testid="stHeader"] {{ background: rgba(244, 246, 245, .94); }}
        [data-testid="stSidebar"] {{
            background: var(--dm-surface);
            border-right: 1px solid var(--dm-border);
        }}
        [data-testid="stMain"] {{ color: var(--dm-text); }}
        .block-container {{ max-width: 1440px; padding-top: 2rem; padding-bottom: 3.5rem; }}
        .stApp p, .stApp label, .stApp li, .stApp small,
        .stApp [data-testid="stCaptionContainer"],
        .stApp [data-testid="stMarkdownContainer"] {{ color: var(--dm-text); }}
        .stApp [data-testid="stCaptionContainer"] {{ color: var(--dm-muted); }}
        h1, h2, h3, h4, h5, h6 {{ color: var(--dm-accent-dark); letter-spacing: -.025em; }}
        h1 {{ font-size: clamp(1.8rem, 3vw, 2.45rem) !important; font-weight: 700 !important; }}
        a {{ color: var(--dm-accent-dark); text-decoration-color: var(--dm-sage); text-underline-offset: 2px; }}
        code, pre {{ color: var(--dm-accent-dark); background: #EEF2F0; border-radius: 6px; }}

        /* Consistent surfaces for metrics, expandable details, chat and alerts. */
        [data-testid="stMetric"], [data-testid="stExpander"] details,
        [data-testid="stChatMessage"] {{
            background: var(--dm-surface);
            border: 1px solid var(--dm-border);
            border-radius: 12px;
            box-shadow: 0 1px 2px rgba(36, 50, 56, .035);
        }}
        [data-testid="stMetric"] {{ padding: 1rem 1.1rem; min-height: 112px; }}
        [data-testid="stMetricLabel"] {{ color: var(--dm-muted) !important; font-weight: 550; }}
        [data-testid="stMetricValue"] {{ color: var(--dm-accent-dark) !important; font-weight: 700; }}
        [data-testid="stMetricDelta"] {{ color: var(--dm-muted) !important; }}
        [data-testid="stChatMessage"] {{ padding: .9rem 1rem; margin-bottom: .7rem; }}
        [data-testid="stAlert"] {{ border-radius: 10px; }}
        [data-testid="stTabs"] button {{ color: var(--dm-muted); font-weight: 550; }}
        [data-testid="stTabs"] button[aria-selected="true"] {{ color: var(--dm-accent-dark); border-bottom-color: var(--dm-accent); }}

        /* Inputs use white surfaces and visible borders on every page. */
        input:not([type="checkbox"]):not([type="radio"]), textarea,
        [data-baseweb="input"], [data-baseweb="textarea"],
        [data-baseweb="select"] > div {{
            color: var(--dm-text) !important;
            background-color: var(--dm-surface) !important;
            border-color: var(--dm-border) !important;
            border-radius: 8px;
        }}
        input::placeholder, textarea::placeholder {{ color: var(--dm-muted) !important; opacity: .8; }}
        [data-testid="stFileUploaderDropzone"] {{
            background: var(--dm-surface) !important;
            border: 1px dashed #9BB4A6 !important;
            border-radius: 12px;
        }}
        [data-testid="stFileUploaderDropzone"] * {{ color: var(--dm-text) !important; }}

        /* Primary actions always use dark text against a sage/green surface. */
        .stApp button[kind="primary"],
        .stApp [data-testid="stBaseButton-primary"],
        .stApp [data-testid^="stBaseButton-primary"],
        .stApp [data-testid="stFormSubmitButton"] button {{
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            background: var(--dm-accent) !important;
            background-image: none !important;
            border: 1px solid var(--dm-accent) !important;
            border-radius: 8px;
            font-weight: 650;
            transition: background-color .16s ease, border-color .16s ease, transform .16s ease;
        }}
        .stApp button[kind="primary"] *,
        .stApp [data-testid="stBaseButton-primary"] *,
        .stApp [data-testid^="stBaseButton-primary"] *,
        .stApp [data-testid="stFormSubmitButton"] button * {{
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
        }}
        .stApp button[kind="primary"]:hover,
        .stApp [data-testid="stBaseButton-primary"]:hover,
        .stApp [data-testid="stFormSubmitButton"] button:hover {{
            background: var(--dm-accent-dark) !important;
            border-color: var(--dm-accent-dark) !important;
            transform: translateY(-1px);
        }}
        .stApp button[kind="secondary"], .stApp [data-testid="stBaseButton-secondary"] {{
            color: var(--dm-accent-dark) !important;
            background: var(--dm-surface) !important;
            border: 1px solid #B9C9C1 !important;
            border-radius: 8px;
            font-weight: 550;
        }}
        .stApp button[kind="secondary"] *, .stApp [data-testid="stBaseButton-secondary"] * {{ color: var(--dm-accent-dark) !important; }}
        .stApp [data-testid="stChatInputSubmitButton"] {{
            color: #FFFFFF !important;
            background: var(--dm-accent) !important;
            border: 1px solid var(--dm-accent) !important;
            border-radius: 8px;
        }}
        .stApp [data-testid="stChatInputSubmitButton"] svg {{ fill: #FFFFFF !important; }}
        [data-testid="stDataFrame"], [data-testid="stDataEditor"] {{
            border: 1px solid var(--dm-border);
            border-radius: 10px;
            overflow: hidden;
        }}
        :focus-visible {{ outline: 2px solid var(--dm-accent) !important; outline-offset: 2px; }}

        /* Small reusable HTML components emitted by the helpers below. */
        .dm-page-heading {{ margin: 0 0 .3rem; color: var(--dm-accent-dark); font-size: clamp(1.85rem, 3vw, 2.45rem); font-weight: 720; letter-spacing: -.035em; }}
        .dm-page-description {{ color: var(--dm-muted) !important; margin: 0 0 .65rem; max-width: 850px; font-size: 1rem; line-height: 1.55; }}
        .dm-eyebrow {{ color: var(--dm-accent) !important; text-transform: uppercase; letter-spacing: .1em; font-size: .72rem; font-weight: 700; margin: 0 0 .35rem; }}
        .dm-empty-state {{ padding: 1.1rem 1.25rem; background: var(--dm-surface); border: 1px solid var(--dm-border); border-left: 4px solid var(--dm-sage); border-radius: 10px; }}
        .dm-empty-state strong {{ display: block; color: var(--dm-accent-dark); margin-bottom: .2rem; }}
        .dm-empty-state span {{ color: var(--dm-muted); line-height: 1.5; }}
        @media (max-width: 720px) {{
            .block-container {{ padding: 1rem .8rem 2rem; }}
            [data-testid="stMetric"] {{ padding: .8rem; min-height: 96px; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, description: str, *, eyebrow: str = "DATAMIND AI") -> None:
    """Render a consistent title hierarchy at the top of a page."""
    st.markdown(
        f'<p class="dm-eyebrow">{eyebrow}</p><h1 class="dm-page-heading">{title}</h1>'
        f'<p class="dm-page-description">{description}</p>',
        unsafe_allow_html=True,
    )


def section_header(title: str, description: str | None = None) -> None:
    """Render a concise section title and optional context line."""
    st.subheader(title)
    if description:
        st.caption(description)


def empty_state(title: str, description: str) -> None:
    """Explain an empty or unavailable view without exposing technical details."""
    st.markdown(
        f'<div class="dm-empty-state"><strong>{title}</strong><span>{description}</span></div>',
        unsafe_allow_html=True,
    )


def render_sidebar_status() -> None:
    """Show the current dataset and its session-scoped controls in navigation."""
    with st.sidebar:
        st.markdown("### DataMind AI")
        st.caption("Espace d’analyse exploratoire")
        st.divider()
        dataframe = st.session_state.get("active_dataframe")
        if dataframe is None:
            st.info("Aucun fichier n’est chargé.")
            st.caption("Importez un CSV ou un classeur Excel pour commencer.")
        else:
            st.success("Jeu de données prêt")
            st.caption(str(st.session_state.get("dataset_name", "Fichier importé")))
            st.caption(f"{format_count(len(dataframe))} lignes · {format_count(len(dataframe.columns))} colonnes")
        if dataframe is not None:
            st.divider()
            if st.button(
                "Effacer les données de la session",
                width="stretch",
                help="Efface le fichier chargé, les transformations et l’historique de cette session.",
            ):
                st.session_state["confirm_dataset_reset"] = True
            if st.session_state.get("confirm_dataset_reset", False):
                st.warning("Le fichier, ses transformations et l’historique seront effacés de cette session.")
                confirmed = st.checkbox("Je confirme l’effacement", key="confirm_dataset_reset_checkbox")
                confirm_col, cancel_col = st.columns(2)
                if confirm_col.button("Confirmer", disabled=not confirmed, width="stretch"):
                    clear_dataset(st.session_state)
                    st.rerun()
                if cancel_col.button("Annuler", width="stretch"):
                    st.session_state.pop("confirm_dataset_reset", None)
                    st.session_state.pop("confirm_dataset_reset_checkbox", None)
                    st.rerun()
