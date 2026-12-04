"""Interactive, schema-grounded Text-to-SQL assistant."""

from __future__ import annotations

import streamlit as st

from src.ai.llm_engine import LLMConfigurationError, LLMError, create_llm_engine
from src.ai.text_to_sql import AssistantStatus, TextToSQLError, TextToSQLService
from src.database.duckdb_manager import DuckDBManager


st.set_page_config(page_title="DataMind AI — Assistant", layout="wide")
st.title("Assistant IA — Text-to-SQL")
st.caption("Les réponses analytiques proviennent de requêtes DuckDB validées sur le schéma actif.")

manager = st.session_state.get("duckdb_manager")
dataframe = st.session_state.get("active_dataframe")
if not isinstance(manager, DuckDBManager) or dataframe is None:
    st.info("Importez d’abord un fichier depuis la page d’accueil.")
    st.stop()

try:
    model = create_llm_engine()
except LLMConfigurationError as error:
    st.warning(str(error))
    st.caption("Copiez .env.example vers .env et renseignez GROQ_API_KEY pour activer les questions en langage naturel.")
    st.stop()

question = st.text_area(
    "Votre question sur le dataset",
    placeholder="Ex. Quel est le montant moyen des subventions ?",
    max_chars=2_000,
)
if st.button("Analyser", type="primary", disabled=not question.strip()):
    try:
        response = TextToSQLService(manager, dataframe, model).ask(question)
        if response.status == AssistantStatus.READY:
            st.success(response.explanation)
            with st.expander("Requête DuckDB validée", expanded=True):
                st.code(response.sql or "", language="sql")
            if response.results is not None:
                st.dataframe(response.results, use_container_width=True, hide_index=True)
        elif response.status == AssistantStatus.CLARIFICATION_NEEDED:
            st.info(response.explanation)
            st.write(response.clarification_question)
        elif response.status == AssistantStatus.VALIDATION_REJECTED:
            st.error(response.explanation)
            st.caption("Cette requête n’a pas été exécutée.")
        else:
            st.info(response.explanation)
    except (LLMError, TextToSQLError) as error:
        st.error(str(error))
