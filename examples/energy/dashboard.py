from pathlib import Path

import streamlit as st

from examples.energy.config import ROOT, connect


def dashboard(root: Path):
    st.set_page_config(page_title="Meter review", layout="wide")
    st.caption("DATASTUDIO   /   JANUARY 2026   /   SYNTHETIC DATA")
    st.title("Meter review")
    if (root / "data/.publishing").exists():
        st.warning(
            "Refresh active or interrupted. Wait for completion or see docs/ARCHITECTURE.md."
        )
        return
    if not all(
        (root / "data/gold" / name).exists() for name in ["FactDaily.parquet", "DimMeter.parquet"]
    ):
        st.info("Run ds.cmd --project @energy build and refresh this tab.")
        return
    with connect(root) as db:
        options = [
            r[0] for r in db.execute("SELECT DISTINCT segment FROM meters ORDER BY 1").fetchall()
        ]
        segment = st.selectbox("Segment", ["All", *options])
        df = db.execute(
            """SELECT day_utc,meter_id,segment,status,missing_slots,signed_gap_kwh,abs_gap_gbp
        FROM daily JOIN meters USING(meter_id) WHERE ?='All' OR segment=?
        ORDER BY day_utc,meter_id""",
            [segment, segment],
        ).df()
    a, b, c = st.columns(3)
    a.metric("Supply points", f"{df.meter_id.nunique():,}")
    b.metric("Missing half-hours", f"{df.missing_slots.sum():,}")
    c.metric("Billing review", f"£{df.loc[df.status == 'Check billing', 'abs_gap_gbp'].sum():,.2f}")
    st.caption(
        "Incomplete days go to reading recovery. Review amounts are illustrative differences, not losses."
    )
    st.subheader("Daily billing differences in GBP")
    st.bar_chart(df.groupby("day_utc")["abs_gap_gbp"].sum(), color="#149580")
    action = st.radio("Action", ["Check billing", "Recover readings"], horizontal=True)
    work = df[df.status == action].sort_values(
        ["abs_gap_gbp", "day_utc", "meter_id"], ascending=[False, True, True]
    )
    st.caption(f"Showing the first {min(500, len(work)):,} of {len(work):,} meter-days.")
    st.dataframe(work.head(500), hide_index=True)


if __name__ == "__main__":
    dashboard(ROOT)
