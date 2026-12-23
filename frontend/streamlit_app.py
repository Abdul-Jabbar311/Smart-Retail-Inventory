"""The local Streamlit dashboard for reviewed shelf inventory."""

from datetime import timezone
from html import escape
import logging
import os
from pathlib import Path

import altair as alt
import streamlit as st

from app.inference import InferenceError, InferenceService, InvalidImage, ModelUnavailable
from app.inventory import InvalidCounts, InventoryService, ReviewRequired, StockStatus
from app.storage import DEFAULT_DATABASE, InventoryStorageError, InventoryStore, ScanConflict
from frontend.presentation import PRODUCT_NAMES, STATUS_LABELS, photo_previews, scan_csv
from model.detector_config import ROOT

LOG = logging.getLogger(__name__)
PAGES = ("Overview", "Scan shelf", "History")
REVIEW_CONFIDENCE = 0.60
STOCK_COLORS = {
    StockStatus.OUT_OF_STOCK: "#BD214C",
    StockStatus.LOW_STOCK: "#A85419",
    StockStatus.IN_STOCK: "#454BC8",
}


@st.cache_resource
def services(database: Path):
    store = InventoryStore(database)
    return store, InventoryService(store, InferenceService())


def go(page: str) -> None:
    st.session_state.page = page


def clear_review(reset_upload: bool = False) -> None:
    st.session_state.pop("shelf_review", None)
    if reset_upload:
        st.session_state.upload_number += 1


def change_shelf() -> None:
    clear_review(reset_upload=True)
    st.session_state.pop("saved_scan", None)


def utc_display(timestamp) -> str:
    return timestamp.astimezone(timezone.utc).strftime("%d %b %Y, %H:%M UTC")


def heading(title: str, detail: str, *, scan_button: bool = False) -> None:
    if scan_button:
        message, action = st.columns([4, 1], vertical_alignment="center")
        with action:
            st.button(
                "New shelf scan", icon=":material/add_a_photo:", type="primary",
                width="stretch", on_click=go, args=("Scan shelf",),
            )
    else:
        message = st.container()
    with message:
        st.title(title)
        st.caption(detail)


def table(headers, rows) -> None:
    columns = "".join(f"<th scope='col'>{escape(label)}</th>" for label in headers)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    st.html(f"<div class='inventory-table'><table><thead><tr>{columns}</tr></thead><tbody>{body}</tbody></table></div>")


def status_badge(status: StockStatus) -> str:
    return f"<span class='stock-pill {status.value}'>{STATUS_LABELS[status]}</span>"


def stock_chart(levels) -> None:
    data = [
        {"brand": level.product.name, "units": level.approved_count, "status": STATUS_LABELS[level.status]}
        for level in levels
    ]
    domain = max(1, max(row["units"] for row in data))
    bars = alt.Chart(alt.Data(values=data)).encode(
        y=alt.Y("brand:N", sort=[row["brand"] for row in data], title=None),
        x=alt.X("units:Q", title="Visible units", scale=alt.Scale(domain=[0, domain * 1.18]),
                axis=alt.Axis(tickMinStep=1, format="d")),
        tooltip=[alt.Tooltip("brand:N", title="Brand"), alt.Tooltip("units:Q", title="Approved units"),
                 alt.Tooltip("status:N", title="Stock status")],
    )
    colors = alt.Scale(
        domain=[STATUS_LABELS[status] for status in STOCK_COLORS],
        range=list(STOCK_COLORS.values()),
    )
    chart = bars.mark_bar(size=20, cornerRadiusEnd=5).encode(
        color=alt.Color("status:N", scale=colors, legend=None),
    ) + bars.mark_text(align="left", dx=7, fontWeight="bold", color="#17213C").encode(text="units:Q")
    chart = (
        chart.properties(height=max(195, 36 * len(data)))
        .configure_view(stroke=None)
        .configure_axis(labelColor="#394766", titleColor="#4D5B79", gridColor="#E8ECF5",
                        domain=False, ticks=False, labelPadding=8)
        .configure(background="#FFFFFF")
    )
    st.altair_chart(chart, theme=None, width="stretch")


