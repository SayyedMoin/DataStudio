from pathlib import Path

import streamlit as st

from studio.config import connect

root = Path(__file__).resolve().parent
st.title(root.name)
with connect(root) as db:
    st.metric("Rows", db.execute("select count(*) from dataset").fetchall()[0][0])
    st.dataframe(db.sql("select * from dataset limit 500").df())
