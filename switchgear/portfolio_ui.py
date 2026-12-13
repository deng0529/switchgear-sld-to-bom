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
    with skills, st.container(border=True, gap="small"):
        st.markdown("**Cross-disciplinary Capabilities**")
        sources, types = st.columns(2, gap="small")
        sources.markdown(
            ":blue[**Diverse Data Sources**]  \n"
            "Companies House · NASA · LCL · NESO · IoT Sensors · Spectroscopy"
        )
        types.markdown(
            ":green[**Diverse Data Types**]  \n"
            "Documents · Images · Text · Time Series · Control Signals · Spectra · Expert Knowledge"
        )
        methods, applications = st.columns(2, gap="small")
        methods.markdown(
            ":violet[**Diverse Methodologies**]  \n"
            "ML · Deep Learning · Physical Modelling · Estimation · Optimisation · Control · Explainable AI · LLMs"
        )
        applications.markdown(
            ":orange[**Cross-industry Applications**]  \n"
            "Power Systems · Energy · Buildings · Batteries · Biotechnology · Insurance · Engineering"
        )
        with st.container(key="portfolio-closing", gap="xxsmall"):
            st.html("<style>.st-key-portfolio-closing hr { margin: 0.25rem 0; }</style>")
            st.divider()
            st.markdown(
                ":blue[My experience with diverse data sources, data types, methods and industries gives me a strong "
                "foundation for this project. I also bring a genuine passion for this work, together with the "
                "patience and persistence to see it through.]",
                text_alignment="left",
            )
