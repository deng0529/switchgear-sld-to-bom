"""Offline project portfolio for the interview walkthrough."""

from json import loads
from pathlib import Path

import streamlit as st


ASSETS = Path(__file__).resolve().parent / "assets" / "portfolio"


def show_portfolio():
    topics = loads((ASSETS / "topics.json").read_text(encoding="utf-8"))
    st.markdown("**Experience relevant to the KTP project**")
    with st.container(key="ktp-projects"):
        st.html(
            "<style>.st-key-ktp-projects img {"
            "width: 100%; aspect-ratio: 4 / 3; object-fit: contain;"
            "}</style>"
        )
        for column, topic in zip(st.columns(len(topics), gap="small"), topics, strict=True):
            with column, st.container(gap="xxsmall"):
                path = ASSETS / topic["animation"]
                if path.is_file():
                    st.image(path.read_bytes(), width="stretch", alt=topic["alt"])
                else:
                    st.info("Project animation unavailable.")
                st.markdown(f"**{topic['project']}**")
                st.caption(topic["skills"])
