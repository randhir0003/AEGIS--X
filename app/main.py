import sys
from pathlib import Path
from datetime import datetime

import folium
from streamlit_folium import st_folium
import streamlit as st
import pandas as pd

import networkx as nx

from core.routing_engine import (
    calculate_route,
    calculate_risk_cost,
    add_hazard_risks
)
from core.verification_engine import (
    get_verification_priority,
    generate_verification_reason
)

from core.incident_clustering import cluster_incidents

from core.duplicate_detector import find_duplicate_reports

# Locate project root
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from core.confidence_engine import (
    calculate_confidence,
    get_confidence_level
)

from database.database import (
    initialize_database,
    add_report,
    fetch_reports
)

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
    [
        "Overview",
        "Live Map",
        "Report Hazard",
        "Incidents",
        "Incident Clusters",
        "Verification Queue",
        "Route Planner"
    ]
)
st.sidebar.divider()
st.sidebar.caption("Prototype v0.2")

# Fetch actual database records
reports = fetch_reports()
def add_confidence_scores(reports):
    scored_reports = []

    for r in reports:
        latitude = r[4]
        longitude = r[5]
        description = r[7]
        created_at = r[9]

        has_coordinates = (
            latitude is not None
            and longitude is not None
            and -90 <= latitude <= 90
            and -180 <= longitude <= 180
            and not (latitude == 0 and longitude == 0)
        )

        has_description = bool(
            description and description.strip()
        )

        try:
            report_time = pd.to_datetime(created_at)
            age_minutes = max(
                0,
                (pd.Timestamp.now() - report_time).total_seconds() / 60
            )
        except (ValueError, TypeError):
            age_minutes = 1441

        score = calculate_confidence(
            report_count=1,
            has_coordinates=has_coordinates,
            has_description=has_description,
            age_minutes=age_minutes
        )

        level = get_confidence_level(score)

        scored_reports.append({
            "Confidence Score": score,
            "Confidence Level": level
        })

    return scored_reports


confidence_data = add_confidence_scores(reports)

# Overview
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
                "ID", "Reporter", "Hazard", "Location",
                "Latitude", "Longitude", "Severity",
                "Description", "Status", "Created At"
            ]
        )

        df["Confidence Score"] = [
            item["Confidence Score"] for item in confidence_data
        ]

        df["Confidence Level"] = [
            item["Confidence Level"] for item in confidence_data
        ]

        st.dataframe(
            df[[
                "ID", "Hazard", "Location", "Severity",
                "Status", "Confidence Score", "Confidence Level"
            ]],
            width="stretch",
            hide_index=True
        )

    else:
        st.info("No hazard reports submitted yet.")
# Report Hazard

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
            width="stretch"
        )

        if submit:

            if not location.strip() or not description.strip():
                st.error("Please fill in location and description.")

            else:
                existing_reports = fetch_reports()

                duplicates = find_duplicate_reports(
                    (hazard, latitude, longitude),
                    existing_reports,
                    radius_m=500
                )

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

                if duplicates:
                    st.warning(
                        f"Possible duplicate detected! "
                        f"{len(duplicates)} similar report(s) found."
                    )

                    for item in duplicates:
                        st.write(
                            f"Report ID: {item['report_id']} | "
                            f"Distance: {item['distance_m']} metres"
                        )
                else:
                    st.info("No nearby matching report found.")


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
            height=550,
            width="stretch"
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

        df["Confidence Score"] = [
            item["Confidence Score"] for item in confidence_data
        ]

        df["Confidence Level"] = [
            item["Confidence Level"] for item in confidence_data
        ]

        st.dataframe(
            df,
            width="stretch",
            hide_index=True
        )

    else:
        st.info("No incidents available.")


