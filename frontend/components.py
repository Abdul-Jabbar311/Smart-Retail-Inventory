"""Shared labels, surfaces, and tables for the inventory workspace."""

from datetime import timezone
from html import escape

import streamlit as st

from app.inventory import StockStatus
from frontend.presentation import STATUS_LABELS


def icon(name: str, css_class: str = "") -> str:
    return f"<span class='retail-icon {css_class}' aria-hidden='true'>{name}</span>"


def utc_display(timestamp) -> str:
    return timestamp.astimezone(timezone.utc).strftime("%d %b %Y, %H:%M UTC")


def page_title(title: str, detail: str, *, update: str | None = None) -> None:
    with st.container(key="page-heading"):
        if update:
            heading, timestamp = st.columns([3, 2], vertical_alignment="bottom")
            timestamp.html(
                f"<div class='page-update'>{icon('schedule')}"
                f"<span>Last approved update<strong>{escape(update)}</strong></span></div>"
            )
        else:
            heading = st.container()
        with heading:
            st.title(title)
            st.html(f"<p class='page-description'>{escape(detail)}</p>")


def status_badge(status: StockStatus) -> str:
    return f"<span class='stock-pill {status.value}'>{STATUS_LABELS[status]}</span>"


def product_label(name: str) -> str:
    return f"<span class='product-label'>{icon('inventory_2')}<strong>{escape(name)}</strong></span>"


def table(label, headers, rows) -> None:
    """Render a scrollable, labelled table. Callers escape text before adding it to a cell."""
    columns = "".join(f"<th scope='col'>{escape(heading)}</th>" for heading in headers)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    st.html(
        f"<div class='inventory-table' tabindex='0' role='region' aria-label='{escape(label)}'>"
        f"<table><thead><tr>{columns}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def empty_state(symbol: str, title: str, detail: str) -> None:
    st.html(
        f"<div class='retail-empty'>{icon(symbol)}<div>"
        f"<strong>{escape(title)}</strong><p>{escape(detail)}</p></div></div>"
    )
