import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))


def test_app_runs_without_exception():
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.run()
    assert not at.exception


def test_app_has_auth_tabs():
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.run()
    assert not at.exception
    assert len(at.tabs) >= 1 or len(at.text_input) >= 2


def test_new_pages_load_for_authenticated_user():
    from ui import auth

    user = auth.create_user("Page Tester", "page@example.com", "password123")
    for page in ("compare", "evidence"):
        at = AppTest.from_file(APP_PATH, default_timeout=60)
        at.session_state["user"] = user
        at.session_state["user_id"] = user["id"]
        at.query_params["page"] = page
        at.run()
        assert not at.exception


def test_dashboard_sidebar_has_brand_profile_menu_and_logout():
    from ui import auth

    user = auth.create_user("Sidebar Tester", "sidebar@example.com", "password123")
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.session_state["user"] = user
    at.session_state["user_id"] = user["id"]
    at.query_params["page"] = "home"
    at.run()
    assert not at.exception
    assert any(button.label == "Log out" for button in at.button)
    rendered = "\n".join(item.value for item in at.markdown)
    assert 'class="ri-brand-link"' in rendered
    assert "Appearance" in rendered
    at.button(key="logout_button").click().run()
    assert not at.exception
    assert "user" not in at.session_state
    assert len(at.tabs) >= 1


def test_evidence_viewer_opens_unchanged_pdf_at_cited_page(make_pdf):
    import base64
    from io import BytesIO
    from pypdf import PdfReader
    from ui.pages import _original_pdf_data_uri

    source = make_pdf("evidence.pdf", "Exact supporting phrase for page navigation.")
    uri = _original_pdf_data_uri(source, 1)
    encoded, fragment = uri.split(",", 1)[1].split("#", 1)
    original_bytes = base64.b64decode(encoded)
    page = PdfReader(BytesIO(original_bytes)).pages[0]
    assert original_bytes == source.read_bytes()
    assert fragment.startswith("page=1")
    assert "Exact supporting phrase" in (page.extract_text() or "")
