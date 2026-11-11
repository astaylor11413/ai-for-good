"""
Climate Resource Engine - Master Control Center & Telemetry Dashboard
Framework: Streamlit
Integrates: HydroBridge, Sargassum Suite, and Aura Disaster Energy Engines
"""
import streamlit as st
import httpx
import pandas as pd

st.set_page_config(
    page_title="Climate Resource Engine | Master Dashboard",
    page_icon="🌍",
    layout="wide"
)

# Custom Styling
st.markdown("""
    <style>
    .main-title { font-size: 2.2rem; font-weight: 700; color: #2e7d32; }
    .metric-card { background-color: #f1f8e9; padding: 15px; border-radius: 8px; border-left: 5px solid #4caf50; }
    </style>
""", unsafe_allow_html=True)

st.markdown('<p class="main-title">🌍 Climate Resource Engine: Master Command Center</p>', unsafe_allow_html=True)
st.write("Unified telemetry and operational dashboard for water redistribution, marine biomass upcycling, and disaster energy harvesting.")

# Sidebar Selection
st.sidebar.title("Navigation")
selected_engine = st.sidebar.radio(
    "Select Engine Module",
    ["Overview / All Systems", "HydroBridge (Water)", "Sargassum Suite (Biomass)", "Aura Disaster (Energy)"]
)

# Backend Service URLs (mapped via Docker Compose or Localhost)
ENDPOINTS = {
    "hydrobridge": "http://localhost:8000/api/v1/basins/register",
    "sargassum": "http://localhost:8001/api/v1/sargassum/process",
    "aura": "http://localhost:8002/api/v1/aura/harvest-estimate"
}

if selected_engine == "Overview / All Systems":
    st.subheader("📊 System-Wide Telemetry Summary")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("### 💧 HydroBridge")
        st.metric(label="Active Basins Monitored", value="14", delta="+2 active")
    with col2:
        st.markdown("### 🌊 Sargassum Suite")
        st.metric(label="Estimated Wet Biomass", value="1,420 Tons", delta="-12% vs last week")
    with col3:
        st.markdown("### ⚡ Aura Disaster")
        st.metric(label="Instantaneous Generation", value="485.2 kW", delta="+35.4 kW")

    st.divider()
    st.info("💡 Select an individual engine from the sidebar to test API live telemetry submission and run simulation parameters.")

elif selected_engine == "HydroBridge (Water)":
    st.subheader("💧 HydroBridge: Water Redistribution & Drought Mitigation")
    
    with st.form("hydro_form"):
        basin_id = st.text_input("Basin ID", value="BASIN-NY-01")
        name = st.text_input("Basin Name", value="Southeast Queens Catchment")
        current_level = st.number_input("Current Storage Level (MCM)", min_value=0.0, value=45.5)
        capacity = st.number_input("Total Capacity (MCM)", min_value=1.0, value=100.0)
        
        submitted = st.form_submit_button("Evaluate Basin Status")
        if submitted:
            payload = {
                "basin_id": basin_id,
                "name": name,
                "current_level_mcm": current_level,
                "capacity_mcm": capacity
            }
            try:
                response = httpx.post(ENDPOINTS["hydrobridge"], json=payload, timeout=5.0)
                if response.status_code == 201:
                    data = response.json()
                    st.success(f"Successfully evaluated basin: **{data['status']}**")
                    st.json(data)
                else:
                    st.error(f"API Error: {response.text}")
            except httpx.RequestError:
                st.warning("⚠️ Could not connect to HydroBridge backend service. Ensure Docker container is running on port 8000.")

elif selected_engine == "Sargassum Suite (Biomass)":
    st.subheader("🌊 Sargassum Combat & Upcycling Suite")
    
    zone_id = st.text_input("Coastal Monitoring Zone ID", value="YUC-04")
    wet_weight = st.number_input("Estimated Wet Weight (Tons)", min_value=0.1, value=250.0)
    distance = st.number_input("Distance from Shore (km)", min_value=0.0, max_value=100.0, value=12.5)
    
    if st.button("Process Biomass Logistics"):
        payload = {
            "zone_id": zone_id,
            "estimated_wet_weight_tons": wet_weight,
            "distance_from_shore_km": distance
        }
        try:
            response = httpx.post(ENDPOINTS["sargassum"], json=payload, timeout=5.0)
            if response.status_code == 200:
                data = response.json()
                st.success("Biomass processing metrics calculated successfully!")
                st.json(data)
            else:
                st.error(f"API Error: {response.text}")
        except httpx.RequestError:
            st.warning("⚠️ Could not connect to Sargassum Suite backend service on port 8001.")

elif selected_engine == "Aura Disaster (Energy)":
    st.subheader("⚡ Aura Disaster Energy Harvesting Engine")
    
    storm_id = st.text_input("Meteorological Event ID", value="HURRICANE-BETA-2026")
    wave_height = st.number_input("Significant Wave Height (meters)", min_value=0.1, value=6.5)
    surge_velocity = st.number_input("Storm Surge Current Velocity (m/s)", min_value=0.1, value=4.2)
    turbines = st.number_input("Active Kinetic Micro-Turbines", min_value=1, value=120)
    
    if st.button("Estimate Harvest Potential"):
        payload = {
            "storm_id": storm_id,
            "wave_height_meters": wave_height,
            "surge_velocity_ms": surge_velocity,
            "active_turbines": turbines
        }
        try:
            response = httpx.post(ENDPOINTS["aura"], json=payload, timeout=5.0)
            if response.status_code == 200:
                data = response.json()
                st.success("Kinetic energy harvesting potential computed!")
                st.json(data)
            else:
                st.error(f"API Error: {response.text}")
        except httpx.RequestError:
            st.warning("⚠️ Could not connect to Aura Disaster backend service on port 8002.")