def overview(shelf, inventory) -> None:
    snapshot, levels = inventory.overview(shelf.id)
    alerts = [level for level in levels if level.status in (StockStatus.OUT_OF_STOCK, StockStatus.LOW_STOCK)]
    alerts.sort(key=lambda level: level.approved_count)
    heading("Inventory overview", f"Approved stock · {shelf.name}", scan_button=True)
    entries = (
        ("Visible units", sum(level.approved_count for level in levels if level.approved_count is not None)
         if snapshot else "—", "inventory_2", "normal"),
        ("Monitored brands", len(levels), "category", "normal"),
        ("Low stock", sum(level.status == StockStatus.LOW_STOCK for level in alerts)
         if snapshot else "—", "warning", "warning"),
        ("Out of stock", sum(level.status == StockStatus.OUT_OF_STOCK for level in alerts)
         if snapshot else "—", "block", "danger"),
        ("Last approved update", utc_display(snapshot.approved_at) if snapshot else "Awaiting scan", "schedule", "date"),
    )
    cards = "".join(
        f"<section class='kpi {style}'><span class='material-symbols-rounded kpi-icon' aria-hidden='true'>{icon}</span>"
        f"<span class='kpi-title'>{label}</span><strong>{value}</strong></section>"
        for label, value, icon, style in entries
    )
    st.html(f"<div class='kpi-grid'>{cards}</div>")
    quantities, attention = st.columns([1.8, 1])
    with quantities, st.container(border=True, key="quantities"):
        st.subheader("Product quantities")
        if snapshot:
            stock_chart(levels)
        else:
            st.info("Approve your first shelf scan to see quantities by brand.")
    with attention, st.container(border=True, key="alerts"):
        st.subheader("Stock alerts")
        if snapshot is None:
            st.caption("Alerts will appear after the first approved scan.")
        elif not alerts:
            st.success("All monitored brands are in stock.")
        else:
            for level in alerts:
                st.html(
                    f"<div class='alert-row'><div><strong>{escape(level.product.name)}</strong>"
                    f"<small>{level.approved_count} visible · Low below {level.product.threshold}</small></div>"
                    f"{status_badge(level.status)}</div>"
                )
    with st.container(border=True, key="approved-stock"):
        st.subheader("Approved stock")
        table(
            ("Brand", "Approved quantity", "Low-stock threshold", "Status"),
            ((escape(level.product.name), "—" if level.approved_count is None else str(level.approved_count),
              str(level.product.threshold), status_badge(level.status)) for level in levels),
        )


def scan(shelf, inventory) -> None:
    heading("Scan shelf", f"{shelf.name} · Upload a photo, review the AI counts, then approve the scan.")
    if saved := st.session_state.pop("saved_scan", None):
        st.success(f"Inventory updated. {saved} visible units were approved.")
        st.button("View scan history", on_click=go, args=("History",), icon=":material/history:")
    with st.container(border=True, key="upload"):
        st.subheader("Shelf photo")
        upload = st.file_uploader(
            "Drag and drop or browse for a shelf photo",
            type=["jpg", "jpeg", "png"], help="Upload one JPEG or PNG, up to 10 MiB and 16 million pixels.",
            key=f"shelf_photo_{st.session_state.upload_number}", on_change=clear_review,
        )
        analyze_key = f"analyze_{upload.file_id}" if upload is not None else "analyze_pending"
        if st.button("Analyze photo", key=analyze_key, type="primary", icon=":material/auto_awesome:",
                     disabled=upload is None):
            clear_review()
            try:
                with st.spinner("Detecting products in your photo…", show_time=True):
                    content = upload.getvalue()
                    review = inventory.prepare_review(shelf.id, content)
                    st.session_state.shelf_review = (review, *photo_previews(content, review.prediction))
            except InvalidImage as error:
                st.error(str(error))
            except ModelUnavailable:
                st.error("The detector could not load. Check the local model weights and configuration, then restart the app.")
            except InferenceError:
                st.error("The detector could not analyze this photo. Try another shelf photo.")
    if draft := st.session_state.get("shelf_review"):
        show_review(inventory, *draft)


