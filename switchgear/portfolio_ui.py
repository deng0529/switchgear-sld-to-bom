"""Offline project portfolio for the interview walkthrough."""

from json import loads
from pathlib import Path

import streamlit as st


ASSETS = Path(__file__).resolve().parents[1] / "assets" / "portfolio"


def show_portfolio():
    topics = loads((ASSETS / "topics.json").read_text(encoding="utf-8"))
    with st.container(key="ktp-projects"):
        st.html(
            "<style>.st-key-ktp-projects img {"
            "width: 100%; height: clamp(150px, 27vh, 250px); object-fit: contain;"
            "}</style>"
        )
        for start in range(0, len(topics), 3):
            row = topics[start:start + 3]
            for column, topic in zip(st.columns(len(row)), row, strict=True):
                with column, st.container(gap="xxsmall"):
                    path = ASSETS / topic["animation"]
                    if path.is_file():
                        st.image(path.read_bytes(), width="stretch", alt=topic["alt"])
                    else:
                        st.info("Project animation unavailable.")
                    st.markdown(f"**{topic['project']}**")
    st.subheader("Skills relevant to the KTP project")
    st.markdown("\n".join(f"- {topic['project']} · **{topic['skills']}**" for topic in topics))
