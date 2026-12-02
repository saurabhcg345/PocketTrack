
import streamlit as st
import sqlite3
import pandas as pd
from datetime import date

st.set_page_config(
    page_title="PocketTrack",
    page_icon="💰",
    layout="wide"
)

DB_FILE = "pockettrack.db"
def initialize_budget_table():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month INTEGER NOT NULL,
                year INTEGER NOT NULL,
                amount REAL NOT NULL,
                UNIQUE(month, year)
            )
        """)


def get_budget(month, year):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT amount FROM budgets WHERE month=? AND year=?",
            (month, year)
        ).fetchone()

    return row[0] if row else 0.0


def save_budget(month, year, amount):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO budgets (month, year, amount)
            VALUES (?, ?, ?)
            ON CONFLICT(month, year)
            DO UPDATE SET amount=excluded.amount
        """, (month, year, amount))

# DATABASE FUNCTIONS

def get_connection():
    return sqlite3.connect(DB_FILE)


def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                description TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                date TEXT NOT NULL
            )
        """)


def get_transactions():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id, type, description, amount, category, date
            FROM transactions
            ORDER BY date DESC, id DESC
        """).fetchall()

    return [
        {
            "id": r[0],
            "type": r[1],
            "description": r[2],
            "amount": r[3],
            "category": r[4],
            "date": date.fromisoformat(r[5])
        }
        for r in rows
    ]


