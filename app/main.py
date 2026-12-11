import folium
from streamlit_folium import st_folium

import sys
from pathlib import Path

import streamlit as st
import pandas as pd

# Locate project root
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from database.database import (
    initialize_database,
    add_report,
    fetch_reports
)

# Page configuration
st.set_page_config(
    page_title="AEGIS-X | Disaster Intelligence",
    page_icon="🌊",
    layout="wide"
)

# Initialize database
initialize_database()

# Custom styling

st.markdown("""
<style>

/* Main page */
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

/* Metric cards */
[data-testid="stMetric"] {
    background-color: #F1F5F9 !important;
    padding: 20px !important;
    border-radius: 12px !important;
    border: 1px solid #CBD5E1 !important;
}

/* Metric labels */
[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] p {
    color: #334155 !important;
    font-weight: 600 !important;
}

/* Metric numbers */
[data-testid="stMetricValue"],
[data-testid="stMetricValue"] div {
    color: #0F172A !important;
    font-weight: 700 !important;
}

/* Metric delta */
[data-testid="stMetricDelta"] {
    color: #15803D !important;
}

</style>
""", unsafe_allow_html=True)


# Sidebar
st.sidebar.title("🌊 AEGIS-X")
st.sidebar.caption("Disaster Intelligence Network")
st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    ["Overview", "Live Map", "Report Hazard", "Incidents"]
)

st.sidebar.divider()
st.sidebar.caption("Prototype v0.2")

# Fetch actual database records
reports = fetch_reports()

# Overview
if page == "Overview":

    st.title("Disaster Intelligence Dashboard")

    st.caption(
        "Evidence-Aware Disaster Intelligence "
        "& Adaptive Routing Network"
    )

    st.divider()

    total = len(reports)

    high_risk = sum(
        1 for r in reports
        if r[6] in ["High", "Critical"]
    )

    pending = sum(
        1 for r in reports
        if r[8] == "Pending"
    )

    verified = sum(
        1 for r in reports
        if r[8] == "Verified"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Reports", total)
    c2.metric("High Risk", high_risk)
    c3.metric("Verified Reports", verified)
    c4.metric("Pending Verification", pending)

    st.divider()

    st.subheader("Recent Hazard Reports")

    if reports:
        df = pd.DataFrame(
            reports,
            columns=[
                "ID",
                "Reporter",
                "Hazard",
                "Location",
                "Latitude",
                "Longitude",
                "Severity",
                "Description",
                "Status",
                "Created At"
            ]
        )

        st.dataframe(
            df[["ID", "Hazard", "Location",
                "Severity", "Status"]],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No hazard reports submitted yet.")

# Report Hazard
elif page == "Report Hazard":

    st.title("Submit a Hazard Report")

    with st.form("hazard_form"):

        reporter = st.text_input("Reporter Name")

        hazard = st.selectbox(
            "Hazard Type",
            [
                "Flood",
                "Waterlogging",
                "Road Blockage",
                "Damaged Road"
            ]
        )

        location = st.text_input("Location")

        col1, col2 = st.columns(2)

        with col1:
            latitude = st.number_input(
                "Latitude",
                min_value=-90.0,
                max_value=90.0,
                value=0.0
            )

        with col2:
            longitude = st.number_input(
                "Longitude",
                min_value=-180.0,
                max_value=180.0,
                value=0.0
            )

        severity = st.selectbox(
            "Severity",
            ["Low", "Medium", "High", "Critical"]
        )

        description = st.text_area(
            "Describe the situation"
        )

        submit = st.form_submit_button(
            "Submit Hazard Report",
            use_container_width=True
        )

        if submit:

            if not location.strip() or not description.strip():
                st.error("Please fill in location and description.")

            else:
                add_report(
                    reporter,
                    hazard,
                    location,
                    latitude,
                    longitude,
                    severity,
                    description
                )

                st.success("Hazard report saved successfully!")

                st.rerun()

# Live Map
elif page == "Live Map":

    st.title("Live Hazard Intelligence Map")

    st.caption(
        "Geographical visualization of submitted hazard reports"
    )

    # Only use reports with valid coordinates
    valid_reports = [
        r for r in reports
        if r[4] is not None
        and r[5] is not None
        and -90 <= r[4] <= 90
        and -180 <= r[5] <= 180
        and not (r[4] == 0 and r[5] == 0)
    ]

    if valid_reports:

        # Live Map Analytics

        st.subheader("Live Hazard Analytics")

        total_mapped = len(valid_reports)

        high_risk = sum(
            1 for r in valid_reports
            if r[6] == "High"
        )

        critical = sum(
            1 for r in valid_reports
            if r[6] == "Critical"
        )

        pending = sum(
            1 for r in valid_reports
            if r[8] == "Pending"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Mapped Incidents", total_mapped)
        c2.metric("High Risk", high_risk)
        c3.metric("Critical", critical)
        c4.metric("Pending Verification", pending)

        st.divider()


        # Hazard Severity Legend
        st.subheader("🗺️ Hazard Severity Legend")

        st.caption(
            "Understand the risk level represented by each map marker."
        )

        legend1, legend2, legend3, legend4 = st.columns(4)

        with legend1:
            st.markdown(
                "🟢 **LOW**"
            )
            st.caption("Minor hazard")

        with legend2:
            st.markdown(
                "🔵 **MEDIUM**"
            )
            st.caption("Moderate hazard")

        with legend3:
            st.markdown(
                "🟠 **HIGH**"
            )
            st.caption("Serious hazard")

        with legend4:
            st.markdown(
                "🔴 **CRITICAL**"
            )
            st.caption("Urgent assessment")

        st.divider()

        center_lat = sum(r[4] for r in valid_reports) / len(valid_reports)
        center_lon = sum(r[5] for r in valid_reports) / len(valid_reports)

        hazard_map = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=12,
            tiles="OpenStreetMap"
        )

        colors = {
            "Low": "green",
            "Medium": "blue",
            "High": "orange",
            "Critical": "red"
        }

        for r in valid_reports:

            folium.Marker(
                location=[r[4], r[5]],

                popup=f"""
                <b>Hazard:</b> {r[2]}<br>
                <b>Location:</b> {r[3]}<br>
                <b>Severity:</b> {r[6]}<br>
                <b>Status:</b> {r[8]}
                """,

                tooltip=f"{r[2]} - {r[6]}",

                icon=folium.Icon(
                    color=colors.get(r[6], "blue"),
                    icon="warning-sign"
                )
            ).add_to(hazard_map)

        st_folium(
            hazard_map,
            width=None,
            height=550,
            use_container_width=True
        )

        st.success(
            f"{len(valid_reports)} hazard locations displayed."
        )

    else:

        st.info(
            "No valid geographical coordinates available. "
            "Submit a report with valid latitude and longitude."
        )

# Incidents
elif page == "Incidents":

    st.title("Incident Management")

    if reports:

        df = pd.DataFrame(
            reports,
            columns=[
                "ID",
                "Reporter",
                "Hazard",
                "Location",
                "Latitude",
                "Longitude",
                "Severity",
                "Description",
                "Status",
                "Created At"
            ]
        )

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No incidents available.")
