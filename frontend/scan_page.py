"""Photo upload, review, and approval for the selected shelf."""

from html import escape
import logging

import streamlit as st

from app.inference import DetectionMode, InferenceError, InvalidImage, ModelUnavailable
from app.inventory import InvalidCounts, ReviewRequired
from app.storage import InventoryStorageError, ScanConflict
from frontend.components import page_title, table
from frontend.presentation import PRODUCT_NAMES, photo_previews

LOG = logging.getLogger(__name__)
REVIEW_CONFIDENCE = 0.60
MODE_LABELS = {
    DetectionMode.STANDARD: "Standard Mode",
    DetectionMode.CROWDED: "Crowded Shelf Mode",
}
MODE_HELP = {
    DetectionMode.STANDARD: "Use for clear, close photos with larger, well-spaced products.",
    DetectionMode.CROWDED: "Use for tightly packed shelves with smaller products. Scans may take longer.",
}


def clear_review(reset_upload: bool = False) -> None:
    st.session_state.pop("shelf_review", None)
    if reset_upload:
        st.session_state.upload_number += 1


def scan_shelf(shelf, inventory, history_page) -> None:
    page_title("Scan Shelf", "Upload a shelf photo and verify visible quantities before saving.")
    if saved := st.session_state.pop("saved_scan", None):
        st.success(f"Inventory updated. {saved} visible units were approved.")
        st.page_link(history_page, label="View scan history", icon=":material/history:")
    upload_panel, guide = st.columns([1.75, 1])
    with guide, st.container(border=True, key="photo-guide"):
        st.subheader("Photo checklist")
        st.markdown(
            "- Keep the full shelf in frame.\n"
            "- Make sure the front labels are visible.\n"
            "- Avoid glare and blurred packaging."
        )
        st.caption("JPEG or PNG, up to 10 MiB and 16 million pixels.")
    with upload_panel, st.container(border=True, key="upload"):
        st.subheader("Shelf photo")
        draft = st.session_state.get("shelf_review")
        if draft is not None:
            st.session_state.detection_mode = draft[0].prediction.mode
        with st.container(key="detection-mode"):
            mode = st.radio(
                "Detection mode", tuple(DetectionMode), format_func=MODE_LABELS.__getitem__,
                horizontal=True, key="detection_mode", disabled=draft is not None,
            )
            st.caption(MODE_HELP[mode])
        upload = st.file_uploader(
            "Drag and drop or browse for a shelf photo",
            type=["jpg", "jpeg", "png"], help="Upload one JPEG or PNG, up to 10 MiB and 16 million pixels.",
            key=f"shelf_photo_{st.session_state.upload_number}", on_change=clear_review,
        )
        analyze_key = f"analyze_{upload.file_id}" if upload is not None else "analyze_pending"
        if st.button("Analyze photo", key=analyze_key, type="primary", icon=":material/center_focus_strong:",
                     disabled=upload is None or draft is not None):
            clear_review()
            try:
                with st.spinner("Detecting products in your photo…", show_time=True):
                    content = upload.getvalue()
                    review = inventory.prepare_review(shelf.id, content, mode=mode)
                    st.session_state.shelf_review = (review, *photo_previews(content, review.prediction))
                st.rerun()
            except InvalidImage as error:
                st.error(str(error))
            except ModelUnavailable:
                st.error(f"{MODE_LABELS[mode]} could not load. Check its local weights and configuration, then retry.")
            except InferenceError:
                st.error("The detector could not analyze this photo. Try another shelf photo.")
    if draft := st.session_state.get("shelf_review"):
        show_review(inventory, *draft)


def show_review(inventory, review, original, annotated) -> None:
    with st.container(border=True, key="comparison"):
        st.subheader("Detection preview")
        st.caption(f"{MODE_LABELS[review.prediction.mode]} · Model {review.prediction.model_version}")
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
                    "Detected product boxes",
                    ("Product", "Model confidence", "Review flag"),
                    ((escape(PRODUCT_NAMES[box.product_id]), f"{box.confidence:.0%}",
                      "Check detection" if box.confidence < REVIEW_CONFIDENCE else "—") for box in detections),
                )
            else:
                st.info("The model found no matching products. Check the photo before approving zero counts.")
    predictions = review.prediction.counts
    with st.container(key="review-panel"), st.form(f"review_{review.scan_id}", enter_to_submit=False):
        st.subheader("Verify quantities")
        st.caption("Enter the number of visible units for every brand. The approved counts will replace this shelf's current counts.")
        brand, predicted, approved = st.columns([1.5, 1, 1.15], vertical_alignment="center")
        brand.markdown("**Brand**")
        predicted.markdown("**AI prediction**")
        approved.markdown("**Approved quantity**")
        counts = {}
        for product in review.products:
            brand, predicted, approved = st.columns([1.5, 1, 1.15], vertical_alignment="center")
            brand.markdown(f"**{product.name}**")
            predicted.markdown(str(predictions[product.id]))
            counts[product.id] = approved.number_input(
                f"Approved {product.name}", value=predictions[product.id], min_value=0,
                max_value=2**53 - 1, step=1, label_visibility="collapsed",
                key=f"approved_{review.scan_id}_{product.id}",
            )
        empty = st.checkbox("I confirm no monitored products are visible")
        with st.container(key="review-actions"):
            approve_action, cancel_action = st.columns([1.35, 1])
            confirm = approve_action.form_submit_button(
                "Confirm inventory", type="primary", icon=":material/check:", width="stretch", wrap=True,
            )
            cancel = cancel_action.form_submit_button("Cancel review", width="stretch", wrap=True)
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
