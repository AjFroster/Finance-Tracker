import pandas as pd
import streamlit as st
from sqlalchemy import select

from app.database import SessionLocal
from app import models

st.set_page_config(page_title="Finance Dashboard", layout="wide")
st.title("Finance Dashboard")


@st.cache_data(ttl=300)
def load_accounts() -> pd.DataFrame:
    with SessionLocal() as db:
        rows = db.execute(select(models.Account).order_by(models.Account.name)).scalars().all()
    return pd.DataFrame([{"name": a.name, "type": a.type} for a in rows])


@st.cache_data(ttl=300)
def load_transactions() -> pd.DataFrame:
    with SessionLocal() as db:
        rows = db.execute(
            select(models.Transaction).order_by(models.Transaction.date.desc())
        ).scalars().all()
    return pd.DataFrame([{
        "date": t.date,
        "description": t.description,
        "amount": float(t.amount),
        "category": t.category,
        "account": t.account,
    } for t in rows])


col_accounts, col_transactions = st.columns([1, 3])

with col_accounts:
    st.subheader("Accounts")
    df_accounts = load_accounts()
    if df_accounts.empty:
        st.info("No accounts yet.")
    else:
        st.dataframe(df_accounts, use_container_width=True, hide_index=True)

with col_transactions:
    st.subheader("Transactions")
    df_txns = load_transactions()
    if df_txns.empty:
        st.info("No transactions yet.")
    else:
        st.dataframe(df_txns, use_container_width=True, hide_index=True)
