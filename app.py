"""Streamlit entry point."""

from secrets import randbits

import streamlit as st
from PIL import Image, UnidentifiedImageError

from tombola import MAX_CARDS, generate_pdf

st.set_page_config(page_title="Cartelle della tombola", page_icon="🎟️")
st.title("Cartelle della tombola")
st.caption("PDF A4 orizzontale, fino a sei cartelle per foglio.")

with st.form("tombola"):
    count = st.number_input("Numero di cartelle *", min_value=1, max_value=MAX_CARDS,
                            value=None, step=1, placeholder="Es. 60")
    title = st.text_input("Titolo (facoltativo)", max_chars=80)
    seed_input = st.text_input(
        "Seed (facoltativo)", max_chars=80,
        help="Inserisci lo stesso seed e lo stesso numero di cartelle per riprodurre le estrazioni.",
    )
    logo = st.file_uploader("Logo (facoltativo)", type=["png", "jpg", "jpeg", "webp"])
    submitted = st.form_submit_button("Genera PDF", type="primary")

if submitted:
    st.session_state.pop("result", None)
    if count is None:
        st.error("Inserisci il numero di cartelle.")
    elif logo is not None and logo.size > 5_000_000:
        st.error("Il logo può pesare al massimo 5 MB.")
    else:
        seed = seed_input.strip() or str(randbits(64))
        try:
            pdf = generate_pdf(int(count), seed, title.strip(), logo.getvalue() if logo else None)
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
            st.error("Il logo non è leggibile. Carica un'immagine PNG, JPEG o WebP valida.")
        except ValueError as error:
            st.error(str(error))
        else:
            st.session_state["result"] = (pdf, seed)

if "result" in st.session_state:
    pdf, seed = st.session_state["result"]
    st.caption("Seed usato")
    st.code(seed, language=None)
    st.download_button("Scarica il PDF", pdf, "cartelle_tombola.pdf", "application/pdf")
