"""Read approved inventory and present it for daily work and reporting."""

from html import escape

import altair as alt
import pandas as pd
import streamlit as st

from app.inventory import StockStatus, stock_status
from frontend.components import empty_state, icon, page_title, product_label, status_badge, table, utc_display
from frontend.presentation import PRODUCT_NAMES, STATUS_LABELS, scan_csv


def stock_chart(levels) -> None:
    data = [
        {"brand": level.product.name, "units": level.approved_count, "status": STATUS_LABELS[level.status]}
        for level in levels if level.approved_count is not None
    ]
    domain = max(1, max(row["units"] for row in data))
    chart = alt.Chart(pd.DataFrame(data)).encode(
        y=alt.Y("brand:N", sort=[row["brand"] for row in data], title=None),
        x=alt.X("units:Q", title="Approved visible units",
                scale=alt.Scale(domain=[0, domain * 1.15]), axis=alt.Axis(tickMinStep=1, format="d")),
        tooltip=[
            alt.Tooltip("brand:N", title="Brand"), alt.Tooltip("units:Q", title="Approved quantity"),
            alt.Tooltip("status:N", title="Stock status"),
        ],
    )
    layers = chart.mark_bar(size=15, color="#118166", cornerRadiusEnd=3) + chart.mark_text(
        align="left", dx=7, fontWeight=600, color="#152522",
    ).encode(text="units:Q")
    st.altair_chart(
        layers.properties(
            height=max(158, 31 * len(data)),
            description="Approved visible units per brand. Exact quantities are listed in the stock table.",
        ).configure_view(stroke=None).configure_axis(
            labelColor="#394d48", titleColor="#55645f", gridColor="#e5ebe8",
            domain=False, ticks=False, labelPadding=7,
        ).configure(background="#ffffff", font="Inter"),
        theme=None, width="stretch", key="visible-stock-chart",
    )


def stock_table(levels) -> None:
    table(
        "Approved stock",
        ("Product", "Visible units", "Low-stock threshold", "Stock status"),
        (
            (product_label(level.product.name), "—" if level.approved_count is None else str(level.approved_count),
             str(level.product.threshold), status_badge(level.status))
            for level in levels
        ),
    )


def dashboard(shelf, inventory, inventory_page) -> None:
    snapshot, levels = inventory.overview(shelf.id)
    attention = sorted(
        (level for level in levels if level.status in (StockStatus.OUT_OF_STOCK, StockStatus.LOW_STOCK)),
        key=lambda level: level.approved_count,
    )
    page_title("Dashboard", "Monitor visible stock and see which products need attention.",
               update=utc_display(snapshot.approved_at) if snapshot else "Awaiting first scan")
    metrics = (
        ("Visible units", sum(level.approved_count or 0 for level in levels) if snapshot else "—", "inventory_2", ""),
        ("Monitored brands", len(levels), "category", ""),
        ("Low stock", sum(level.status == StockStatus.LOW_STOCK for level in attention) if snapshot else "—",
         "warning", "warning"),
        ("Out of stock", sum(level.status == StockStatus.OUT_OF_STOCK for level in attention) if snapshot else "—",
         "remove_shopping_cart", "danger"),
    )
    cards = "".join(
        f"<section class='kpi {status}'><div class='kpi-label'>{label}{icon(symbol)}</div>"
        f"<strong>{value}</strong></section>"
        for label, value, symbol, status in metrics
    )
    st.html(f"<div class='kpi-grid'>{cards}</div>")
    quantities, alerts = st.columns([1.65, 1])
    with quantities, st.container(border=True, key="stock-chart"):
        st.subheader("Product quantities")
        st.caption("Visible units from the latest approved scan")
        if snapshot and any(level.approved_count is not None for level in levels):
            stock_chart(levels)
        else:
            empty_state("bar_chart", "No approved quantities", "Approve a shelf scan to populate this chart.")
    with alerts, st.container(border=True, key="stock-alerts"):
        st.subheader("Stock alerts")
        if snapshot is None:
            empty_state("notifications", "Awaiting the first scan", "Alerts appear once counts are approved.")
        elif not attention:
            empty_state("check_circle", "All monitored products are in stock", "No quantity is below its threshold.")
        else:
            rows = "".join(
                f"<li><strong>{escape(level.product.name)}</strong>{status_badge(level.status)}</li>"
                for level in attention
            )
            st.html(f"<ul class='alert-list'>{rows}</ul>")
    with st.container(border=True, key="stock-overview"):
        heading, action = st.columns([3, 1], vertical_alignment="center")
        heading.subheader("Stock overview")
        action.page_link(inventory_page, label="View inventory", icon=":material/arrow_forward:", width="stretch")
        stock_table(levels)