# Incident Clusters
elif page == "Incident Clusters":

    st.title("Incident Intelligence Clusters")

    st.caption(
        "Related hazard reports grouped using geographical proximity "
        "and hazard type."
    )

    clusters = cluster_incidents(reports, radius_m=500)

    if clusters:

        st.metric("Total Incident Clusters", len(clusters))

        st.divider()

        for number, cluster in enumerate(clusters, start=1):

            with st.expander(
                f"Incident Cluster {number} — {len(cluster)} Reports",
                expanded=True
            ):

                cluster_df = pd.DataFrame(
                    cluster,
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

                st.write("**Hazard Type:**", cluster[0][2])

                st.write(
                    "**Locations:**",
                    ", ".join(
                        sorted(set(r[3] for r in cluster))
                    )
                )

                st.dataframe(
                    cluster_df[
                        ["ID", "Reporter", "Severity", "Status"]
                    ],
                    width="stretch",
                    hide_index=True
                )

    else:
        st.info("No incident clusters available.")

# Verification Queue
elif page == "Verification Queue":

    st.title("Evidence Verification Queue")

    st.caption(
        "Prioritizing hazard reports for human review "
        "using severity and evidence confidence."
    )

    if reports:

        verification_records = []

        for index, report in enumerate(reports):

            severity = report[6]
            score = confidence_data[index]["Confidence Score"]

            priority = get_verification_priority(
                severity,
                score
            )

            reasons = generate_verification_reason(
                severity,
                score
            )

            verification_records.append({
                "Report ID": report[0],
                "Hazard": report[2],
                "Location": report[3],
                "Severity": severity,
                "Confidence Score": score,
                "Priority": priority,
                "Reason": "; ".join(reasons),
                "Status": report[8]
            })

        priority_order = {
            "Urgent": 0,
            "Needs Verification": 1,
            "Review Recommended": 2,
            "Normal": 3
        }

        verification_records.sort(
            key=lambda item: priority_order[item["Priority"]]
        )

        urgent_count = sum(
            1 for item in verification_records
            if item["Priority"] == "Urgent"
        )

        review_count = sum(
            1 for item in verification_records
            if item["Priority"] in [
                "Needs Verification",
                "Review Recommended"
            ]
        )

        c1, c2, c3 = st.columns(3)

        c1.metric("Total Reports", len(verification_records))
        c2.metric("Urgent", urgent_count)
        c3.metric("Needs Review", review_count)

        st.divider()

        st.subheader("Verification Priority List")

        df_verification = pd.DataFrame(verification_records)

        st.dataframe(
            df_verification,
            width="stretch",
            hide_index=True
        )

        st.info(
            "These are prototype recommendations. "
            "Human review is required before treating a report "
            "as verified."
        )

    else:
        st.info("No reports available for verification.")




# Route Planner
elif page == "Route Planner":

    st.title("Risk-Aware Route Planner")

    st.caption(
        "Route recommendations adjusted using submitted hazard reports."
    )

    road_network = nx.Graph()

    # Demo road network nodes
    road_network.add_node(
        "A", latitude=16.5000, longitude=80.6400
    )
    road_network.add_node(
        "B", latitude=16.5100, longitude=80.6400
    )
    road_network.add_node(
        "C", latitude=16.5000, longitude=80.6500
    )
    road_network.add_node(
        "D", latitude=16.5100, longitude=80.6500
    )

    # Demo road connections
    roads = [
        ("A", "B", 1000),
        ("B", "D", 1000),
        ("A", "C", 1000),
        ("C", "D", 1000),
        ("A", "D", 1400)
    ]

    for start, end, distance in roads:
        road_network.add_edge(
            start,
            end,
            distance=distance,
            risk_cost=calculate_risk_cost(distance, "Low")
        )

    # Apply saved hazard reports
    add_hazard_risks(
        road_network,
        reports,
        radius_m=500
    )

    # Route selection
    col1, col2 = st.columns(2)

    with col1:
        source = st.selectbox(
            "Starting Point",
            ["A", "B", "C", "D"]
        )

    with col2:
        destination = st.selectbox(
            "Destination",
            ["A", "B", "C", "D"],
            index=3
        )

    # Initialize session state
    if "selected_route" not in st.session_state:
        st.session_state.selected_route = None

    # Calculate route
    if st.button("Find Recommended Route"):

        if source == destination:
            st.warning("Choose two different locations.")
            st.session_state.selected_route = None

        else:
            result = calculate_route(
                road_network,
                source,
                destination
            )

            if result["status"] == "Route Found":

                st.session_state.selected_route = {
                    "route": result["route"],
                    "total_cost": result["total_cost"],
                    "source": source,
                    "destination": destination
                }

            else:
                st.session_state.selected_route = None
                st.warning(result["status"])

    # Display saved route
    saved_route = st.session_state.selected_route

    if saved_route is not None:

        route_nodes = saved_route["route"]

        st.success("Recommended route found!")

        st.subheader("Route Details")

        st.write(" → ".join(route_nodes))

        st.metric(
            "Risk-Weighted Cost",
            round(saved_route["total_cost"], 2)
        )

        # Create route map
        route_map = folium.Map(
            location=[
                road_network.nodes[saved_route["source"]]["latitude"],
                road_network.nodes[saved_route["source"]]["longitude"]
            ],
            zoom_start=14,
            tiles="OpenStreetMap"
        )

        route_coordinates = []

        for node in route_nodes:

            lat = road_network.nodes[node]["latitude"]
            lon = road_network.nodes[node]["longitude"]

            route_coordinates.append([lat, lon])

            marker_color = (
                "green" if node == saved_route["source"]
                else "red" if node == saved_route["destination"]
                else "blue"
            )

            folium.Marker(
                location=[lat, lon],
                tooltip=f"Location {node}",
                icon=folium.Icon(
                    color=marker_color,
                    icon="info-sign"
                )
            ).add_to(route_map)

       
        # Draw each road segment according to its risk
        risk_colors = {
            "Low": "green",
            "Medium": "blue",
            "High": "orange",
            "Critical": "red"
        }

        for i in range(len(route_nodes) - 1):

            u = route_nodes[i]
            v = route_nodes[i + 1]

            edge_data = road_network[u][v]

            risk_level = edge_data.get("risk_level", "Low")

            folium.PolyLine(
                [
                    [
                        road_network.nodes[u]["latitude"],
                        road_network.nodes[u]["longitude"]
                    ],
                    [
                        road_network.nodes[v]["latitude"],
                        road_network.nodes[v]["longitude"]
                    ]
                ],
                color=risk_colors.get(risk_level, "gray"),
                weight=7,
                opacity=0.9,
                tooltip=f"{u} to {v}: {risk_level} Risk"
            ).add_to(route_map)

        st.subheader("Visual Recommended Route")

        st.caption(
            "Green: Low | Blue: Medium | "
            "Orange: High | Red: Critical"
        )

        st_folium(
            route_map,
            width=1000,
            height=500,
            key="route_map_display"
        )

        # Road risk assessment
        st.subheader("Road Risk Assessment")

        road_details = []

        for u, v, data in road_network.edges(data=True):

            road_details.append({
                "Road": f"{u} → {v}",
                "Distance (m)": data["distance"],
                "Risk Level": data["risk_level"],
                "Risk Cost": round(data["risk_cost"], 2)
            })

        st.dataframe(
            pd.DataFrame(road_details),
            width="stretch",
            hide_index=True
        )

    st.info(
        "Prototype uses a simulated road network and proximity-based "
        "hazard reports. It does not guarantee a safe real-world route."
    )
