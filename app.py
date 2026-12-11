"""SpendWise AI - run with:  streamlit run app.py"""
from datetime import date

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from spendwise import database as db
from spendwise.insights import month_slice, saving_insights
from spendwise.predictor import MIN_MONTHS, forecast_next_month
from spendwise.sample_data import generate

st.set_page_config(page_title="SpendWise AI", page_icon="💰", layout="wide")
st.title("💰 SpendWise AI")
st.caption("Smart expense tracker and spending predictor")

df = db.load_expenses()
saved_budget = db.get_budget()

with st.sidebar:
    st.header("Monthly budget")
    budget = st.number_input("Budget (₹)", min_value=1.0, value=float(saved_budget), step=1000.0)
    if budget != saved_budget:
        db.set_budget(budget)

    st.header("Add expense")
    with st.form("add", clear_on_submit=True):
        day = st.date_input("Date", date.today(), max_value=date.today())
        category = st.selectbox("Category", db.CATEGORIES)
        amount = st.number_input("Amount (₹)", min_value=0.0, step=50.0)
        note = st.text_input("Note")
        if st.form_submit_button("Save"):
            if amount > 0:
                db.add_expense(day, category, amount, note)
                st.rerun()
            else:
                st.error("Enter an amount greater than zero.")

dashboard, predict, records = st.tabs(["📊 Dashboard", "🔮 Prediction", "🧾 Transactions"])

with dashboard:
    if df.empty:
        st.info("No expenses yet. Add one in the sidebar, or load demo data.")
        if st.button("Load demo data"):
            db.add_expenses(generate())
            st.rerun()
    else:
        period = pd.Timestamp.today().to_period("M")
        now = month_slice(df, period)
        spent = now["amount"].sum()
        a, b, c = st.columns(3)
        a.metric("Spent this month", f"₹{spent:,.0f}")
        b.metric("Remaining", f"₹{budget - spent:,.0f}")
        c.metric("Budget used", f"{spent / budget:.0%}")
        st.progress(float(min(spent / budget, 1.0)))
        if spent > budget:
            st.error("Budget exceeded.")
        elif spent > 0.8 * budget:
            st.warning("More than 80% of the budget is used.")

        months = sorted(df["date"].dt.to_period("M").unique(), reverse=True)
        chosen = st.selectbox("Category breakdown for", months, format_func=lambda m: m.strftime("%B %Y"))
        by_cat = month_slice(df, chosen).groupby("category", as_index=False)["amount"].sum()
        left, right = st.columns(2)
        left.plotly_chart(px.pie(by_cat, names="category", values="amount", hole=0.5,
                                 title="Share by category"))
        right.plotly_chart(px.bar(by_cat.sort_values("amount"), x="amount", y="category",
                                  orientation="h", title="Amount by category (₹)"))
        trend = df.groupby(df["date"].dt.strftime("%Y-%m"))["amount"].sum().reset_index()
        fig = px.line(trend, x="date", y="amount", markers=True, title="Monthly spending trend")
        fig.add_hline(y=budget, line_dash="dash", annotation_text="Budget")
        fig.update_xaxes(type="category")
        st.plotly_chart(fig)

        st.subheader("💡 Saving insights")
        for tip in saving_insights(df, budget):
            st.info(tip)

with predict:
    result = forecast_next_month(df)
    if result is None:
        st.info(f"Prediction needs at least {MIN_MONTHS} completed months of history.")
    else:
        name = result.month.strftime("%B %Y")
        st.metric(f"Predicted spending for {name}", f"₹{result.amount:,.0f}")
        if result.mae is not None:
            st.write(f"Backtest average error: **₹{result.mae:,.0f}** "
                     f"(repeating last month: ₹{result.naive_mae:,.0f})")
        if result.amount > budget:
            st.warning(f"Forecast is ₹{result.amount - budget:,.0f} above your budget.")
        x = [m.strftime("%Y-%m") for m in result.history.index]
        fig = go.Figure([
            go.Scatter(x=x, y=result.history.values, mode="lines+markers", name="Actual"),
            go.Scatter(x=x, y=result.fitted, name="Trend line", line={"dash": "dot"}),
            go.Scatter(x=[result.month.strftime("%Y-%m")], y=[result.amount], mode="markers",
                       name="Forecast", marker={"size": 14, "symbol": "star"})])
        fig.update_xaxes(type="category")
        st.plotly_chart(fig)
        st.caption("A straight-line trend. It does not capture festivals, seasons or one-off purchases.")

with records:
    with st.expander("Import CSV (columns: date, category, amount, note)"):
        upload = st.file_uploader("CSV file", type="csv")
        if upload and st.button("Import"):
            try:
                count = db.add_expenses(pd.read_csv(upload))
                st.success(f"Imported {count} rows. Refresh the page to see them.")
            except (ValueError, pd.errors.ParserError) as err:
                st.error(str(err))
    if not df.empty:
        chosen_cats = st.multiselect("Filter by category", sorted(df["category"].unique()))
        view = df[df["category"].isin(chosen_cats)] if chosen_cats else df
        view = view.assign(date=view["date"].dt.date)
        st.dataframe(view, hide_index=True)
        st.download_button("Download CSV", view.drop(columns="id").to_csv(index=False),
                           "expenses.csv", "text/csv")
        labels = {r.id: f"#{r.id} | {r.date:%d %b %Y} | {r.category} | ₹{r.amount:,.0f}"
                  for r in df.itertuples()}
        target = st.selectbox("Delete a transaction", list(labels), format_func=labels.get)
        if st.button("Delete"):
            db.delete_expense(target)
            st.rerun()
