"""Offline project portfolio for the interview walkthrough."""

from json import loads
from pathlib import Path

import streamlit as st


ASSETS = Path(__file__).resolve().parent / "assets" / "portfolio"


def move_topic(step):
    st.session_state["portfolio-topic"] += step


def show_portfolio():
    topics = loads((ASSETS / "topics.json").read_text(encoding="utf-8"))
    index = st.session_state.setdefault("portfolio-topic", 0)
    topic = topics[index]
    previous, counter, following = st.columns([1, 1, 1], vertical_alignment="center")
    previous.button("Previous project", on_click=move_topic, args=(-1,), disabled=index == 0)
    counter.markdown(f"**Project {index + 1} / {len(topics)}**")
    following.button("Next project", on_click=move_topic, args=(1,), disabled=index + 1 == len(topics))

    media, details = st.columns([1.45, 1])
    with media, st.container(gap="xxsmall"):
        st.subheader(topic["project"])
        st.caption(topic["context"])
        path = ASSETS / topic["animation"]
        if path.is_file():
            with st.container(key="portfolio-animation"):
                st.html(
                    "<style>.st-key-portfolio-animation img {"
                    "width: auto !important; max-width: 100%; max-height: min(23vh, 240px);"
                    "object-fit: contain; object-position: left center;"
                    "}</style>"
                )
                st.image(path.read_bytes(), width="content", alt=topic["alt"])
        else:
            st.info("Project animation unavailable.")
    with details:
        st.markdown(f"**Relevant Skills for R&B**  \n{topic['skills']}")
