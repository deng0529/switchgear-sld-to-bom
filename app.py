from contextlib import closing
from io import BytesIO

import streamlit as st
from PIL import Image

from switchgear.offline_snapshot import snapshot_path

from switchgear.comparison_ui import published_pdf, show_all_comparisons, show_comparison
from switchgear.breaker_review_ui import BOM_TAB, show_all_review_checks, show_confirmed_bom, show_specification_checks
from switchgear.sld_examples import anonymized_drawings, load_evidence_packs
from switchgear.sld_turso import DatabaseError, read_records


def render_pdf_page(content, page, page_count, rotation=0):
    import pypdfium2

    with closing(pypdfium2.PdfDocument(content)) as document:
        if len(document) != page_count or not 1 <= page <= len(document):
            raise ValueError("The configured page is invalid for this PDF.")
        with closing(document[page - 1]) as pdf_page, closing(pdf_page.render(scale=2, rotation=rotation)) as bitmap:
            output = BytesIO()
            with bitmap.to_pil() as image:
                image.thumbnail((1200, 540))
                image.save(output, format="PNG")
    return output.getvalue()


def select_example(key):
    st.session_state["selected_example"] = st.session_state[key] or None
    st.session_state.pop("drawing_preview", None)


def example_selector(packs, key):
    return st.selectbox(
        "Engineering example", ("", *packs), label_visibility="collapsed",
        format_func=lambda item: packs[item].drawing.title if item else "Please select the engineering example", key=key,
        on_change=select_example, args=(key,),
    )


def show_pdf(pack):
    drawing = anonymized_drawings()[pack.drawing.id]
    loaded_status = "Loaded from local snapshot" if snapshot_path() else "Loaded from R2"
    cached = st.session_state.get("drawing_preview")
    if cached is None or cached[0] != drawing or cached[1] != loaded_status:
        preview = None
        status = loaded_status
        try:
            preview = render_pdf_page(published_pdf(drawing), drawing.preferred_page,
                                      drawing.page_count, drawing.preview_rotation)
        except ValueError as error:
            status = str(error)
        except RuntimeError:
            status = "The PDF could not be rendered."
        cached = (drawing, status, preview)
        if preview is not None:
            st.session_state["drawing_preview"] = cached
    _, status, preview = cached[:3]
    st.caption(f"Anonymized sheet 1 of 1 · {status}")
    if preview is None:
        st.warning("Anonymized preview unavailable.")
    else:
        with Image.open(BytesIO(preview)) as image:
            width = min(262, max(1, round(image.width * 122 / image.height)))
        st.image(preview, width=width, alt=f"{drawing.title} symbols and rating annotations")


def breaker_requirements(reference, page):
    return [
        {"Feeder or device": row["circuit_label"], "Breaker type": row["values"].get("subtype") or "—",
         "Current": f"{row['values']['current_a']:g} A" if row["values"].get("current_a") is not None else "—",
         "Poles": row["values"].get("pole_label") or "—",
         "Source": row["source"] if row["basis"] == "Source-backed" else "Illustrative MVP assumption"}
        for row in reference["requirements"] if row["device"] == "Circuit breaker"
        and (not row["positions"] or any(position["sheet"] == page for position in row["positions"]))
    ]


def show_evidence_pack(pack, reference, rules):
    drawing_col, specification_col, rules_col = st.columns([1, 1.35, 1], border=True, gap="small")
    with drawing_col:
        st.markdown("**Anonymized SLD**")
        show_pdf(pack)
    with specification_col:
        st.markdown("**Technical Specification**")
        if reference is None:
            st.info("Reference not prepared")
        else:
            st.dataframe(breaker_requirements(reference, pack.source_pages[0]), height=148, hide_index=True,
                         alt="Circuit breaker requirements with feeder, type, current, poles and source.")
    with rules_col:
        st.markdown("**Validation Rules**")
        if rules is None:
            st.info("No validation rules published in Turso for this example.")
        else:
            st.dataframe(rules, height=148, hide_index=True, alt="Breaker counting, label, rating and review rules.")


