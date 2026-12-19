import html
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

from action_extractor import GROUNDING_MARKER, MAX_CHUNKS, extract_clinical_actions
from doc_parser import extract_text
from ui_components import flatten_html, ico_wrap

COLUMNS = [
    "verified",
    "category",
    "item",
    "value_or_dose",
    "timing_or_frequency",
    "confidence",
    "source_snippet",
    "notes",
]

# Light tones so text stays readable on the dark theme.
CATEGORY_COLORS = {
    "medication": "#2dd4bf",
    "lab": "#60a5fa",
    "appointment": "#c4b5fd",
    "lifestyle": "#4ade80",
}

CONF_COLORS = {
    "high": ("#6ee7b7", "rgba(52, 211, 153, 0.14)"),
    "medium": ("#fcd34d", "rgba(251, 191, 36, 0.14)"),
    "low": ("#fda4af", "rgba(251, 113, 133, 0.16)"),
}

CONF_RANK = {"low": 0, "medium": 1, "high": 2}
STEPS = ["Upload", "Extract", "Review", "Export"]


# ============================== data helpers ==============================
def _normalize_export_df(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in COLUMNS:
        if col not in out.columns:
            out[col] = False if col == "verified" else ""
    out = out[COLUMNS]
    out["verified"] = out["verified"].fillna(False).astype(bool)
    for col in [c for c in COLUMNS if c != "verified"]:
        out[col] = out[col].fillna("").astype(str)
    return out


def _is_flagged(notes: str) -> bool:
    """Row failed the extractor's fact-check (quote or number not found in the document)."""
    return GROUNDING_MARKER in str(notes)


def _review_order(df: pd.DataFrame) -> pd.DataFrame:
    """Rows that need a human first: unverified, then fact-check failures, then lowest confidence."""
    if df.empty:
        return df
    key = df.assign(
        _v=df["verified"],
        _f=df["notes"].map(_is_flagged),
        _c=df["confidence"].str.lower().map(CONF_RANK).fillna(1),
    )
    key = key.sort_values(["_v", "_f", "_c"], ascending=[True, False, True], kind="stable")
    return key[COLUMNS]


# ============================== HTML builders (pure, easy to test) ==============================
def _stepper_html(step: int) -> str:
    """step: 1..4 = current step; 5 = everything done."""
    items = []
    for i, label in enumerate(STEPS, start=1):
        state = "done" if i < step else "now" if i == step else ""
        mark = "&#10003;" if state == "done" else str(i)
        items.append(f'<div class="ms-stp {state}"><b>{mark}</b>{label}</div>')
    return f'<div class="ms-stepper">{"".join(items)}</div>'


def _kpi_html(total: int, verified: int, needs_review: int, flagged: int, pct: int) -> str:
    review_cls = "bad" if flagged else "warn" if needs_review else "good"
    return flatten_html(
        f"""
        <div class="ms-kpis">
        <div class="ms-kpi"><b>{total}</b><span>Total actions</span></div>
        <div class="ms-kpi good"><b>{verified}</b><span>Verified by you</span></div>
        <div class="ms-kpi {review_cls}"><b>{needs_review}</b><span>Need review{f" ({flagged} fact-check flags)" if flagged else ""}</span></div>
        <div class="ms-kpi"><b>{pct}%</b><span>Progress</span></div>
        </div>
        <div class="ms-bar"><i style="width:{pct}%"></i></div>
        """
    )


def _card_html(row) -> str:
    cat = str(row["category"]).lower()
    conf = str(row["confidence"]).lower()
    accent = CATEGORY_COLORS.get(cat, "#2dd4bf")
    conf_fg, conf_bg = CONF_COLORS.get(conf, ("#cbd5e1", "rgba(148, 163, 184, 0.14)"))
    verified = bool(row["verified"])
    verified_tag = "VERIFIED" if verified else "PENDING"
    verified_fg = "#6ee7b7" if verified else "#94a3b8"
    flagged = _is_flagged(row["notes"])

    esc = lambda k: html.escape(str(row[k]))  # noqa: E731  (LLM output is untrusted: always escape)
    meta_parts = [p for p in [esc("value_or_dose"), esc("timing_or_frequency")] if p]
    meta_html = f'<div class="ms-action-meta">{" &bull; ".join(meta_parts)}</div>' if meta_parts else ""
    notes_html = f'<div class="ms-action-meta"><strong>Note:</strong> {esc("notes")}</div>' if esc("notes") else ""
    snippet_html = (
        f'<div class="ms-action-quote">&ldquo;{esc("source_snippet")}&rdquo;</div>' if esc("source_snippet") else ""
    )
    flag_badge = (
        '<span class="ms-badge ms-badge-flag" style="margin-left: 4px;">check source</span>' if flagged else ""
    )

    return flatten_html(
        f"""
        <div class="ms-action-card{" flag" if flagged else ""}" style="border-left: 4px solid {accent};">
        <div class="ms-action-top">
        <div>
        <span class="ms-badge" style="color: {accent}; background: {accent}1f;">{esc("category")}</span>
        <span class="ms-badge" style="color: {conf_fg}; background: {conf_bg}; margin-left: 4px;">{html.escape(conf)} conf</span>
        {flag_badge}
        </div>
        <span class="ms-badge" style="color: {verified_fg}; border: 1px solid {verified_fg}55;">{verified_tag}</span>
        </div>
        <div class="ms-action-title">{esc("item")}</div>
        {meta_html}
        {notes_html}
        {snippet_html}
        </div>
        """
    )


def _empty_state_html() -> str:
    return flatten_html(
        f"""
        <div class="ms-grid-3">
        <div class="ms-card">{ico_wrap("activity")}<div class="ms-card-kicker">Lab reports</div><h3>Values become lab rows</h3>
        <p>Each result with its printed value, unit and reference range turns into a row you can check.</p></div>
        <div class="ms-card">{ico_wrap("calc")}<div class="ms-card-kicker">Prescriptions</div><h3>Doses become medication rows</h3>
        <p>Drug, dose and frequency are pulled out exactly as written. Numbers are cross-checked against the source text.</p></div>
        <div class="ms-card">{ico_wrap("file")}<div class="ms-card-kicker">Discharge summaries</div><h3>Advice becomes action items</h3>
        <p>Follow-up appointments and lifestyle instructions are listed so nothing is missed.</p></div>
        </div>
        <div class="ms-privacy">Only digital PDFs and .txt files with selectable text are supported. Scanned images need OCR, which is not included yet.</div>
        """
    )


# ============================== page ==============================
def render_medisync_view() -> None:
    st.markdown(
        """
<div class="ms-report-banner">
<h2>Report Verification Studio</h2>
<p>Upload a patient PDF or TXT document, extract structured clinical actions, review them interactively, and export verified JSON or CSV.</p>
</div>
""",
        unsafe_allow_html=True,
    )

    step_slot = st.empty()  # filled after we know what happened in this run

    with st.container(border=True):
        c_up, c_btn = st.columns([3.0, 1.1], vertical_alignment="bottom")
        with c_up:
            uploaded = st.file_uploader(
                "Patient Document (PDF or TXT)",
                type=["pdf", "txt"],
                key="medisync_uploader",
            )
        with c_btn:
            extract_clicked = st.button(
                "Extract Action Plan",
                type="primary",
                disabled=(uploaded is None),
                use_container_width=True,
            )
    st.markdown(
        '<div class="ms-privacy">The document text is sent to the Groq API to extract the action plan. '
        "Only upload documents you are allowed to share.</div>",
        unsafe_allow_html=True,
    )

    def show_step(all_verified: bool = False) -> None:
        if uploaded is None:
            step = 1
        elif "medisync_df" not in st.session_state:
            step = 2
        else:
            step = 5 if all_verified else 3
        step_slot.markdown(_stepper_html(step), unsafe_allow_html=True)

    if uploaded is None:
        show_step()
        st.markdown(_empty_state_html(), unsafe_allow_html=True)
        return

    file_id = f"{uploaded.name}:{uploaded.size}"
    if st.session_state.get("medisync_file_id") != file_id:
        st.session_state["medisync_file_id"] = file_id
        for key in (
            "medisync_df",
            "medisync_summary",
            "medisync_raw_text",
            "medisync_warning",
            "medisync_truncated",
        ):
            st.session_state.pop(key, None)

    if extract_clicked:
        try:
            with st.spinner("Reading document..."):
                doc = extract_text(uploaded.getvalue(), uploaded.name)

            st.session_state["medisync_raw_text"] = doc["text"]
            st.session_state["medisync_warning"] = doc["warning"]

            if doc["is_empty_or_scanned"]:
                st.session_state.pop("medisync_df", None)
                st.session_state.pop("medisync_summary", None)
            else:
                with st.spinner("Extracting and fact-checking actions..."):
                    result, truncated = extract_clinical_actions(doc["text"])
                rows = [action.model_dump() for action in result.actions]
                st.session_state["medisync_df"] = (
                    pd.DataFrame(rows, columns=COLUMNS)
                    if rows
                    else pd.DataFrame(columns=COLUMNS)
                )
                st.session_state["medisync_summary"] = result.patient_summary
                st.session_state["medisync_truncated"] = truncated
        except Exception as exc:
            st.error(f"Extraction failed: {exc}")

    show_step()

    if st.session_state.get("medisync_warning"):
        st.warning(st.session_state["medisync_warning"])

    if st.session_state.get("medisync_truncated"):
        st.warning(
            f"This document is very long. Only the first {MAX_CHUNKS * 12000:,} characters were analysed."
        )

    raw_text = st.session_state.get("medisync_raw_text")
    if raw_text:
        with st.expander("View Extracted Raw Text", expanded=False):
            with st.container(height=250, border=True):
                st.text(raw_text)

    if "medisync_df" not in st.session_state:
        return

    summary = st.session_state.get("medisync_summary", "")
    if summary:
        st.markdown(
            flatten_html(
                f"""
                <div class="ms-card" style="height:auto">
                <div class="ms-card-kicker" style="margin-top:0">Document summary</div>
                <p style="color:inherit">{html.escape(summary)}</p>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    st.write("")
    kpi_slot = st.empty()  # filled below so the numbers reflect live edits
    tab_table, tab_cards, tab_export = st.tabs(
        ["Verification Table", "Action Cards", "Export & JSON Preview"]
    )

    with tab_table:
        st.caption(
            "Edit any cell, add or delete rows, and tick Verified once you have checked a row against the source."
        )
        edited_df = st.data_editor(
            st.session_state["medisync_df"],
            num_rows="dynamic",
            use_container_width=True,
            height=380,
            key=f"medisync_editor_{file_id}",
            column_config={
                "verified": st.column_config.CheckboxColumn(
                    "Verified", default=False, help="Tick only after you checked this row yourself."
                ),
                "category": st.column_config.SelectboxColumn(
                    "Category",
                    options=["medication", "lab", "appointment", "lifestyle"],
                    required=True,
                ),
                "item": st.column_config.TextColumn("Item", required=True),
                "value_or_dose": st.column_config.TextColumn("Value / Dose"),
                "timing_or_frequency": st.column_config.TextColumn("Timing / Frequency"),
                "confidence": st.column_config.SelectboxColumn(
                    "Confidence",
                    options=["high", "medium", "low"],
                    default="medium",
                    help="Rows that fail the fact-check are forced to low.",
                ),
                "source_snippet": st.column_config.TextColumn("Source Snippet"),
                "notes": st.column_config.TextColumn("Notes"),
            },
        )
        clean_df = _normalize_export_df(edited_df)

    total_rows = len(clean_df)
    verified_rows = int(clean_df["verified"].sum()) if total_rows else 0
    unverified = ~clean_df["verified"] if total_rows else clean_df["verified"]
    needs_review = int((unverified & (clean_df["confidence"] != "high")).sum()) if total_rows else 0
    flagged_rows = int((unverified & clean_df["notes"].map(_is_flagged)).sum()) if total_rows else 0
    progress_pct = int((verified_rows / total_rows) * 100) if total_rows else 0

    kpi_slot.markdown(
        _kpi_html(total_rows, verified_rows, needs_review, flagged_rows, progress_pct),
        unsafe_allow_html=True,
    )
    show_step(all_verified=bool(total_rows) and verified_rows == total_rows)

    if flagged_rows:
        st.warning(
            f"{flagged_rows} row(s) contain a quote or number that could not be found in the document. "
            "They are listed first in Action Cards: check them against the source before verifying."
        )

    with tab_cards:
        filter_cat = st.multiselect(
            "Filter by category",
            options=["medication", "lab", "appointment", "lifestyle"],
            default=["medication", "lab", "appointment", "lifestyle"],
            key=f"medisync_cat_filter_{file_id}",
        )
        filtered_df = (
            clean_df[clean_df["category"].isin(filter_cat)]
            if filter_cat
            else clean_df.iloc[0:0]
        )
        st.caption("Sorted for review: unverified first, fact-check flags next, then lowest confidence.")
        _render_action_cards(_review_order(filtered_df))

    with tab_export:
        verified_only = st.checkbox(
            "Export verified rows only", value=False, key=f"medisync_ver_only_{file_id}"
        )
        export_df = clean_df[clean_df["verified"]] if verified_only else clean_df

        payload = {
            "source_file": uploaded.name,
            "exported_at_utc": datetime.now(timezone.utc).isoformat(),
            "verified_only": verified_only,
            "patient_summary": summary,
            "actions": export_df.to_dict(orient="records"),
        }
        payload_json = json.dumps(payload, indent=2)
        stem = Path(uploaded.name).stem or "medisync_action_plan"

        col_json, col_csv = st.columns(2)
        col_json.download_button(
            label="Download JSON",
            data=payload_json.encode("utf-8"),
            file_name=f"{stem}_action_plan.json",
            mime="application/json",
            disabled=export_df.empty,
            use_container_width=True,
        )
        col_csv.download_button(
            label="Download CSV",
            data=export_df.to_csv(index=False).encode("utf-8"),
            file_name=f"{stem}_action_plan.csv",
            mime="text/csv",
            disabled=export_df.empty,
            use_container_width=True,
        )

        st.markdown("**Live JSON Preview**")
        with st.container(height=280, border=True):
            st.code(payload_json, language="json")


def _render_action_cards(clean_df: pd.DataFrame) -> None:
    if clean_df.empty:
        st.info("No clinical actions found in the table.")
        return

    with st.container(height=420, border=True):
        for _, row in clean_df.iterrows():
            st.markdown(_card_html(row), unsafe_allow_html=True)
