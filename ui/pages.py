"""All ResearchIQ view renderers."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import altair as alt
import pandas as pd
import streamlit as st

from ui import auth, components, data, theme
from ui.data import EMBEDDING_MODEL, TOP_K


def _theme() -> str:
    return st.session_state.get("theme", "dark")


def render_auth() -> None:
    theme_name = st.session_state.get("theme", "dark")
    # Use paired Streamlit columns so the account card and research visual
    # stay responsive while preserving the existing form behavior.
    left, right = st.columns([1, 1], gap="large")
    with left:
        choice = st.radio(
            "Theme", ["Dark", "Light"],
            index=0 if theme_name == "dark" else 1,
            key="auth_theme_selector", horizontal=True,
            label_visibility="collapsed",
        )
        new_theme = "dark" if choice == "Dark" else "light"
        if new_theme != theme_name:
            st.session_state["theme"] = new_theme
            st.query_params["theme"] = new_theme
            st.rerun()

        st.markdown(
            components.section_header(
                "ResearchIQ", "Sign in to your private research workspace", "Dynamic multi-user RAG"
            ),
            unsafe_allow_html=True,
        )
        tabs = st.tabs(["Sign in", "Create account"])

        with tabs[0]:
            with st.form("login_form", clear_on_submit=False):
                st.text_input("Email", key="login_email", placeholder="name@university.edu")
                st.text_input("Password", key="login_password", type="password", autocomplete="off")
                submitted = st.form_submit_button("Sign in", use_container_width=True, type="primary")
            if submitted:
                user = auth.authenticate(
                    st.session_state.get("login_email", ""),
                    st.session_state.get("login_password", ""),
                )
                if user is None:
                    st.error("Incorrect email or password.")
                else:
                    st.session_state["user"] = user
                    st.session_state["user_id"] = user["id"]
                    st.session_state["messages"] = []
                    st.session_state["theme"] = st.session_state.get("theme", "dark")
                    st.query_params["page"] = "home"
                    st.query_params["theme"] = st.session_state["theme"]
                    st.rerun()

        with tabs[1]:
            with st.form("register_form", clear_on_submit=False):
                st.text_input("Full name", key="register_name", placeholder="Your full name")
                st.text_input("Email", key="register_email", placeholder="name@university.edu")
                st.text_input("Password", key="register_password", type="password", placeholder="At least 6 characters", autocomplete="new-password")
                st.text_input("Confirm password", key="register_password_confirm", type="password", autocomplete="new-password")
                submitted = st.form_submit_button("Create account", use_container_width=True, type="primary")
            if submitted:
                try:
                    if st.session_state.get("register_password") != st.session_state.get("register_password_confirm"):
                        raise auth.AuthError("The two passwords do not match.")
                    user = auth.create_user(
                        st.session_state.get("register_name", ""),
                        st.session_state.get("register_email", ""),
                        st.session_state.get("register_password", ""),
                    )
                except auth.AuthError as exc:
                    st.error(str(exc))
                else:
                    st.session_state["user"] = user
                    st.session_state["user_id"] = user["id"]
                    st.session_state["messages"] = []
                    st.query_params["page"] = "home"
                    st.query_params["theme"] = st.session_state.get("theme", "dark")
                    st.success("Account created. Welcome to ResearchIQ.")
                    st.rerun()

    with right:
        st.markdown(
            '''<div class="ri-auth-visual">
              <div class="ri-orbit ri-orbit-one"></div><div class="ri-orbit ri-orbit-two"></div>
              <div class="ri-visual-glow"></div>
              <div class="ri-research-graphic" aria-hidden="true">
                <svg viewBox="0 0 520 420" role="img" aria-label="Connected research papers and insights">
                  <defs>
                    <linearGradient id="paper" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#263b72"/><stop offset="1" stop-color="#111a34"/></linearGradient>
                    <filter id="soft"><feGaussianBlur stdDeviation="5"/></filter>
                  </defs>
                  <path class="ri-link" d="M142 112 252 190 376 112M252 190 150 304M252 190 372 305"/>
                  <circle class="ri-node-glow" cx="252" cy="190" r="55" filter="url(#soft)"/>
                  <g class="ri-paper paper-a"><rect x="85" y="56" width="114" height="136" rx="12"/><path d="M105 89h74M105 104h62M105 127h74M105 142h52M105 166h67"/></g>
                  <g class="ri-paper paper-b"><rect x="320" y="55" width="114" height="136" rx="12"/><path d="M340 89h74M340 104h62M340 127h74M340 142h52M340 166h67"/></g>
                  <g class="ri-paper paper-c"><rect x="91" y="244" width="114" height="136" rx="12"/><path d="M111 277h74M111 292h62M111 315h74M111 330h52M111 354h67"/></g>
                  <g class="ri-paper paper-d"><rect x="314" y="244" width="114" height="136" rx="12"/><path d="M334 277h74M334 292h62M334 315h74M334 330h52M334 354h67"/></g>
                  <circle class="ri-core" cx="252" cy="190" r="39"/><text x="252" y="197" text-anchor="middle">IQ</text>
                  <circle class="ri-spark" cx="251" cy="108" r="4"/><circle class="ri-spark delay" cx="294" cy="265" r="4"/>
                </svg>
              </div>
              <div class="ri-visual-copy"><span>YOUR KNOWLEDGE, CONNECTED</span>
                <h2>Research with<br/>the whole picture.</h2>
                <p>Bring your papers together. Find the signal, follow the sources, and move your ideas forward.</p>
              </div>
              <div class="ri-visual-foot"><span class="ri-live-dot"></span> A clearer view of your research</div>
            </div>''',
            unsafe_allow_html=True,
        )


def render_home(user: dict[str, Any]) -> None:
    st.markdown(
        components.section_header(
            f"Welcome back, {user['name']}",
            "Your private research workspace, grounded in your own PDFs.",
            "Home",
        ),
        unsafe_allow_html=True,
    )

    papers = data.list_papers(user["id"], EMBEDDING_MODEL)
    index = data.get_index(user["id"], EMBEDDING_MODEL)
    chunk_count = len(index.get("chunks", [])) if index else 0
    question_count = auth.count_questions(user["id"])
    pending = len(data.needs_indexing(user["id"], EMBEDDING_MODEL))

    st.markdown(
        "<div class='ri-kpi-grid'>"
        + components.kpi_card("My Papers", len(papers), "PDF documents in your workspace")
        + components.kpi_card("Knowledge Chunks", chunk_count, "Indexed passages ready for retrieval")
        + components.kpi_card("Questions Asked", question_count, "Saved in your private history")
        + components.kpi_card("Pending Indexing", pending, "PDFs waiting to be indexed")
        + "</div>",
        unsafe_allow_html=True,
    )

    nav_cols = st.columns(4)
    with nav_cols[0]:
        if st.button("Open My Papers", key="kpi_open_papers", use_container_width=True):
            st.query_params["page"] = "papers"
            st.rerun()
    with nav_cols[1]:
        if st.button("Open Insights", key="kpi_open_insights", use_container_width=True):
            st.query_params["page"] = "insights"
            st.rerun()
    with nav_cols[2]:
        if st.button("Open Recent Questions", key="kpi_open_recent", use_container_width=True):
            st.query_params["page"] = "recent"
            st.rerun()
    with nav_cols[3]:
        if st.button("Index Pending PDFs", key="kpi_open_pending", use_container_width=True):
            st.query_params["page"] = "papers"
            st.rerun()

    cols = st.columns(3)
    with cols[0]:
        st.markdown(
            components.info_callout(
                "Ask a question",
                "Open the AI Assistant and ask anything grounded in your indexed papers.",
                "info",
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open AI Assistant", key="home_open_assistant", use_container_width=True):
            st.query_params["page"] = "assistant"
            st.rerun()
    with cols[1]:
        st.markdown(
            components.info_callout(
                "Manage papers",
                "Upload, index, or delete PDFs from your private library.",
                "info",
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open My Papers", key="home_open_papers", use_container_width=True):
            st.query_params["page"] = "papers"
            st.rerun()
    with cols[2]:
        st.markdown(
            components.info_callout(
                "Review history",
                "Search, re-ask, or delete questions you have asked before.",
                "info",
            ),
            unsafe_allow_html=True,
        )
        if st.button("Open Recent Questions", key="home_open_recent", use_container_width=True):
            st.query_params["page"] = "recent"
            st.rerun()

    recent = auth.list_questions(user["id"], limit=5)
    if recent:
        with st.expander("Recent questions", expanded=True):
            for entry in recent:
                st.markdown(f"**{entry['question']}**")
                st.caption(f"{entry['created_at']} · {len(entry.get('sources', []))} sources")
                st.markdown(entry["answer"][:280] + ("..." if len(entry["answer"]) > 280 else ""))
                st.markdown(components.citation_pills(entry.get("sources", [])), unsafe_allow_html=True)


def render_papers(user: dict[str, Any]) -> None:
    st.markdown(
        components.section_header(
            "My Research Papers",
            "Upload any number of PDFs and index them locally with zero embedding API calls.",
            "Library",
        ),
        unsafe_allow_html=True,
    )

    uploaded = st.file_uploader(
        "Upload PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        key="paper_uploader",
    )

    # Stage uploaded files on disk as soon as they appear in the uploader.
    saved = st.session_state.setdefault("saved_uploads", {})
    for uploaded_file in uploaded or []:
        signature = (uploaded_file.name, uploaded_file.size)
        previous = saved.get(uploaded_file.name)
        if previous and previous["signature"] == signature and Path(previous["path"]).exists():
            continue
        try:
            path = data.save_upload(user["id"], uploaded_file.name, uploaded_file.getvalue())
            saved[uploaded_file.name] = {"signature": signature, "path": str(path)}
        except data.DataError as exc:
            st.error(str(exc))

    papers = data.list_papers(user["id"], EMBEDDING_MODEL)
    unindexed = data.needs_indexing(user["id"], EMBEDDING_MODEL)

    action_cols = st.columns([1, 1, 2])
    with action_cols[0]:
        if st.button("Index all unindexed PDFs", key="index_all_button", type="primary", use_container_width=True):
            if not unindexed:
                st.info("All uploaded PDFs are already indexed.")
            else:
                progress = st.progress(0.0, text="Preparing local indexing...")
                status = st.empty()
                try:
                    summary = data.index_pdfs(
                        user["id"],
                        unindexed,
                        progress=lambda fraction, message: progress.progress(
                            min(max(fraction, 0.0), 1.0), text=message
                        ),
                    )
                    status.success(
                        f"Indexed {summary.indexed_files} new PDF(s) "
                        f"({summary.added_chunks} chunks). {summary.skipped_files} already indexed."
                    )
                    for warning in summary.warnings:
                        st.warning(warning)
                except data.DataError as exc:
                    st.error(str(exc))
                except Exception as exc:
                    st.error(f"Indexing failed: {exc}")
                finally:
                    progress.empty()
            st.rerun()
    with action_cols[1]:
        with st.expander("Index one file", expanded=False):
            if unindexed:
                selected = st.selectbox(
                    "Choose an unindexed PDF",
                    [path.name for path in unindexed],
                    key="single_index_select",
                )
                if st.button("Index selected", key="index_selected_button", use_container_width=True):
                    chosen = next((path for path in unindexed if path.name == selected), None)
                    if chosen is not None:
                        progress = st.progress(0.0, text="Preparing local indexing...")
                        try:
                            summary = data.index_pdfs(user["id"], [chosen], progress=lambda f, m: progress.progress(min(max(f, 0.0), 1.0), text=m))
                            st.success(f"Indexed {summary.added_chunks} new chunks from {chosen.name}.")
                            for warning in summary.warnings:
                                st.warning(warning)
                        except Exception as exc:
                            st.error(f"Indexing failed: {exc}")
                        finally:
                            progress.empty()
                        st.rerun()
            else:
                st.caption("No unindexed PDFs waiting.")

    if not papers:
        st.markdown(
            components.empty_state(
                "No research papers yet",
                "Upload one or more PDF files above, then click Index to build your private semantic index.",
            ),
            unsafe_allow_html=True,
        )
        return

    st.markdown("<div class='ri-paper-list'>", unsafe_allow_html=True)
    for paper in papers:
        with st.container(border=True):
            cols = st.columns([5, 2, 2, 2])
            with cols[0]:
                st.markdown(f"**{paper.name}**")
                st.caption(f"{_format_size(paper.size)} · {paper.chunk_count} chunks")
            with cols[1]:
                st.markdown(
                    f'<span class="ri-status-chip {"ri-status-ok" if paper.indexed else "ri-status-warn"}">'
                    f'{"Indexed" if paper.indexed else "Not indexed"}</span>',
                    unsafe_allow_html=True,
                )
            with cols[2]:
                if st.button("Ask about this paper", key=f"ask_about_{paper.name}", use_container_width=True):
                    st.session_state["pending_question"] = None
                    st.session_state["assistant_focus"] = paper.name
                    st.query_params["page"] = "assistant"
                    st.rerun()
            with cols[3]:
                confirm_key = f"confirm_delete_{paper.name}"
                if st.session_state.get(confirm_key):
                    if st.button("Confirm delete", key=f"delete_confirm_{paper.name}", use_container_width=True, type="primary"):
                        try:
                            data.delete_paper(user["id"], paper.name, EMBEDDING_MODEL)
                            st.session_state.pop(confirm_key, None)
                            st.success(f"Deleted {paper.name}.")
                        except data.DataError as exc:
                            st.error(str(exc))
                        st.rerun()
                else:
                    if st.button("Delete", key=f"delete_{paper.name}", use_container_width=True):
                        st.session_state[confirm_key] = True
                        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


def render_assistant(user: dict[str, Any]) -> None:
    st.markdown(
        components.section_header(
            "AI Assistant",
            "Ask questions grounded strictly in your indexed research papers.",
            "Conversation",
        ),
        unsafe_allow_html=True,
    )

    if "messages" not in st.session_state:
        st.session_state["messages"] = []
    if st.session_state.get("assistant_loaded_for") != user["id"]:
        loaded = []
        for entry in auth.list_questions(user["id"], limit=20):
            loaded.append({"role": "user", "content": entry["question"]})
            loaded.append({"role": "assistant", "content": entry["answer"], "sources": entry.get("sources", [])})
        st.session_state["messages"] = loaded
        st.session_state["assistant_loaded_for"] = user["id"]

    index = data.get_index(user["id"], EMBEDDING_MODEL)
    if not index or not index.get("chunks"):
        st.markdown(
            components.info_callout(
                "Index a paper first",
                "Upload and index at least one PDF on the My Papers page before asking questions.",
                "warning",
            ),
            unsafe_allow_html=True,
        )
        return

    focus = st.session_state.pop("assistant_focus", None)
    if focus:
        st.info(f"Focus topic: {focus}. Starter prompts below are tailored to this paper.")

    pending = st.session_state.pop("pending_question", None)
    if pending:
        _ask_question(user, pending)

    top_cols = st.columns([4, 1])
    with top_cols[1]:
        if st.button("Clear chat", key="clear_chat_button", use_container_width=True):
            st.session_state["messages"] = []
            st.rerun()

    messages = st.session_state.get("messages", [])
    if not messages:
        st.markdown("Try one of these starter prompts from your own papers:")
        starters = _starter_prompts(user["id"], focus)
        cols = st.columns(min(3, len(starters)) or 1)
        for position, prompt in enumerate(starters[:3]):
            with cols[position % len(cols)]:
                if st.button(prompt, key=f"starter_{position}", use_container_width=True):
                    _ask_question(user, prompt)
                    st.rerun()

    for message in st.session_state.get("messages", []):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant" and message.get("sources"):
                st.markdown(components.citation_pills(message["sources"]), unsafe_allow_html=True)
                with st.expander("Sources", expanded=False):
                    _render_sources(user["id"], message["sources"])

    question = st.chat_input("Ask a question about your papers")
    if question:
        _ask_question(user, question)
        st.rerun()


def _ask_question(user: dict[str, Any], question: str) -> None:
    try:
        with st.spinner("Retrieving evidence and generating an answer..."):
            answer, sources, _ = data.answer_question(user["id"], question)
    except (data.DataError, Exception) as exc:
        st.error(str(exc))
        return
    st.session_state.setdefault("messages", [])
    st.session_state["messages"].append({"role": "user", "content": question})
    st.session_state["messages"].append({"role": "assistant", "content": answer, "sources": sources})


def _starter_prompts(user_id: str, focus: str | None = None) -> list[str]:
    chunks_per = data.chunks_per_paper(user_id)
    papers = list(chunks_per.keys())
    if focus and focus in papers:
        papers = [focus] + [p for p in papers if p != focus]
    starters: list[str] = []
    for paper in papers[:3]:
        starters.append(f"What are the main contributions of {paper}?")
    if not starters:
        starters = ["Summarize the methodology of my uploaded papers."]
    return starters


def _render_sources(user_id: str, sources: list[dict[str, Any]]) -> None:
    for source in sources:
        name = source.get("source", "unknown")
        page = int(source.get("page", 0)) + 1
        path = data.safe_paper_path(user_id, name)
        st.markdown(f"- **{name}** · page {page}")
        if path.exists():
            st.download_button(
                f"Download {name}",
                data=path.read_bytes(),
                file_name=name,
                key=f"download_{name}_{source.get('page')}",
            )


def render_recent(user: dict[str, Any]) -> None:
    st.markdown(
        components.section_header(
            "Recent Questions",
            "Your private history of questions and cited answers, searchable across logins.",
            "History",
        ),
        unsafe_allow_html=True,
    )

    search = st.text_input("Search history", key="recent_search", placeholder="Filter by question, answer, or source")
    entries = auth.list_questions(user["id"], search=search)

    with st.expander("Manage history", expanded=False):
        confirm = st.checkbox("I want to delete all saved questions", key="confirm_clear_history")
        if st.button("Clear all history", key="clear_history_button", disabled=not confirm, type="primary"):
            auth.clear_questions(user["id"])
            st.success("History cleared.")
            st.rerun()

    if not entries:
        st.markdown(
            components.empty_state(
                "No questions yet",
                "Ask a question in the AI Assistant and it will appear here automatically.",
            ),
            unsafe_allow_html=True,
        )
        return

    st.caption(f"{len(entries)} saved question(s)")
    for entry in entries:
        with st.container(border=True):
            st.markdown(f"**{entry['question']}**")
            st.caption(f"{entry['created_at']} · {len(entry.get('sources', []))} sources")
            with st.expander("Answer", expanded=False):
                st.markdown(entry["answer"])
                if entry.get("sources"):
                    st.markdown(components.citation_pills(entry["sources"]), unsafe_allow_html=True)
                    _render_sources(user["id"], entry["sources"])
            cols = st.columns(2)
            with cols[0]:
                if st.button("Ask again", key=f"reask_{entry['id']}", use_container_width=True):
                    st.session_state["pending_question"] = entry["question"]
                    st.query_params["page"] = "assistant"
                    st.rerun()
            with cols[1]:
                if st.button("Delete", key=f"delete_question_{entry['id']}", use_container_width=True):
                    auth.delete_question(user["id"], entry["id"])
                    st.rerun()


def render_insights(user: dict[str, Any]) -> None:
    st.markdown(
        components.section_header(
            "Workspace Insights",
            "Live analytics computed only from your own papers and questions.",
            "Analytics",
        ),
        unsafe_allow_html=True,
    )

    chunks = data.chunks_per_paper(user["id"])
    citations = data.citation_counts(user["id"])

    kpi_cols = st.columns(4)
    with kpi_cols[0]:
        st.markdown(components.kpi_card("Indexed Papers", len(chunks), "Papers with chunks"), unsafe_allow_html=True)
    with kpi_cols[1]:
        st.markdown(components.kpi_card("Knowledge Chunks", sum(chunks.values()), "Total indexed passages"), unsafe_allow_html=True)
    with kpi_cols[2]:
        st.markdown(components.kpi_card("Questions", auth.count_questions(user["id"]), "Saved Q&A pairs"), unsafe_allow_html=True)
    with kpi_cols[3]:
        st.markdown(components.kpi_card("Citations", sum(citations.values()), "Source references used"), unsafe_allow_html=True)

    chart_config = theme.altair_config(_theme())
    alt.themes.register("researchiq", lambda: chart_config)
    alt.themes.enable("researchiq")

    if chunks:
        chunk_df = pd.DataFrame(
            [{"paper": name, "chunks": count} for name, count in chunks.items()]
        ).sort_values("chunks", ascending=False)
        chart = (
            alt.Chart(chunk_df)
            .mark_bar(cornerRadius=8, color=chart_config["mark"]["color"])
            .encode(
                x=alt.X("paper:N", title="Paper", sort="-y"),
                y=alt.Y("chunks:Q", title="Chunks"),
                tooltip=["paper", "chunks"],
            )
            .properties(title="Chunks per Indexed PDF", height=360)
        )
        st.altair_chart(chart, use_container_width=True)
    else:
        st.markdown(
            components.empty_state("No indexed papers", "Index a PDF to see chunk analytics."),
            unsafe_allow_html=True,
        )

    if citations:
        citation_df = pd.DataFrame(
            [{"paper": name, "citations": count} for name, count in citations.items()]
        ).sort_values("citations", ascending=False)
        chart = (
            alt.Chart(citation_df)
            .mark_bar(cornerRadius=8, color=chart_config["chart-secondary"] if "chart-secondary" in chart_config else "#3ddc97")
            .encode(
                x=alt.X("paper:N", title="Paper", sort="-y"),
                y=alt.Y("citations:Q", title="Citations"),
                tooltip=["paper", "citations"],
            )
            .properties(title="Most Cited PDFs", height=360)
        )
        st.altair_chart(chart, use_container_width=True)
    else:
        st.markdown(
            components.empty_state("No citations yet", "Answers with sources will populate this chart."),
            unsafe_allow_html=True,
        )


def _format_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"
