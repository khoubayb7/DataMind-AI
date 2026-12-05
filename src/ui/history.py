"""Small helpers for session-only conversation history and safe exports."""

from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any, Mapping

import pandas as pd


MAX_HISTORY_ENTRIES = 20
_SPREADSHEET_FORMULA = re.compile(r"^[\s]*[=+\-@]")


def _safe_spreadsheet_text(value: Any) -> Any:
    if isinstance(value, str) and _SPREADSHEET_FORMULA.match(value):
        return "'" + value
    return value


def _dataframe_markdown(dataframe: pd.DataFrame) -> str:
    headers = [str(column).replace("|", "\\|").replace("\n", " ") for column in dataframe.columns]
    rows = [[str(value).replace("|", "\\|").replace("\n", " ") for value in row] for row in dataframe.itertuples(index=False, name=None)]
    if not headers:
        return "Aucune colonne de résultat."
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    return "\n".join(lines)


def new_history_entry(question: str, **fields: Any) -> dict[str, Any]:
    """Build a history item with a timezone-aware timestamp."""
    return {
        "question": question,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **fields,
    }


def append_history_entry(session_state: Any, entry: Mapping[str, Any]) -> None:
    """Append a response and keep only the most recent session items."""
    history = list(session_state.get("ai_history", []))
    history.append(dict(entry))
    session_state["ai_history"] = history[-MAX_HISTORY_ENTRIES:]


def clear_history(session_state: Any) -> None:
    session_state["ai_history"] = []
    session_state.pop("ai_last_response", None)


def dataframe_to_csv(dataframe: pd.DataFrame) -> bytes:
    """Return a UTF-8 CSV, neutralizing text cells that spreadsheet apps execute."""
    safe_frame = dataframe.copy(deep=True)
    safe_frame.columns = [_safe_spreadsheet_text(str(column)) for column in safe_frame.columns]
    for column_position in range(safe_frame.shape[1]):
        for row_position, value in enumerate(safe_frame.iloc[:, column_position].tolist()):
            safe_frame.iat[row_position, column_position] = _safe_spreadsheet_text(value)
    return safe_frame.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")


def analysis_report_markdown(
    *,
    dataset_name: str,
    entry: Mapping[str, Any],
) -> str:
    """Render a downloadable report without local paths or configuration data."""
    lines = [
        "# Rapport d’analyse DataMind AI",
        "",
        f"- Dataset : {dataset_name.replace(chr(92), '/').rsplit('/', 1)[-1]}",
        f"- Date et heure (UTC) : {entry.get('timestamp', 'Non disponible')}",
        f"- Statut : {entry.get('status', 'Non disponible')}",
        "",
        "## Question",
        "",
        str(entry.get("question", "")),
        "",
        "## Explication",
        "",
        str(entry.get("explanation", "")),
        "",
        "## SQL",
        "",
        "```sql",
        str(entry.get("sql") or "Aucune requête SQL exécutée."),
        "```",
        "",
        "## Résultats",
        "",
    ]
    results = entry.get("results")
    if isinstance(results, pd.DataFrame):
        lines.append("Aucune ligne retournée." if results.empty else _dataframe_markdown(results))
    else:
        lines.append("Aucun résultat tabulaire disponible.")

    summary = entry.get("summary")
    if isinstance(summary, Mapping):
        lines.extend(["", "## Synthèse", "", str(summary.get("direct_answer", "")), ""])
        findings = summary.get("main_findings", [])
        lines.extend(f"- {finding}" for finding in findings)
        interpretation = summary.get("interpretation")
        if interpretation:
            lines.extend(["", str(interpretation)])
        limitations = summary.get("limitations", [])
        if limitations:
            lines.extend(["", "### Limites", ""])
            lines.extend(f"- {limitation}" for limitation in limitations)
    elif entry.get("summary_error"):
        lines.extend(["", "## Synthèse", "", str(entry["summary_error"])])
    return "\n".join(lines).rstrip() + "\n"