def database_evidence(pack, *keys):
    try:
        return read_records(anonymized_drawings()[pack.drawing.id].id, keys)
    except DatabaseError as error:
        st.error(str(error))
        return {}


APP_TITLE = "Switchgear SLD-to-BOM Prototype"
st.set_page_config(page_title=APP_TITLE, layout="wide")
st.title(APP_TITLE)
st.caption("Review circuit breakers in a single-line diagram (SLD) and prepare a draft bill of materials (BOM).")
if snapshot_path():
    st.caption("Read-only mode. Approvals cannot be saved.")

destination = st.session_state.pop("breaker-next-tab", None)
if destination:
    st.session_state["workspace_tab"] = destination

active_tab = st.session_state.get("workspace_tab", "1. Drawings")
if active_tab != st.session_state.get("previous-workspace-tab"):
    selector_key = {
        "1. Drawings": "drawing",
        "2. Detection comparison": "compare_drawing",
        "3. Breaker review": "review_drawing",
        BOM_TAB: "bom_drawing",
    }.get(active_tab)
    if selector_key:
        st.session_state[selector_key] = (st.session_state.get("breaker-bom-example", "")
                                          if destination == BOM_TAB else "")
    st.session_state["previous-workspace-tab"] = active_tab

drawings_tab, compare_tab, review_tab, bom_tab = st.tabs(
    ["1. Drawings", "2. Detection comparison", "3. Breaker review",
     BOM_TAB],
    key="workspace_tab", on_change="rerun",
)
packs = load_evidence_packs()

with drawings_tab:
    if not st.session_state.get("drawing"):
        st.write("Choose a drawing to see its symbols, breaker specifications and validation rules.")
    drawing_pack = packs.get(example_selector(packs, "drawing"))
    if drawing_pack is not None and drawings_tab.open:
        records = database_evidence(drawing_pack, "specification", "breaker_rules")
        show_evidence_pack(drawing_pack, records.get("specification"), records.get("breaker_rules"))

with compare_tab:
    if compare_tab.open:
        if not st.session_state.get("compare_drawing"):
            st.write("Compare detection methods on one drawing or across all three examples.")
        selection = st.selectbox(
            "SLD example", ("", *packs, "all"),
            format_func=lambda item: "Select an SLD example" if not item else (
                "All three examples" if item == "all" else packs[item].drawing.title),
            key="compare_drawing", label_visibility="collapsed",
        )
        if selection == "all":
            show_all_comparisons(packs)
        elif selection:
            if st.session_state.get("selected_example") != selection:
                st.session_state["selected_example"] = selection
                st.session_state.pop("drawing_preview", None)
            show_comparison(packs[selection])

with review_tab:
    if review_tab.open:
        if not st.session_state.get("review_drawing"):
            st.write("Check detected breakers against the specifications and review any flagged differences.")
        selection = st.selectbox(
            "Engineering example", ("", *packs, "all"),
            format_func=lambda item: "Select an engineering example" if not item else (
                "All three examples" if item == "all" else packs[item].drawing.title),
            key="review_drawing", label_visibility="collapsed",
        )
        if selection == "all":
            show_all_review_checks(packs)
        elif selection:
            if st.session_state.get("selected_example") != selection:
                st.session_state["selected_example"] = selection
                st.session_state.pop("drawing_preview", None)
            show_specification_checks(packs[selection])

with bom_tab, st.container(gap="xxsmall"):
    if bom_tab.open:
        if not st.session_state.get("bom_drawing"):
            st.write("Choose a drawing to inspect the draft quantities and export the bill of materials.")
        selection = st.selectbox(
            "Engineering example", ("", *packs), label_visibility="collapsed", key="bom_drawing",
            format_func=lambda item: packs[item].drawing.title if item else "Select an engineering example",
        )
        if selection:
            show_confirmed_bom(packs[selection])
