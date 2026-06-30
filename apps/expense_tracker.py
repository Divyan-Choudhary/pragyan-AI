import streamlit as st

st.set_page_config(page_title="Expense Tracker", page_icon="💸", layout="centered")

st.title("💸 Mini Expense Tracker")

if "expenses" not in st.session_state:
    st.session_state.expenses = []

with st.form("add_expense"):
    col1, col2 = st.columns(2)
    item = col1.text_input("Item Description")
    amount = col2.number_input("Amount ($)", min_value=0.0, step=1.0)
    category = st.selectbox("Category", ["Food", "Transport", "Entertainment", "Utilities", "Other"])
    
    submitted = st.form_submit_button("Add Expense")
    if submitted and item:
        st.session_state.expenses.append({"Item": item, "Category": category, "Amount": amount})
        st.success(f"Added: {item} for ${amount}")

if st.session_state.expenses:
    st.divider()
    
    total_amount = sum(e["Amount"] for e in st.session_state.expenses)
    total_items = len(st.session_state.expenses)
    
    colA, colB = st.columns(2)
    with colA:
        st.metric("Total Expenses", f"${total_amount:.2f}")
    with colB:
        st.metric("Total Items", total_items)
        
    st.subheader("Recent Expenses")
    st.table(st.session_state.expenses)
    
    st.subheader("Expenses by Category")
    category_totals = {}
    for e in st.session_state.expenses:
        category_totals[e["Category"]] = category_totals.get(e["Category"], 0) + e["Amount"]
    
    st.bar_chart(category_totals)
    
    if st.button("Clear All"):
        st.session_state.expenses = []
        st.rerun()
