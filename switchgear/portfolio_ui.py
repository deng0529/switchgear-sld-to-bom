"""Offline project portfolio for the interview walkthrough."""

from json import loads
from pathlib import Path

import streamlit as st


ASSETS = Path(__file__).resolve().parents[1] / "assets" / "portfolio"


def show_portfolio():
    topics = loads((ASSETS / "topics.json").read_text(encoding="utf-8"))
    gallery, skills = st.columns([1.35, 1], gap="medium")
    with gallery, st.container(key="ktp-projects", gap="small"):
        st.html(
            "<style>.st-key-ktp-projects img {"
            "display: block; width: 100%; height: auto; aspect-ratio: 16 / 10;"
            "object-fit: contain; background: var(--st-secondary-background-color, #eff5f8);"
            "}"
            "</style>"
        )
        for start in range(0, len(topics), 3):
            row = topics[start:start + 3]
            for column, topic in zip(st.columns(len(row), gap="small"), row, strict=True):
                with column:
                    path = ASSETS / topic["animation"]
                    if path.is_file():
                        st.image(path.read_bytes(), width="stretch", alt=topic["alt"])
                    else:
                        st.info("Project animation unavailable.")
    with skills:
        st.markdown("\n".join(f"- {topic['project']} · **{topic['skills']}**" for topic in topics))
