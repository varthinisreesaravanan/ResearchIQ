"""ResearchIQ Streamlit entry point: authentication gate, sidebar, and routing."""

from __future__ import annotations

import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from ui import auth, components, data, pages, theme

ROOT = Path(__file__).resolve().parent
ALLOWED_PAGES = {"home", "papers", "assistant", "recent", "insights"}
PAGE_LABELS = {
    "home": "Home",
    "papers": "My Papers",
    "assistant": "AI Assistant",
    "recent": "Recent Questions",
    "insights": "Insights",
}


def _read_css() -> str:
    path = ROOT / "assets" / "style.css"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


@st.cache_data(show_spinner=False)
def _cached_css() -> str:
    return _read_css()


def _logout() -> None:
    user_id = st.session_state.get("user_id")
    if user_id:
        data.clear_user_cache(user_id)
    for key in ("user", "user_id", "messages", "pending_question", "saved_uploads"):
        st.session_state.pop(key, None)
    st.query_params.pop("page", None)


def _navigate(page: str) -> None:
    if page not in ALLOWED_PAGES:
        page = "home"
    st.session_state["page"] = page
    st.query_params["page"] = page


def _apply_theme_from_query() -> str:
    query_theme = st.query_params.get("theme")
    if query_theme in {"dark", "light"}:
        st.session_state["theme"] = query_theme
    return st.session_state.get("theme", "dark")


def main() -> None:
    st.set_page_config(
        page_title="ResearchIQ",
        page_icon="RQ",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    auth.init_db()

    theme_name = _apply_theme_from_query()
    css = _cached_css() + "\n" + theme.css_variables(theme_name)
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    user = st.session_state.get("user")
    if not user:
        pages.render_auth()
        return

    if st.session_state.get("user_id") != user["id"]:
        _logout()
        st.rerun()
        return

    requested = st.query_params.get("page", "home")
    if requested not in ALLOWED_PAGES:
        requested = "home"
    st.session_state["page"] = requested
    page = requested

    with st.sidebar:
        st.markdown(components.brand_block(), unsafe_allow_html=True)
        st.markdown('<div class="ri-nav-label">Workspace</div>', unsafe_allow_html=True)
        for target, label in PAGE_LABELS.items():
            st.button(
                label,
                key=f"nav_{target}",
                use_container_width=True,
                type="primary" if target == page else "secondary",
                on_click=_navigate,
                args=(target,),
            )

        st.markdown('<div class="ri-nav-label">Appearance</div>', unsafe_allow_html=True)
        current = "Dark" if theme_name == "dark" else "Light"
        choice = st.radio(
            "Theme",
            ["Dark", "Light"],
            index=0 if current == "Dark" else 1,
            key="theme_selector",
            horizontal=True,
            label_visibility="collapsed",
        )
        new_theme = "dark" if choice == "Dark" else "light"
        if new_theme != theme_name:
            st.session_state["theme"] = new_theme
            st.query_params["theme"] = new_theme
            st.rerun()

        papers = data.list_papers(user["id"], data.EMBEDDING_MODEL)
        index = data.get_index(user["id"], data.EMBEDDING_MODEL)
        chunk_count = len(index.get("chunks", [])) if index else 0
        question_count = auth.count_questions(user["id"])
        st.markdown(
            f'<div class="ri-status-pill">'
            f'<span class="ri-status-dot"></span>'
            f'{len(papers)} papers · {chunk_count} chunks · {question_count} questions'
            f"</div>",
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<div class="ri-profile">'
            f'<div class="ri-profile-name">{components.escape(user["name"])}</div>'
            f'<div class="ri-profile-email">{components.escape(user["email"])}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
        st.button("Log out", key="logout_button", use_container_width=True, on_click=_logout)

    if page == "home":
        pages.render_home(user)
    elif page == "papers":
        pages.render_papers(user)
    elif page == "assistant":
        pages.render_assistant(user)
    elif page == "recent":
        pages.render_recent(user)
    elif page == "insights":
        pages.render_insights(user)


if __name__ == "__main__":
    main()