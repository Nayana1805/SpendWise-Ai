# SpendWise AI - Smart Expense Tracker & Spending Predictor

## Features
- Add, filter, delete, import and export transactions (stored in SQLite)
- Monthly budget tracking with warnings
- Plotly dashboard: category share, category totals, monthly trend
- Linear Regression forecast with a walk-forward backtest against a simple baseline
- Rule-based saving insights

## Run in VS Code
1. Install Python 3.10+ and the VS Code Python extension.
2. Unzip, then **File > Open Folder** > `SpendWise-AI`.
3. Open a terminal and run:

       python -m venv .venv
       .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
       pip install -r requirements.txt
       streamlit run app.py

   Or select the `.venv` interpreter and press **F5**.
4. Click **Load demo data**, or import `data/sample_expenses.csv` (use one, not both).
   Delete `data/spendwise.db` to start fresh with your own expenses.

Run tests with `python -m pytest`.

## Structure
    app.py                  Streamlit interface
    spendwise/database.py   SQLite storage and validation
    spendwise/predictor.py  Linear Regression forecast
    spendwise/insights.py   Saving tips
    spendwise/sample_data.py  Demo data generator
    tests/test_core.py      Unit tests

## How the prediction works
Completed months are summed and a line is fitted (month number -> total). The line is extended
to the current month. The unfinished month is left out of training. At least 3 months are needed.
The backtest appears from 4 months.

## Limitations
Single user, no login. A straight line cannot model seasonality or one-off purchases.
Demo data is fictional.

## Possible extensions
Per-category budgets, seasonal models, user accounts, recurring expenses.
