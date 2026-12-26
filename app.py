import pandas as pd, plotly.express as px, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    d = pd.read_parquet("data/orders_clean.parquet")
    d["week"] = pd.Timestamp("2026-08-03") + pd.to_timedelta((d.week_no - 1) * 7, "D")
    d["hour_band"] = pd.cut(d.hr, [-1, 3, 11, 17, 21, 23],
        labels=["00-04 night", "06-12", "12-18", "18-22", "22-24"]).astype(str)
    return d

d = load()
st.title("Zippto Night Owl")
st.caption("Cleaned, delivered orders. IST. Night = 00:00-04:00. Launch = 28 Sep 2026. "
           "Night store cost (Rs 2,300 per store-night) is allocated over that store-night's orders.")
with st.sidebar:
    st.header("Filters")
    period = st.radio("Period", ["Since launch", "All 16 weeks", "Before launch"])
    cities = st.multiselect("City", sorted(d.city.unique()))
    bands = st.multiselect("Hour band", ["00-04 night", "06-12", "12-18", "18-22", "22-24"])
    weeks = st.slider("Weeks", 1, 16, (1, 16))
    groups = st.multiselect("Experiment group", ["control", "free_delivery"])
f = d[d.week_no.between(*weeks)]
if period != "All 16 weeks":
    f = f[f.since_launch == (period == "Since launch")]
for col, sel in [("city", cities), ("hour_band", bands), ("experiment_group", groups)]:
    if sel:
        f = f[f[col].isin(sel)]
if f.empty:
    st.warning("No orders match these filters."); st.stop()

counts = f.customer_id.value_counts()
k = st.columns(6)
k[0].metric("Orders", f"{len(f):,}")
k[1].metric("GMV", f"₹{f.gmv.sum()/1e7:.2f} Cr")
k[2].metric("AOV", f"₹{f.gmv.mean():.0f}")
k[3].metric("Margin / order", f"₹{f.contribution.mean():.2f}")
k[4].metric("Repeat rate", f"{(counts >= 2).mean():.1%}", help="Customers with 2+ orders within the current filters")
k[5].metric("On time", f"{f.on_time.mean():.1%}", help="Night promise is 15 min, day is 10 min")

def summary(by):
    g = f.groupby(by, observed=True)
    out = g.agg(orders=("gmv", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                margin_per_order=("contribution", "mean"), on_time=("on_time", "mean")).reset_index()
    rep = f.groupby([by, "customer_id"], observed=True).size().ge(2).groupby(level=0).mean()
    out["repeat_rate"] = out[by].map(rep)
    return out

names = {"Orders": "orders", "GMV": "gmv", "AOV": "aov", "Margin per order": "margin_per_order",
         "Repeat rate": "repeat_rate", "On-time %": "on_time"}
metric = names[st.selectbox("Chart metric", list(names))]
left, right = st.columns(2)
left.plotly_chart(px.line(summary("week"), x="week", y=metric, title="By week", markers=True), width="stretch")
right.plotly_chart(px.bar(summary("hour_band"), x="hour_band", y=metric, title="By hour band"), width="stretch")

st.subheader("Drill down: city → store → hour → orders")
st.dataframe(summary("city"), hide_index=True, width="stretch")
city = st.selectbox("City to open", sorted(f.city.unique()))
f = f[f.city == city]
st.dataframe(summary("store_id"), hide_index=True, width="stretch")
store = st.selectbox("Store to open", sorted(f.store_id.unique()))
f = f[f.store_id == store]
st.dataframe(summary("hr"), hide_index=True, width="stretch")
hour = st.selectbox("Hour to open", sorted(f.hr.unique()))
rows = f[f.hr == hour]
st.caption(f"{len(rows):,} orders (first 500 shown)")
st.dataframe(rows[["order_id", "ts_ist", "customer_id", "experiment_group", "gmv", "discount",
                   "delivery_fee", "refunded", "contribution", "on_time"]].head(500), hide_index=True)

st.divider()
st.subheader("Experiment: weekly lift in night orders per assigned user (not affected by filters)")
w = pd.read_csv("data/weekly_lift.csv")
st.plotly_chart(px.line(w, x="week_no", y="lift_pct", error_y=w.hi - w.lift_pct, markers=True), width="stretch")
st.dataframe(pd.read_csv("data/experiment_results.csv"), hide_index=True)
st.subheader("Night P&L scenarios (modelled, per 8 weeks)")
st.dataframe(pd.read_csv("data/scenarios.csv"), hide_index=True)
st.subheader("Bonus: 4-week night order forecast")
st.plotly_chart(px.line(pd.read_csv("data/forecast.csv"), x="date", y="forecast", color="city"), width="stretch")