def add_transaction(t_type, description, amount, category, t_date):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO transactions
            (type, description, amount, category, date)
            VALUES (?, ?, ?, ?, ?)
        """, (
            t_type, description, amount,
            category, t_date.isoformat()
        ))


def update_transaction(t_id, t_type, description, amount, category, t_date):
    with get_connection() as conn:
        conn.execute("""
            UPDATE transactions
            SET type=?, description=?, amount=?, category=?, date=?
            WHERE id=?
        """, (
            t_type, description, amount,
            category, t_date.isoformat(), t_id
        ))


def delete_transaction(t_id):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM transactions WHERE id=?",
            (t_id,)
        )


# INITIALIZE

initialize_database()
initialize_budget_table()
if "edit_transaction" not in st.session_state:
    st.session_state.edit_transaction = None

transactions = get_transactions()


# NAVIGATION

st.title("💰 PocketTrack")
st.caption("Your personal finance manager")

page = st.sidebar.selectbox(
    "Navigation",
    ["Dashboard", "Add Transaction", "All Transactions", "Monthly Reports", "Budget Tracker"]
)


# FINANCIAL TOTALS

income = sum(
    t["amount"] for t in transactions
    if t["type"] == "Income"
)

expenses = sum(
    t["amount"] for t in transactions
    if t["type"] == "Expense"
)

balance = income - expenses


# DASHBOARD

if page == "Dashboard":

    st.subheader("Financial Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Income", f"₹{income:,.2f}")
    col2.metric("Total Expenses", f"₹{expenses:,.2f}")
    col3.metric("Available Balance", f"₹{balance:,.2f}")

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("📊 Expense Breakdown")

        category_totals = {}

        for t in transactions:
            if t["type"] == "Expense":
                category_totals[t["category"]] = (
                    category_totals.get(t["category"], 0)
                    + t["amount"]
                )

        if category_totals:
            chart_data = pd.DataFrame(
                list(category_totals.items()),
                columns=["Category", "Amount"]
            )

            st.bar_chart(
                chart_data,
                x="Category",
                y="Amount"
            )
        else:
            st.info("Add expenses to see your chart.")

    with right:
        st.subheader("💸 Recent Transactions")

        if transactions:
            for t in transactions[:5]:
                st.write(
                    f"**{t['description']}** — "
                    f"{t['type']} — ₹{t['amount']:,.2f}"
                )
        else:
            st.info("No transactions yet.")


# ADD TRANSACTION

elif page == "Add Transaction":

    st.subheader("➕ Add New Transaction")

    with st.form("transaction_form"):

        transaction_type = st.selectbox(
            "Transaction Type",
            ["Expense", "Income"]
        )

        description = st.text_input("Description")

        amount = st.number_input(
            "Amount (₹)",
            min_value=1.0,
            step=100.0
        )

        category = st.selectbox(
            "Category",
            [
                "Food", "Shopping", "Travel", "Bills",
                "Health", "Salary", "Business", "Other"
            ]
        )

        transaction_date = st.date_input(
            "Date",
            value=date.today()
        )

        submitted = st.form_submit_button("Save Transaction")

        if submitted:
            if not description.strip():
                st.error("Please enter a description.")
            else:
                add_transaction(
                    transaction_type,
                    description.strip(),
                    amount,
                    category,
                    transaction_date
                )

                st.success("Transaction saved permanently!")
                st.rerun()


# ALL TRANSACTIONS

elif page == "All Transactions":

    st.subheader("📅 Date-wise Transactions")

    if transactions:

        available_dates = sorted(
            {t["date"] for t in transactions},
            reverse=True
        )

        selected_date = st.date_input(
            "Select transaction date",
            value=available_dates[0]
        )

        daily_transactions = [
            t for t in transactions
            if t["date"] == selected_date
        ]

        if daily_transactions:

            daily_income = sum(
                t["amount"] for t in daily_transactions
                if t["type"] == "Income"
            )

            daily_expenses = sum(
                t["amount"] for t in daily_transactions
                if t["type"] == "Expense"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric("Income", f"₹{daily_income:,.2f}")
            col2.metric("Expenses", f"₹{daily_expenses:,.2f}")
            col3.metric(
                "Net",
                f"₹{daily_income - daily_expenses:,.2f}"
            )

            st.divider()

            for t in daily_transactions:

                with st.expander(
                    f"{t['description']} — ₹{t['amount']:,.2f}"
                ):

                    st.write(f"Type: {t['type']}")
                    st.write(f"Category: {t['category']}")
                    st.write(f"Date: {t['date']}")

                    col1, col2 = st.columns(2)

                    with col1:
                        if st.button("✏️ Edit", key=f"edit_{t['id']}"):
                            st.session_state.edit_transaction = t["id"]
                            st.rerun()

                    with col2:
                        if st.button("🗑️ Delete", key=f"delete_{t['id']}"):
                            delete_transaction(t["id"])
                            st.success("Transaction deleted!")
                            st.rerun()

        else:
            st.info("No transactions found for this date.")

    else:
        st.info("No transactions available.")

elif page == "Budget Tracker":
    st.header("🎯 Monthly Budget Tracker")

    today = date.today()

    col1, col2 = st.columns(2)

    with col1:
        selected_month = st.selectbox(
            "Month",
            range(1, 13),
            index=today.month - 1,
            format_func=lambda m: date(2000, m, 1).strftime("%B")
        )

    with col2:
        selected_year = st.selectbox(
            "Year",
            range(today.year - 5, today.year + 2),
            index=5
        )

    current_budget = get_budget(selected_month, selected_year)

    with st.form("budget_form"):
        new_budget = st.number_input(
            "Set your monthly budget (₹)",
            min_value=0.0,
            value=float(current_budget),
            step=500.0
        )

        save_clicked = st.form_submit_button("Save Budget")

        if save_clicked:
            save_budget(selected_month, selected_year, new_budget)
            st.success("Budget saved successfully!")
            st.rerun()

    monthly_expenses = sum(
        t["amount"]
        for t in get_transactions()
        if t["type"] == "Expense"
        and t["date"].month == selected_month
        and t["date"].year == selected_year
    )

    remaining = current_budget - monthly_expenses

    st.divider()

    c1, c2, c3 = st.columns(3)

    c1.metric("Monthly Budget", f"₹{current_budget:,.0f}")
    c2.metric("Total Expenses", f"₹{monthly_expenses:,.0f}")
    c3.metric("Remaining", f"₹{remaining:,.0f}")

    if current_budget > 0:
        used_percentage = (monthly_expenses / current_budget) * 100

        st.subheader("Budget Usage")
        st.progress(min(used_percentage / 100, 1.0))
        st.write(f"**{used_percentage:.1f}%** of your budget used")

        if used_percentage > 100:
            st.error("You've exceeded your monthly budget!")
        elif used_percentage >= 80:
            st.warning("Careful! You're approaching your budget limit.")
        else:
            st.success("You're within your budget!")

    else:
        st.info("Set a monthly budget above to start tracking your spending.")

    st.divider()
    st.subheader("Expense Breakdown")

    category_totals = {}

    for t in get_transactions():
        if (
            t["type"] == "Expense"
            and t["date"].month == selected_month
            and t["date"].year == selected_year
        ):
            category_totals[t["category"]] = (
                category_totals.get(t["category"], 0) + t["amount"]
            )

    if category_totals:
        category_df = pd.DataFrame(
            list(category_totals.items()),
            columns=["Category", "Amount"]
        )

        st.bar_chart(
            category_df,
            x="Category",
            y="Amount"
        )
    else:
        st.info("No expenses recorded for this month yet.")




# EDIT TRANSACTION

if st.session_state.edit_transaction is not None:

    edit_id = st.session_state.edit_transaction

    current = next(
        (t for t in get_transactions() if t["id"] == edit_id),
        None
    )

    if current:

        st.divider()
        st.subheader("✏️ Edit Transaction")

        categories = [
            "Food", "Shopping", "Travel", "Bills",
            "Health", "Salary", "Business", "Other"
        ]

        with st.form("edit_transaction_form"):

            new_type = st.selectbox(
                "Transaction Type",
                ["Expense", "Income"],
                index=0 if current["type"] == "Expense" else 1
            )

            new_description = st.text_input(
                "Description",
                value=current["description"]
            )

            new_amount = st.number_input(
                "Amount (₹)",
                min_value=1.0,
                value=float(current["amount"]),
                step=100.0
            )

            new_category = st.selectbox(
                "Category",
                categories,
                index=categories.index(current["category"])
                if current["category"] in categories else 7
            )

            new_date = st.date_input(
                "Date",
                value=current["date"]
            )

            save = st.form_submit_button("Update Transaction")

            if save:
                if not new_description.strip():
                    st.error("Please enter a description.")
                else:
                    update_transaction(
                        edit_id,
                        new_type,
                        new_description.strip(),
                        new_amount,
                        new_category,
                        new_date
                    )

                    st.session_state.edit_transaction = None
                    st.success("Transaction updated!")
                    st.rerun()

        if st.button("Cancel Editing"):
            st.session_state.edit_transaction = None
            st.rerun()
	


# MONTHLY REPORTS

elif page == "Monthly Reports":

    st.subheader("📊 Monthly Financial Reports")

    selected_month = st.selectbox(
        "Select Month",
        range(1, 13),
        index=date.today().month - 1,
        format_func=lambda m: date(2000, m, 1).strftime("%B")
    )

    selected_year = st.selectbox(
        "Select Year",
        range(2024, date.today().year + 2),
        index=list(range(2024, date.today().year + 2)).index(date.today().year)
    )

    monthly_transactions = [
        t for t in get_transactions()
        if t["date"].month == selected_month
        and t["date"].year == selected_year
    ]

    monthly_income = sum(
        t["amount"] for t in monthly_transactions
        if t["type"] == "Income"
    )

    monthly_expenses = sum(
        t["amount"] for t in monthly_transactions
        if t["type"] == "Expense"
    )

    monthly_savings = monthly_income - monthly_expenses

    st.divider()

    col1, col2, col3 = st.columns(3)

    col1.metric("Monthly Income", f"₹{monthly_income:,.2f}")
    col2.metric("Monthly Expenses", f"₹{monthly_expenses:,.2f}")
    col3.metric("Monthly Savings", f"₹{monthly_savings:,.2f}")

    st.divider()

    st.subheader("📈 Income vs Expenses")

    comparison = pd.DataFrame({
        "Type": ["Income", "Expenses"],
        "Amount": [monthly_income, monthly_expenses]
    })

    st.bar_chart(
        comparison,
        x="Type",
        y="Amount"
    )

    st.subheader("🛍️ Monthly Expense Categories")

    category_totals = {}

    for t in monthly_transactions:
        if t["type"] == "Expense":
            category_totals[t["category"]] = (
                category_totals.get(t["category"], 0)
                + t["amount"]
            )

    if category_totals:

        category_data = pd.DataFrame(
            list(category_totals.items()),
            columns=["Category", "Amount"]
        )

        st.bar_chart(
            category_data,
            x="Category",
            y="Amount"
        )

    else:
        st.info("No expenses recorded for this month.")

    st.subheader("📋 Monthly Transactions")

    if monthly_transactions:

        report_data = pd.DataFrame([
            {
                "Date": t["date"],
                "Description": t["description"],
                "Type": t["type"],
                "Category": t["category"],
                "Amount": t["amount"]
            }
            for t in monthly_transactions
        ])

        st.dataframe(
            report_data,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No transactions for this month.")
