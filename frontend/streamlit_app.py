"""Route the local retail workspace and share its backend services."""

from html import escape
import logging
import os
from pathlib import Path

import streamlit as st

from app.inference import InferenceService
from app.inventory import InventoryService
from app.storage import DEFAULT_DATABASE, InventoryStorageError, InventoryStore
from frontend.components import icon
from frontend.inventory_pages import dashboard, inventory_view, reports, scan_history
from frontend.scan_page import clear_review, scan_shelf
from model.detector_config import ROOT

LOG = logging.getLogger(__name__)


@st.cache_resource
def services(database: Path):
    store = InventoryStore(database)
    return store, InventoryService(store, InferenceService())


def change_shelf() -> None:
    clear_review(reset_upload=True)
    st.session_state.pop("saved_scan", None)
    st.session_state.pop("report_scan", None)


def navigation(shelves, inventory, store) -> None:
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
            f"<div class='brand'>{icon('inventory_2', 'brand-mark')}"
            "<div><strong>Smart Retail</strong><span>Inventory management</span></div></div>"
        )
        with st.container(key="workspace-navigation"):
            for page in pages:
                with st.container(key="current-page" if page == current else f"nav-{page.url_path}"):
                    st.page_link(page, label=page.title, icon=page.icon, width="stretch")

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

    database = Path(os.environ.get("SMART_RETAIL_DB", DEFAULT_DATABASE))
    database = ROOT / database if not database.is_absolute() else database
    try:
        store, inventory = services(database)
        shelves = {shelf.id: shelf for shelf in store.shelves()}
        if not shelves:
            st.warning("No shelves are configured.")
            return
        navigation(shelves, inventory, store)
    except InventoryStorageError:
        LOG.exception("The inventory database could not be loaded.")
        st.error("Inventory data is unavailable. Check the local database path and try again.")


if __name__ == "__main__":
    main()
