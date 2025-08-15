# ncr_dashboard_streamlit.py
# --------------------------------------------------
# Interactive NCR Ride-Booking Dashboard (Streamlit)
# Author: <your-name> – 2025-08-15
# --------------------------------------------------
# HOW TO RUN:
#   1. pip install streamlit pandas plotly
#   2. streamlit run ncr_dashboard_streamlit.py
#   3. Go to http://localhost:8501
# --------------------------------------------------

import pandas as pd
import numpy as np
import locale
import streamlit as st
import plotly.express as px
from datetime import datetime

# Set page config
st.set_page_config(
    page_title="NCR Ride Bookings Dashboard", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# Set locale for currency formatting
try:
    locale.setlocale(locale.LC_ALL, 'en_IN.UTF-8')
except locale.Error:
    locale.setlocale(locale.LC_ALL, '')

# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------
@st.cache_data
def load_data(path):
    """Load and preprocess the NCR ride bookings data"""
    df = pd.read_csv(path)
    # Parse dates without deprecated infer_datetime_format
    df["Date"] = pd.to_datetime(df["Date"])
    # Parse time with explicit format to avoid warnings
    df["Time"] = pd.to_datetime(df["Time"], format="%H:%M:%S", errors="coerce").dt.time
    df["Hour"] = pd.to_datetime(df["Time"].astype(str), format="%H:%M:%S", errors="coerce").dt.hour
    df["Hour"] = df["Hour"].fillna(-1).astype(int)
    
    # Convert numeric columns
    num_cols = ["Booking Value", "Ride Distance", "Driver Ratings", "Customer Rating"]
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    
    return df

# Load data
DF_PATH = "ncr_ride_bookings.csv"
try:
    df_raw = load_data(DF_PATH)
except FileNotFoundError:
    st.error("Please ensure 'ncr_ride_bookings.csv' is in the same directory as this script.")
    st.stop()

# --------------------------------------------------
# TITLE
# --------------------------------------------------
st.title("🚗 NCR Ride Bookings Dashboard")
st.markdown("---")

# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------
st.sidebar.header("🔍 Filters")

# Date range filter
min_date, max_date = df_raw["Date"].min(), df_raw["Date"].max()
date_range = st.sidebar.date_input(
    "Date Range", 
    [min_date, max_date], 
    min_value=min_date, 
    max_value=max_date
)
start_date, end_date = date_range if len(date_range) == 2 else (min_date, max_date)

# Vehicle type filter
vehicle_types = ["All"] + sorted(df_raw["Vehicle Type"].dropna().unique())
vehicle_type = st.sidebar.selectbox("Vehicle Type", vehicle_types)

# Booking status filter
booking_status_options = ["All"] + sorted(df_raw["Booking Status"].dropna().unique())
booking_status = st.sidebar.selectbox("Booking Status", booking_status_options)

# Pickup location filter (multi-select)
pickup_locations = sorted(df_raw["Pickup Location"].dropna().unique())
pickups_selected = st.sidebar.multiselect("Pickup Locations", pickup_locations)

# Payment method filter
payment_methods = ["All"] + sorted(df_raw["Payment Method"].dropna().unique())
payment_method = st.sidebar.selectbox("Payment Method", payment_methods)

# --------------------------------------------------
# APPLY FILTERS
# --------------------------------------------------
df = df_raw.copy()
df = df[(df["Date"] >= pd.to_datetime(start_date)) & (df["Date"] <= pd.to_datetime(end_date))]

if vehicle_type != "All":
    df = df[df["Vehicle Type"] == vehicle_type]
if booking_status != "All":
    df = df[df["Booking Status"] == booking_status]
if pickups_selected:
    df = df[df["Pickup Location"].isin(pickups_selected)]
if payment_method != "All":
    df = df[df["Payment Method"] == payment_method]

# --------------------------------------------------
# KPIs
# --------------------------------------------------
total_bookings = len(df)
completed = df[df["Booking Status"] == "Completed"]
cancelled_customer = df[df["Cancelled Rides by Customer"] > 0]
cancelled_driver = df[df["Cancelled Rides by Driver"] > 0]

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("📊 Total Bookings", f"{total_bookings:,}")
    pct_comp = f"{len(completed)/total_bookings*100:.1f}%" if total_bookings else "0%"
    st.metric("✅ Completed Bookings", f"{len(completed):,}", delta=pct_comp)

with col2:
    pct_cust = f"{len(cancelled_customer)/total_bookings*100:.1f}%" if total_bookings else "0%"
    pct_drv = f"{len(cancelled_driver)/total_bookings*100:.1f}%" if total_bookings else "0%"
    st.metric("❌ Cancelled - Customer", f"{len(cancelled_customer):,}", delta=pct_cust)
    st.metric("🚫 Cancelled - Driver", f"{len(cancelled_driver):,}", delta=pct_drv)

with col3:
    total_revenue = df["Booking Value"].sum()
    st.metric("💰 Total Revenue", locale.currency(total_revenue, grouping=True))
    avg_dist = df["Ride Distance"].mean()
    st.metric("📏 Average Ride Distance (km)", f"{avg_dist:.2f}" if avg_dist and not np.isnan(avg_dist) else "N/A")

with col4:
    avg_drv_rating = df["Driver Ratings"].mean()
    avg_cust_rating = df["Customer Rating"].mean()
    st.metric("⭐ Average Driver Rating", f"{avg_drv_rating:.2f}" if avg_drv_rating and not np.isnan(avg_drv_rating) else "N/A")
    st.metric("🌟 Average Customer Rating", f"{avg_cust_rating:.2f}" if avg_cust_rating and not np.isnan(avg_cust_rating) else "N/A")

st.markdown("---")

# --------------------------------------------------
# CHARTS
# --------------------------------------------------

# Daily bookings trend
st.subheader("📈 Daily Bookings Trend")
bookings_per_day = df.groupby("Date")["Booking ID"].count().reset_index(name="Count")
fig_daily = px.line(bookings_per_day, x="Date", y="Count", title="Daily Bookings Trend", markers=True)
fig_daily.update_layout(hovermode="x unified")
st.plotly_chart(fig_daily, use_container_width=True)

# Two column layout for next charts
col1, col2 = st.columns(2)

with col1:
    st.subheader("🕐 Bookings by Hour of Day")
    bookings_per_hour = df.groupby("Hour")["Booking ID"].count().reset_index(name="Count")
    fig_hour = px.bar(bookings_per_hour, x="Hour", y="Count", title="Bookings by Hour of Day")
    st.plotly_chart(fig_hour, use_container_width=True)

with col2:
    st.subheader("🚗 Vehicle Type Share")
    vehicle_share = df["Vehicle Type"].value_counts().reset_index()
    vehicle_share.columns = ["Vehicle Type", "Count"]
    fig_vehicle = px.pie(vehicle_share, names="Vehicle Type", values="Count", title="Vehicle Type Share", hole=0.4)
    st.plotly_chart(fig_vehicle, use_container_width=True)

# Another two column layout
col3, col4 = st.columns(2)

with col3:
    st.subheader("📍 Top 10 Pickup Locations")
    top_pickups = df["Pickup Location"].value_counts().nlargest(10).reset_index()
    top_pickups.columns = ["Pickup Location", "Count"]
    fig_pickup = px.bar(top_pickups, y="Pickup Location", x="Count", orientation="h", title="Top 10 Pickup Locations")
    st.plotly_chart(fig_pickup, use_container_width=True)

with col4:
    st.subheader("🎯 Top 10 Drop Locations")
    top_drops = df["Drop Location"].value_counts().nlargest(10).reset_index()
    top_drops.columns = ["Drop Location", "Count"]
    fig_drop = px.bar(top_drops, y="Drop Location", x="Count", orientation="h", title="Top 10 Drop Locations")
    st.plotly_chart(fig_drop, use_container_width=True)

# Payment method and ratings
col5, col6 = st.columns(2)

with col5:
    st.subheader("💳 Payment Method Distribution")
    payment_dist = df["Payment Method"].value_counts().reset_index()
    payment_dist.columns = ["Payment Method", "Count"]
    fig_payment = px.pie(payment_dist, names="Payment Method", values="Count", title="Payment Method Distribution", hole=0.4)
    st.plotly_chart(fig_payment, use_container_width=True)

with col6:
    st.subheader("⭐ Average Ratings by Vehicle Type")
    ratings = df.groupby("Vehicle Type")[["Driver Ratings", "Customer Rating"]].mean().reset_index()
    fig_ratings = px.bar(ratings, x="Vehicle Type", y=["Driver Ratings", "Customer Rating"], 
                        barmode="group", title="Average Ratings by Vehicle Type")
    st.plotly_chart(fig_ratings, use_container_width=True)

st.markdown("---")

# --------------------------------------------------
# TABLE VIEW
# --------------------------------------------------
st.subheader("📋 Ride Bookings Table")

# Add search functionality
search_term = st.text_input("🔍 Search in table:", placeholder="Enter Booking ID, Location, etc.")

# Filter table based on search
display_cols = ["Date", "Time", "Booking ID", "Vehicle Type", "Pickup Location", "Drop Location", 
                "Booking Value", "Ride Distance", "Booking Status", "Payment Method"]
df_display = df[display_cols].copy()

if search_term:
    mask = df_display.astype(str).apply(lambda x: x.str.contains(search_term, case=False, na=False)).any(axis=1)
    df_display = df_display[mask]

# Format booking value for display
df_display["Booking Value"] = df_display["Booking Value"].apply(
    lambda x: locale.currency(x, grouping=True) if pd.notna(x) else ""
)

# Display table with pagination info
st.write(f"Showing {len(df_display):,} records")
st.dataframe(df_display.reset_index(drop=True), use_container_width=True, height=450)

# --------------------------------------------------
# FOOTER
# --------------------------------------------------
st.markdown("---")
st.markdown(
    """
    <div style="text-align: center; color: gray; padding: 20px;">
        © 2025 NCR Ride Analytics Dashboard | Built with Streamlit
    </div>
    """, 
    unsafe_allow_html=True
)


