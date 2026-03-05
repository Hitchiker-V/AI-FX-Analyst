import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
import time
import os
from streamlit_autorefresh import st_autorefresh

# Config
BASE_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
USER_ID = 1

st.set_page_config(page_title="FX AI Analyst", layout="wide")

# Auto-refresh every 5 seconds
st_autorefresh(interval=5000, key="datarefresh")

def fetch_data(endpoint):
    try:
        response = requests.get(f"{BASE_URL}{endpoint}")
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        return None
    return None

def post_data(endpoint, json_data):
    try:
        response = requests.post(f"{BASE_URL}{endpoint}", json=json_data)
        return response
    except Exception as e:
        return None

# --- Sidebar ---
st.sidebar.title("💰 User Portfolio")
user_data = fetch_data(f"/api/users/{USER_ID}")

if user_data:
    st.sidebar.metric("Balance (USD)", f"${user_data['balance_usd']:,.2f}")
    st.sidebar.metric("Balance (INR)", f"₹{user_data['balance_inr']:,.2f}")
else:
    if st.sidebar.button("Seed Initial User"):
        post_data("/api/users/seed", {})
        st.rerun()

st.sidebar.divider()
st.sidebar.subheader("📝 Place New Order")
with st.sidebar.form("order_form"):
    target_rate = st.number_input("Target Rate (INR per USD)", value=83.50, step=0.01)
    amount_usd = st.number_input("Amount (USD)", value=100.0, step=10.0)
    if st.form_submit_button("Submit Order"):
        res = post_data("/api/orders", {"user_id": USER_ID, "target_rate": target_rate, "amount_usd": amount_usd})
        if res and res.status_code == 201:
            st.success("Order placed!")
        else:
            st.error("Failed to place order.")

st.sidebar.divider()
st.sidebar.subheader("⚙️ Settings")

# Handle seeding toggle in sidebar
if 'seed_historical' not in st.session_state:
    st.session_state.seed_historical = False

seed_historical = st.sidebar.toggle("Enable Historical Seeding", value=st.session_state.seed_historical)

if seed_historical != st.session_state.seed_historical:
    res = post_data("/api/admin/reset", {"seed_historical": seed_historical})
    if res and res.status_code == 200:
        st.session_state.seed_historical = seed_historical
        st.sidebar.success("Database Reset & Seeding Started!" if seed_historical else "Database Reset & Switched to Live Mock Simulator")
        time.sleep(1) # Let the backend catch up
        st.rerun()
    else:
        st.sidebar.error("Failed to trigger reset.")

# --- Main Dashboard ---
st.title("💱 FX AI Analyst — USD/INR")

# Handle reasoning toggle state
if 'gen_reasoning' not in st.session_state:
    st.session_state.gen_reasoning = True

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Live Market & Forecast")
    history_data = fetch_data("/api/rates/history?limit=5000")
    # Pass the toggle state to the API
    analyst_data = fetch_data(f"/api/analyst/recommendation?generate_reasoning={st.session_state.gen_reasoning}")
    
    if history_data:
        df_hist = pd.DataFrame(history_data)
        df_hist['timestamp'] = pd.to_datetime(df_hist['timestamp'], format='ISO8601')
        df_hist = df_hist.sort_values('timestamp')
        
        fig = go.Figure()
        
        # Historical Path
        fig.add_trace(go.Scatter(
            x=df_hist['timestamp'], 
            y=df_hist['rate'],
            mode='lines',
            name='Historical Rate',
            line=dict(color='#1f77b4', width=2)
        ))
        
        # Forecast Path
        if analyst_data and 'forecast' in analyst_data:
            last_time = df_hist['timestamp'].iloc[-1]
            last_rate = df_hist['rate'].iloc[-1]
            
            # Synthetic future timestamps (1-day intervals)
            future_times = [last_time + pd.Timedelta(days=1*(i+1)) for i in range(len(analyst_data['forecast']))]
            forecast_values = analyst_data['forecast']
            
            # Connect last point to first forecast point
            all_future_times = [last_time] + future_times
            all_forecast_values = [last_rate] + forecast_values
            
            fig.add_trace(go.Scatter(
                x=all_future_times,
                y=all_forecast_values,
                mode='lines',
                name='AI Forecast',
                line=dict(color='#ff7f0e', width=2, dash='dot')
            ))
            
        # Determine default zoom window for x-axis
        latest_hist_time = df_hist['timestamp'].iloc[-1]
        first_hist_time = df_hist['timestamp'].iloc[0]
        
        # Focus on last 30 days, but don't show empty void if history is shorter (mock mode)
        lookback_start = latest_hist_time - pd.Timedelta(days=30)
        start_time = max(first_hist_time, lookback_start)
        
        if analyst_data and 'forecast' in analyst_data:
            end_time = all_future_times[-1]
        else:
            end_time = latest_hist_time

        fig.update_layout(
            margin=dict(l=20, r=20, t=20, b=20),
            height=400,
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(
                range=[start_time, end_time], 
                rangeslider=dict(visible=True),
                type="date"
            )
        )
        # Fix: Using width='stretch' as per newer Streamlit versions or stick to use_container_width=True if supported
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Waiting for market data... (Make sure backend is running)")

with col2:
    st.subheader("AI Recommendation")
    
    # Toggle situated above the Reasoning widget
    st.session_state.gen_reasoning = st.toggle("Generate AI Reasoning", value=st.session_state.gen_reasoning)
    
    if analyst_data:
        signal = analyst_data['signal']
        if signal == "HOLD":
            st.success(f"### **{signal}**")
        else:
            st.error(f"### **{signal.replace('_', ' ')}**")
            
        st.write(f"**Current Rate:** {analyst_data['current_rate']:.4f}")
        st.write(f"**Predicted Peak:** {analyst_data['predicted_peak']:.4f}")
        st.write(f"**Potential Gain:** {analyst_data['percent_change']:.4f}%")
        
        st.info(f"**Reasoning:**\n\n{analyst_data['reasoning']}")
    else:
        st.warning("Forecaster warming up... (Need 32+ ticks)")

st.divider()

# --- Orders Tables ---
st.subheader("📋 Order Management")

orders_data = fetch_data(f"/api/orders?user_id={USER_ID}")
if orders_data:
    df_orders = pd.DataFrame(orders_data)
    
    pending = df_orders[df_orders['status'] == 'pending']
    executed = df_orders[df_orders['status'] == 'executed']
    
    tab1, tab2 = st.tabs(["Pending Orders", "Order History"])
    
    with tab1:
        if not pending.empty:
            st.table(pending[['id', 'target_rate', 'amount_usd', 'created_at']])
        else:
            st.write("No pending orders.")
            
    with tab2:
        if not executed.empty:
            st.table(executed[['id', 'target_rate', 'amount_usd', 'executed_at']])
        else:
            st.write("No execution history yet.")
else:
    st.write("No orders found.")