def show_review(inventory, review, original, annotated) -> None:
    with st.container(border=True, key="comparison"):
        st.subheader("Detection preview")
        st.caption("Boxes show the AI's proposed detections and confidence scores.")
        original_column, detected_column = st.columns(2)
        with original_column:
            st.markdown("**Original photo**")
            st.image(original, width="stretch")
        with detected_column:
            st.markdown("**AI detections**")
            st.image(annotated, width="stretch")
        detections = review.prediction.detections
        uncertain = sum(box.confidence < REVIEW_CONFIDENCE for box in detections)
        if uncertain:
            st.warning(f"Check {uncertain} of {len(detections)} detections below {REVIEW_CONFIDENCE:.0%} confidence.")
        with st.expander(f"Detected boxes ({len(detections)})"):
            if detections:
                table(
                    ("Product", "Model confidence", "Review flag"),
                    ((escape(PRODUCT_NAMES[box.product_id]), f"{box.confidence:.0%}",
                      "Check detection" if box.confidence < REVIEW_CONFIDENCE else "—") for box in detections),
                )
            else:
                st.info("The model found no matching products. Check the photo before approving zero counts.")
    predictions = review.prediction.counts
    with st.form(f"review_{review.scan_id}", enter_to_submit=False):
        st.subheader("Verify quantities")
        st.caption("Enter the number of visible units for every brand. The approved counts will replace this shelf's current counts.")
        brand, predicted, approved = st.columns([1.5, 1, 1.15], vertical_alignment="center")
        brand.markdown("**Brand**")
        predicted.markdown("**AI prediction**")
        approved.markdown("**Approved quantity**")
        counts = {}
        for product in review.products:
            brand, predicted, approved = st.columns([1.5, 1, 1.15], vertical_alignment="center")
            brand.write(product.name)
            predicted.write(predictions[product.id])
            counts[product.id] = approved.number_input(
                f"Approved {product.name}", value=predictions[product.id], min_value=0,
                max_value=2**53 - 1, step=1, label_visibility="collapsed",
                key=f"approved_{review.scan_id}_{product.id}",
            )
        empty = st.checkbox("I confirm no monitored products are visible")
        actions = st.columns([1, 1, 2.5])
        confirm = actions[0].form_submit_button("Confirm inventory", type="primary", icon=":material/check:",
                                                width="stretch")
        cancel = actions[1].form_submit_button("Cancel review", width="stretch")
    if cancel:
        clear_review(reset_upload=True)
        st.rerun()
    if confirm:
        try:
            saved = inventory.approve(review, counts, confirmed=True, confirm_empty=empty)
        except (ReviewRequired, InvalidCounts) as error:
            st.warning(str(error))
        except ScanConflict:
            st.error("This scan was already approved with different counts. Start a new shelf scan.")
        except InventoryStorageError:
            LOG.exception("Could not save approved shelf scan.")
            st.error("The scan could not be saved. Try confirming again.")
        else:
            st.session_state.saved_scan = str(sum(count.approved for count in saved.counts))
            clear_review(reset_upload=True)
            st.rerun()


def history(shelf, store) -> None:
    heading("Scan history", f"{shelf.name} · Review and export approved scans.")
    snapshots = store.history(shelf.id)
    if not snapshots:
        st.info("No approved scans yet. Save a reviewed shelf photo to start the history.")
        st.button("Scan a shelf", type="primary", on_click=go, args=("Scan shelf",), icon=":material/add_a_photo:")
        return
    scans = {snapshot.scan_id: snapshot for snapshot in snapshots}
    with st.container(border=True, key="approved-history"):
        st.subheader("Approved scans")
        selected = st.selectbox(
            "Choose a scan", options=list(scans),
            format_func=lambda scan_id: f"{utc_display(scans[scan_id].approved_at)} · {scan_id[:8]}",
            key=f"scan_history_{shelf.id}",
        )
        snapshot = scans[selected]
        products = store.products_for(shelf.id)
        st.caption(f"{sum(count.approved for count in snapshot.counts)} approved units · Model {snapshot.model_version}")
        table(
            ("Brand", "AI prediction", "Approved quantity"),
            ((escape(PRODUCT_NAMES[row.product_id]), str(row.predicted), str(row.approved)) for row in snapshot.counts),
        )
        if snapshot.empty_shelf_confirmed:
            st.info("The reviewer confirmed that the shelf had no visible monitored products.")
        st.download_button(
            "Download CSV", data=scan_csv(snapshot, products), file_name=f"shelf-scan-{snapshot.scan_id[:8]}.csv",
            mime="text/csv", icon=":material/download:", on_click="ignore",
        )


def main() -> None:
    st.set_page_config(page_title="Smart Retail Inventory", page_icon=":material/inventory_2:", layout="wide")
    st.html(Path(__file__).with_name("dashboard.css"))
    if "page" not in st.session_state:
        st.session_state.page = "Overview"
        st.session_state.upload_number = 0
    database = Path(os.environ.get("SMART_RETAIL_DB", DEFAULT_DATABASE))
    database = ROOT / database if not database.is_absolute() else database
    try:
        store, inventory = services(database)
        shelves = {shelf.id: shelf for shelf in store.shelves()}
        if not shelves:
            st.warning("No shelves are configured.")
            return
        with st.sidebar:
            st.html(
                "<div class='brand'><span class='material-symbols-rounded brand-mark' aria-hidden='true'>"
                "inventory_2</span><span>Smart Retail<small>Inventory</small></span></div>"
            )
            for page, icon in zip(PAGES, ("space_dashboard", "photo_camera", "history"), strict=True):
                st.button(page, icon=f":material/{icon}:", width="stretch",
                          type="primary" if st.session_state.page == page else "secondary",
                          on_click=go, args=(page,))
            st.divider()
            shelf_id = st.selectbox("Monitored shelf", list(shelves), format_func=lambda item: shelves[item].name,
                                    on_change=change_shelf, key="selected_shelf")
        shelf = shelves[shelf_id]
        if st.session_state.page == "Overview":
            overview(shelf, inventory)
        elif st.session_state.page == "Scan shelf":
            scan(shelf, inventory)
        else:
            history(shelf, store)
    except InventoryStorageError:
        LOG.exception("The inventory database could not be loaded.")
        st.error("Inventory data is unavailable. Check the local database path and try again.")


if __name__ == "__main__":
    main()
