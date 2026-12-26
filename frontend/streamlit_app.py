"""Route the retail workspace and share its backend services."""

from html import escape
import logging
import os
from pathlib import Path
import sys

import streamlit as st
from sqlalchemy.exc import SQLAlchemyError
from streamlit.errors import StreamlitAuthError, StreamlitSecretNotFoundError

# Streamlit can execute this file with only its frontend directory on the import path.
project_root = str(Path(__file__).resolve().parents[1])
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from app.hosting import CLOUD_MANIFEST, HostedArtifacts, HostedConfigurationError, approved_reviewer, hosted_database
from app.inference import InferenceService, YoloDetector
from app.inventory import InventoryService
from app.storage import DEFAULT_DATABASE, InventoryStorageError, InventoryStore
from frontend.components import icon
from frontend.inventory_pages import dashboard, inventory_view, reports, scan_history
from frontend.scan_page import clear_review, scan_shelf
from model.detector_config import ROOT

LOG = logging.getLogger(__name__)
SOURCE_LINK = "[Source code and license](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory)"


@st.cache_resource
def services(location: str, artifacts: HostedArtifacts | None = None):
    if artifacts is not None:
        database = hosted_database(location)
        presentation_detector = YoloDetector(CLOUD_MANIFEST, prepare_weights=artifacts.prepare)
    else:
        path = Path(location)
        database = ROOT / path if not path.is_absolute() else path
        presentation_detector = None
    store = InventoryStore(database)
    return store, InventoryService(store, InferenceService(presentation_detector=presentation_detector))


def setting(name: str) -> str:
    value = os.environ.get(name)
    if value is not None:
        return value
    try:
        value = st.secrets.get(name, "")
        return value if isinstance(value, str) else ""
    except StreamlitSecretNotFoundError:
        return ""


def can_open_hosted_inventory() -> bool:
    allowlist = setting("SMART_RETAIL_REVIEWERS")
    if not allowlist.strip():
        st.error("Reviewer access has not been configured.")
        st.caption(SOURCE_LINK)
        return False
    try:
        user = st.user.to_dict()
        if approved_reviewer(user, allowlist):
            return True
        st.subheader("Smart Retail Inventory")
        if user.get("is_logged_in"):
            st.warning("This Google account does not have reviewer access.")
            if st.button("Sign out"):
                st.logout()
        else:
            st.write("Sign in with an approved university pilot account.")
            if st.button("Sign in with Google", type="primary"):
                st.login()
    except StreamlitAuthError:
        st.error("Sign-in is unavailable. Ask the pilot administrator to check its setup.")
    st.caption(SOURCE_LINK)
    return False


def change_shelf() -> None:
    clear_review(reset_upload=True)
    st.session_state.pop("saved_scan", None)
    st.session_state.pop("report_scan", None)


def navigation(shelves, inventory, store, *, hosted: bool = False) -> None:
    def selected_shelf():
        return shelves[st.session_state.selected_shelf]

    dashboard_page = st.Page(lambda: dashboard(selected_shelf(), inventory, inventory_page),
                             title="Dashboard", icon=":material/space_dashboard:", default=True)
    scan_page = st.Page(lambda: scan_shelf(selected_shelf(), inventory, history_page),
                        title="Scan Shelf", icon=":material/photo_camera:", url_path="scan")
    inventory_page = st.Page(lambda: inventory_view(selected_shelf(), inventory),
                             title="Inventory", icon=":material/inventory_2:", url_path="inventory")
    history_page = st.Page(lambda: scan_history(selected_shelf(), store, reports_page),
                           title="Scan History", icon=":material/history:", url_path="history")
    reports_page = st.Page(lambda: reports(selected_shelf(), store),
                           title="Reports", icon=":material/description:", url_path="reports")
    pages = (dashboard_page, scan_page, inventory_page, history_page, reports_page)
    current = st.navigation(pages, position="hidden")
    with st.sidebar:
        st.html(
            "<div class='brand'><img class='brand-mark' src='app/static/retail-carton.png' "
            "width='38' height='38' alt=''>"
            "<div><strong>Smart Retail</strong><span>Inventory management</span></div></div>"
        )
        with st.container(key="workspace-navigation"):
            for page in pages:
                with st.container(key="current-page" if page == current else f"nav-{page.url_path}"):
                    st.page_link(page, label=page.title, icon=page.icon, width="stretch")
        if hosted:
            st.caption(SOURCE_LINK)
            if st.button("Sign out", icon=":material/logout:"):
                st.logout()

    with st.container(key="toolbar"):
        if current.title == "Scan Shelf":
            location, shelf = st.columns([2.45, 1], vertical_alignment="center")
            action = None
        else:
            location, shelf, action = st.columns([1.7, 1, 0.75], vertical_alignment="center")
        with location:
            st.html(
                f"<div class='workspace-location'>{icon('storefront')}<span>Workspace</span>"
                f"{icon('chevron_right')}<strong>{escape(current.title)}</strong></div>"
            )
        with shelf:
            st.selectbox("Monitored shelf", list(shelves), format_func=lambda item: shelves[item].name,
                         on_change=change_shelf, key="selected_shelf", label_visibility="collapsed")
        if action is not None:
            with action:
                st.button("New scan", icon=":material/add:", type="primary", width="stretch",
                          on_click=st.switch_page, args=(scan_page,))
    current.run()


def main() -> None:
    st.set_page_config(page_title="Smart Retail Inventory", page_icon=":material/inventory_2:", layout="wide")
    st.html(Path(__file__).with_name("dashboard.css"))
    if "upload_number" not in st.session_state:
        st.session_state.upload_number = 0

    try:
        connection = setting("SMART_RETAIL_DATABASE_URL")
        hosted = bool(setting("SMART_RETAIL_HOSTED") or connection)
        if hosted:
            if not can_open_hosted_inventory():
                return
            artifacts = HostedArtifacts(
                setting("SMART_RETAIL_ARTIFACT_REPOSITORY"),
                setting("SMART_RETAIL_ARTIFACT_REVISION"),
                setting("SMART_RETAIL_ARTIFACT_TOKEN"),
                provider=setting("SMART_RETAIL_ARTIFACT_PROVIDER") or "huggingface",
            )
            store, inventory = services(connection, artifacts)
        else:
            store, inventory = services(os.environ.get("SMART_RETAIL_DB", str(DEFAULT_DATABASE)))
        shelves = {shelf.id: shelf for shelf in store.shelves()}
        if not shelves:
            st.warning("No shelves are configured.")
            return
        navigation(shelves, inventory, store, hosted=hosted)
    except HostedConfigurationError:
        st.error("Hosted inventory setup is incomplete. Contact the pilot administrator.")
    except (InventoryStorageError, SQLAlchemyError, OSError, ImportError):
        LOG.warning("The inventory database was unavailable.")
        st.error("Inventory data is unavailable. Check the database configuration and try again.")


if __name__ == "__main__":
    main()
