
import streamlit as st
import pandas as pd
from pathlib import Path

HISTORY = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "training_history.csv"
)

st.set_page_config(
    page_title="Ganon-AI",
    page_icon="📊",
    layout="wide"
)

st.title("GANON-AI")
st.caption("Competitive Pokémon AI - Training Dashboard")


@st.fragment(run_every="2s")
def dashboard():

    if not HISTORY.exists():
        st.info("Esperando combates...")
        return

    df = pd.read_csv(HISTORY).dropna()

    if df.empty:
        return

    latest = df.iloc[-1]

    games = int(latest["games"])
    wins = int(latest["wins"])

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Combates", games)
    c2.metric("Victorias", wins)
    c3.metric("No ganados", games - wins)
    c4.metric("Win Rate", f"{latest['win_rate']:.2f}%")

    st.divider()

    st.subheader("Evolución del rendimiento")

    st.line_chart(
        df.set_index("games")["win_rate"]
    )

    st.subheader("Victorias y combates no ganados")

    df["no_ganados"] = df["games"] - df["wins"]

    st.line_chart(
        df.set_index("games")[["wins", "no_ganados"]]
    )

    st.subheader("Historial de combates")

    st.dataframe(
        df.tail(50).iloc[::-1],
        hide_index=True
    )


dashboard()
