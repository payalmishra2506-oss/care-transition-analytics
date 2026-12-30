import plotly.express as px, plotly.graph_objects as go, streamlit as st
from core import *

st.set_page_config("Care Transition Analytics", layout="wide")
st.title("Care Transition Efficiency & Placement Outcomes")
src = st.sidebar.file_uploader("UAC dataset (CSV)", type="csv") or "HHS_Unaccompanied_Alien_Children_Program.csv"
try: df = load(src)
except FileNotFoundError: st.info("Upload the CSV in the sidebar."); st.stop()

lo, hi = df.date.min().date(), df.date.max().date()
rng = st.sidebar.date_input("Date range", (lo, hi), lo, hi)
if len(rng) != 2: st.stop()
d = df[df.date.dt.date.between(*rng)]
if d.empty: st.warning("No data in this range."); st.stop()
ratios = st.sidebar.multiselect("Ratio metrics", ["transfer_eff","discharge_eff"], ["discharge_eff"])
limit = st.sidebar.slider("Alert: 7-report average net backlog above", 0, 500, 50)

for col, (name, v) in zip(st.columns(5), kpis(d).items()):
    col.metric(name.split(" (")[0], f"{v:.3f}", help=name)
roll = d.backlog.rolling(7, min_periods=1).mean()
if roll.iloc[-1] > limit: st.error(f"Backlog alert: latest average is {roll.iloc[-1]:.0f} per report.")
else: st.success("Latest backlog is within the threshold.")

t1, t2, t3, t4 = st.tabs(["Pipeline flow","Efficiency","Bottlenecks","Outcome trends"])
with t1:
    st.plotly_chart(go.Figure(go.Sankey(
        node=dict(label=["CBP custody","Transferred to HHS","Discharged to sponsors"]),
        link=dict(source=[0,1], target=[1,2], value=[d.transfers.sum(), d.discharges.sum()]))))
    st.caption("Totals for the period. Discharges can include children who entered earlier.")
    st.plotly_chart(px.line(d, x="date", y=["cbp","hhs"], title="Care load"))
with t2:
    if ratios: st.plotly_chart(px.line(d, x="date", y=ratios))
    st.subheader("Weekday vs weekend"); st.dataframe(day_type(d))
with t3:
    fig = px.bar(d, x="date", y="backlog", title="Transfers minus discharges")
    fig.add_scatter(x=d.date, y=roll, name="7-report average"); fig.add_hline(y=limit, line_dash="dash")
    st.plotly_chart(fig)
    st.subheader("Sustained imbalance (7+ reports)"); st.dataframe(stagnation(d))
with t4:
    m = monthly(d).reset_index()
    st.plotly_chart(px.line(m, x="date", y="discharges", title="Monthly placements"))
    st.plotly_chart(px.line(m, x="date", y="discharge_eff", title="Discharge effectiveness"))