def inventory_view(shelf, inventory) -> None:
    snapshot, levels = inventory.overview(shelf.id)
    page_title("Inventory", "Find approved product counts, stock status, and thresholds.",
               update=utc_display(snapshot.approved_at) if snapshot else "Awaiting first scan")
    with st.container(border=True, key="inventory-panel"):
        search, filter_column = st.columns([2, 1], vertical_alignment="bottom")
        query = search.text_input("Search products", placeholder="Search by product name").strip().casefold()
        active = filter_column.selectbox("Stock status", ("All statuses", *STATUS_LABELS.values()))
        matching = [
            level for level in levels
            if query in level.product.name.casefold()
            and (active == "All statuses" or STATUS_LABELS[level.status] == active)
        ]
        st.caption(f"{len(matching)} of {len(levels)} products")
        if matching:
            stock_table(matching)
        else:
            empty_state("search_off", "No matching products", "Clear the search or select a different stock status.")


def scan_selector(snapshots, key, *, selected=None):
    by_id = {snapshot.scan_id: snapshot for snapshot in snapshots}
    ids = list(by_id)
    scan_id = st.selectbox(
        "Approved scan", ids,
        index=ids.index(selected) if selected in by_id else 0,
        format_func=lambda scan_id: f"{utc_display(by_id[scan_id].approved_at)} · {scan_id[:8]}",
        key=key,
    )
    return by_id[scan_id]


def open_report(scan_id, reports_page):
    st.session_state.report_scan = scan_id
    st.switch_page(reports_page)


def scan_history(shelf, store, reports_page) -> None:
    page_title("Scan History", "Review past scans and compare predictions with the approved counts.")
    snapshots = store.history(shelf.id)
    with st.container(border=True, key="history-panel"):
        st.subheader("Approved scans")
        if not snapshots:
            empty_state("history", "No approved scans", "Approve a scan to start the shelf history.")
            return
        table(
            "Approved scan history",
            ("Approved at", "Scan reference", "Visible units", "Review"),
            (
                (utc_display(scan.approved_at), f"<span class='scan-reference'>{escape(scan.scan_id[:8])}</span>",
                 str(sum(row.approved for row in scan.counts)), "Empty shelf" if scan.empty_shelf_confirmed else "Approved")
                for scan in snapshots
            ),
        )
    with st.container(border=True, key="scan-detail"):
        st.subheader("Scan details")
        selected = scan_selector(snapshots, f"history_scan_{shelf.id}")
        st.caption(f"Model {selected.model_version}")
        table(
            "Prediction and approval comparison",
            ("Product", "AI count", "Approved units"),
            (
                (product_label(PRODUCT_NAMES[row.product_id]), str(row.predicted), str(row.approved))
                for row in selected.counts
            ),
        )
        st.button("Open report", icon=":material/arrow_forward:", on_click=open_report, args=(selected.scan_id, reports_page))


def reports(shelf, store) -> None:
    page_title("Reports", "Export approved shelf counts for a selected scan.")
    snapshots = store.history(shelf.id)
    with st.container(border=True, key="report-panel"):
        st.subheader("Inventory scan report")
        if not snapshots:
            empty_state("description", "No reports available", "An approved scan is required to export a CSV.")
            return
        settings, download = st.columns([2, 1], vertical_alignment="bottom")
        with settings:
            selected = scan_selector(snapshots, f"report_scan_{shelf.id}", selected=st.session_state.get("report_scan"))
        products = store.products_for(shelf.id)
        thresholds = {item.id: item.threshold for item in products}
        with download:
            st.download_button(
                "Download CSV", data=scan_csv(selected, products), file_name=f"shelf-scan-{selected.scan_id[:8]}.csv",
                mime="text/csv", icon=":material/download:", type="primary", on_click="ignore",
            )
        if selected.empty_shelf_confirmed:
            st.info("The reviewer confirmed that no monitored products were visible.")
        table(
            "Inventory report preview",
            ("Product", "AI count", "Approved units", "Stock status"),
            (
                (product_label(PRODUCT_NAMES[row.product_id]), str(row.predicted), str(row.approved),
                 status_badge(stock_status(row.approved, thresholds[row.product_id])))
                for row in selected.counts
            ),
        )
