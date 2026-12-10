"""Offline project portfolio for the interview walkthrough."""

from json import loads
from pathlib import Path

import streamlit as st


ASSETS = Path(__file__).resolve().parent / "assets" / "portfolio"


def move_topic(step):
    st.session_state["portfolio-topic"] += step
    st.session_state["portfolio-image"] = 0


def move_image(step):
    st.session_state["portfolio-image"] += step


def show_portfolio():
    topics = loads((ASSETS / "topics.json").read_text(encoding="utf-8"))
    index = st.session_state.setdefault("portfolio-topic", 0)
    image_index = st.session_state.setdefault("portfolio-image", 0)
    topic = topics[index]
    st.caption("Connecting research and industrial AI experience to R&B Switchgear's digital transformation.")
    previous, counter, following = st.columns([1, 1, 1], vertical_alignment="center")
    previous.button("Previous topic", on_click=move_topic, args=(-1,), disabled=index == 0)
    counter.markdown(f"**Topic {index + 1} / {len(topics)}**")
    following.button("Next topic", on_click=move_topic, args=(1,), disabled=index + 1 == len(topics))
    st.subheader(topic["title"])
    st.markdown(f"**{topic['project']}** · {topic['organisation']}")
    st.caption(topic["status"])

    media, details = st.columns([1.8, 1])
    with media:
        assets = topic["images"]
        asset = assets[image_index] if assets else None
        path = ASSETS / asset["path"] if asset else None
        if path and path.is_file():
            st.image(str(path), caption=asset["caption"], width=600, alt=asset["caption"])
            if asset.get("source"):
                st.markdown(f"[Image source]({asset['source']})")
        else:
            st.info("Project image unavailable. The project source is listed alongside.")
        if len(assets) > 1:
            back, position, forward = st.columns(3, vertical_alignment="center")
            back.button("Previous image", on_click=move_image, args=(-1,), disabled=image_index == 0)
            position.caption(f"Image {image_index + 1} / {len(assets)}")
            forward.button("Next image", on_click=move_image, args=(1,), disabled=image_index + 1 == len(assets))
    with details:
        st.markdown("**Key Technologies**")
        st.write(" · ".join(topic["technologies"]))
        st.markdown("**Relevance to R&B Switchgear**")
        st.write(topic["relevance"])
        for source in topic["sources"]:
            st.markdown(f"[{source['label']}]({source['url']})")
    st.markdown("**Applied AI · Trustworthy Decision Intelligence · Engineering Optimisation · Knowledge Transfer**")
