import streamlit as st

st.set_page_config(page_title="SwaSent · Swahili sentiment", page_icon="favicon.png", layout="centered")
st.logo("logo.png", size="large")  # the official SwaSent logo (same as swasent.site.je)
pages = [st.Page("public.py", title="SwaSent", default=True), st.Page("admin.py", title="Admin", url_path="admin")]
st.navigation(pages, position="hidden").run()
