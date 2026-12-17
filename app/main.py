import sys
import html
from pathlib import Path
from datetime import datetime

import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium
import streamlit as st
import pandas as pd

from core.routing_engine import (
    calculate_real_route
)
from core.road_network import download_city_network

import networkx as nx

from core.routing_engine import calculate_real_route
from core.road_network import download_city_network

from core.verification_engine import (
    get_verification_priority,
    generate_verification_reason
)

from core.incident_clustering import cluster_incidents, summarize_cluster

from core.duplicate_detector import find_duplicate_reports

# Locate project root
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from core.confidence_engine import (
    calculate_confidence,
    get_confidence_level,
    score_all_reports,
)

from database.database import (
    initialize_database,
    add_report,
    fetch_reports,
    update_report_verification,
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

# Unified AEGIS-X design system — applied across all nine pages
st.markdown("""
<style>
:root {
    --ax-navy: #10243A;
    --ax-blue: #1D4ED8;
    --ax-blue-dark: #1E40AF;
    --ax-teal: #0F766E;
    --ax-bg: #F4F7FB;
    --ax-card: #FFFFFF;
    --ax-text: #172B4D;
    --ax-muted: #526579;
    --ax-border: #DCE5EF;
    --ax-shadow: 0 5px 18px rgba(15, 35, 60, .055);
}

/* AEGIS-X header eyebrow — restore dark navy text */
.aegis-page-header .aegis-eyebrow {
    color: #142B45 !important;
    -webkit-text-fill-color: #142B45 !important;
    opacity: 1 !important;
}

/* Main canvas and spacing */
.stApp, [data-testid="stAppViewContainer"] {
    background: var(--ax-bg) !important;
    color: var(--ax-text) !important;
}
[data-testid="stHeader"] {
    background: rgba(244,247,251,.96) !important;
}
.block-container {
    max-width: 1500px !important;
    padding: 5rem clamp(1rem, 3vw, 2.4rem) 3rem !important;
}

/* Typography */
h1, h2, h3, h4 {
    color: var(--ax-navy) !important;
    letter-spacing: -.025em !important;
}
h1 {
    font-size: clamp(1.8rem, 3vw, 2.55rem) !important;
    line-height: 1.18 !important;
    font-weight: 800 !important;
    margin-bottom: .45rem !important;
}
h2 {
    font-size: clamp(1.25rem, 2vw, 1.65rem) !important;
    font-weight: 750 !important;
    margin-top: 1.2rem !important;
    margin-bottom: .7rem !important;
}
h3 {
    font-size: 1.12rem !important;
    font-weight: 700 !important;
    margin-top: .95rem !important;
}
p, label, [data-testid="stMarkdownContainer"] {
    color: var(--ax-text);
}
[data-testid="stCaptionContainer"] p {
    color: var(--ax-muted) !important;
    font-size: .9rem !important;
    line-height: 1.5 !important;
}

/* Sidebar */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {
    background: var(--ax-navy) !important;
}
section[data-testid="stSidebar"] {
    border-right: 1px solid #203A55 !important;
}
section[data-testid="stSidebar"] * {
    color: #E8F0FA !important;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    display: flex !important;
    align-items: center !important;
    min-height: 2.65rem !important;
    padding: .45rem .65rem !important;
    margin: .18rem 0 !important;
    border: 1px solid rgba(255,255,255,.08) !important;
    border-radius: 10px !important;
    background: rgba(255,255,255,.045) !important;
    transition: background .15s ease, border-color .15s ease !important;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: rgba(255,255,255,.12) !important;
    border-color: rgba(94,234,212,.45) !important;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: rgba(45,212,191,.17) !important;
    border-color: rgba(94,234,212,.55) !important;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label p {
    color: #F8FAFC !important;
    font-weight: 650 !important;
}

/* Sidebar collapse / expand control */
[data-testid="stSidebarCollapsedControl"] button,
[data-testid="stSidebarCollapseButton"] button,
[data-testid="stHeader"] button[aria-label*="sidebar" i] {
    background: var(--ax-navy) !important;
    color: #FFFFFF !important;
    border: 1px solid #29445F !important;
    border-radius: 10px !important;
    min-width: 2.45rem !important;
    min-height: 2.45rem !important;
    box-shadow: 0 3px 10px rgba(15,35,60,.18) !important;
}
[data-testid="stSidebarCollapsedControl"] button svg,
[data-testid="stSidebarCollapseButton"] button svg,
[data-testid="stHeader"] button[aria-label*="sidebar" i] svg {
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: var(--ax-card) !important;
    border: 1px solid var(--ax-border) !important;
    border-radius: 15px !important;
    padding: 1rem 1.1rem !important;
    box-shadow: var(--ax-shadow) !important;
    min-height: 104px !important;
}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {
    color: var(--ax-muted) !important;
    font-size: .88rem !important;
    font-weight: 650 !important;
}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] div {
    color: var(--ax-navy) !important;
    font-weight: 800 !important;
}

/* Cards, expanders, bordered containers */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--ax-card) !important;
    border: 1px solid var(--ax-border) !important;
    border-radius: 14px !important;
    box-shadow: 0 4px 14px rgba(15,35,60,.035) !important;
}
[data-testid="stExpander"] {
    background: #FFFFFF !important;
    border: 1px solid var(--ax-border) !important;
    border-radius: 13px !important;
    overflow: hidden !important;
}
[data-testid="stExpander"] summary {
    color: var(--ax-navy) !important;
    font-weight: 650 !important;
}
hr {
    border-color: var(--ax-border) !important;
}

/* Text, number, textarea, select and multiselect controls */
.stTextInput input,
.stNumberInput input,
.stTextArea textarea,
[data-baseweb="input"] input,
[data-baseweb="textarea"] textarea {
    background: #FFFFFF !important;
    color: var(--ax-text) !important;
    -webkit-text-fill-color: var(--ax-text) !important;
    caret-color: var(--ax-blue) !important;
    border-color: #C8D4E2 !important;
    border-radius: 10px !important;
}
.stTextInput input::placeholder,
.stNumberInput input::placeholder,
.stTextArea textarea::placeholder,
[data-baseweb="input"] input::placeholder,
[data-baseweb="textarea"] textarea::placeholder,
input::placeholder,
textarea::placeholder {
    color: #8292A6 !important;
    -webkit-text-fill-color: #8292A6 !important;
    opacity: 1 !important;
}
.stTextInput input:focus,
.stNumberInput input:focus,
.stTextArea textarea:focus,
[data-baseweb="input"] input:focus,
[data-baseweb="textarea"] textarea:focus {
    border-color: var(--ax-blue) !important;
    box-shadow: 0 0 0 1px var(--ax-blue) !important;
}
.stSelectbox [data-baseweb="select"] > div,
.stMultiSelect [data-baseweb="select"] > div {
    background: #FFFFFF !important;
    color: var(--ax-text) !important;
    border-color: #C8D4E2 !important;
    border-radius: 10px !important;
}
[data-baseweb="popover"],
[data-baseweb="popover"] [role="listbox"],
[data-baseweb="menu"] {
    background: #FFFFFF !important;
    color: var(--ax-text) !important;
}
[data-baseweb="popover"] *,
[data-baseweb="menu"] * {
    color: var(--ax-text) !important;
}

/* Buttons */
.stButton button,
.stFormSubmitButton button,
[data-testid="stFormSubmitButton"] button {
    background: var(--ax-blue) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--ax-blue) !important;
    border-radius: 10px !important;
    min-height: 2.55rem !important;
    font-weight: 700 !important;
    box-shadow: 0 2px 6px rgba(29,78,216,.12) !important;
    transition: background .15s ease, transform .15s ease, box-shadow .15s ease !important;
}
.stButton button:hover,
.stFormSubmitButton button:hover,
[data-testid="stFormSubmitButton"] button:hover {
    background: var(--ax-blue-dark) !important;
    border-color: var(--ax-blue-dark) !important;
    transform: translateY(-1px);
    box-shadow: 0 5px 12px rgba(29,78,216,.18) !important;
}

/* Alerts: flattened nested surfaces and readable variant-specific colors */
div[data-testid="stAlert"] {
    background: #EFF6FF !important;
    background-color: #EFF6FF !important;
    color: #17365D !important;
    border: 1px solid #BFDBFE !important;
    border-left: 4px solid #2563EB !important;
    border-radius: 12px !important;
    box-shadow: none !important;
    padding: .85rem 1rem !important;
}
div[data-testid="stAlert"] > div,
div[data-testid="stAlert"] [data-testid="stMarkdownContainer"],
div[data-testid="stAlert"] [data-testid="stMarkdownContainer"] > div,
div[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p,
div[data-testid="stAlert"] [data-testid="stMarkdownContainer"] span {
    background: transparent !important;
    background-color: transparent !important;
    color: #17365D !important;
    -webkit-text-fill-color: #17365D !important;
    opacity: 1 !important;
    box-shadow: none !important;
}
div[data-testid="stAlert"] svg {
    color: #1D4ED8 !important;
    fill: #1D4ED8 !important;
}
div[data-testid="stAlert"]:has(svg[aria-label*="success" i]) {
    background: #ECFDF5 !important;
    background-color: #ECFDF5 !important;
    border-color: #A7F3D0 !important;
    border-left-color: #059669 !important;
}
div[data-testid="stAlert"]:has(svg[aria-label*="success" i]) > div,
div[data-testid="stAlert"]:has(svg[aria-label*="success" i]) [data-testid="stMarkdownContainer"],
div[data-testid="stAlert"]:has(svg[aria-label*="success" i]) [data-testid="stMarkdownContainer"] * {
    background: transparent !important;
    color: #065F46 !important;
    -webkit-text-fill-color: #065F46 !important;
}
div[data-testid="stAlert"]:has(svg[aria-label*="success" i]) svg {
    color: #059669 !important;
    fill: #059669 !important;
}
div[data-testid="stAlert"]:has(svg[aria-label*="warning" i]) {
    background: #FFFBEB !important;
    background-color: #FFFBEB !important;
    border-color: #FDE68A !important;
    border-left-color: #D97706 !important;
}
div[data-testid="stAlert"]:has(svg[aria-label*="warning" i]) * {
    background: transparent !important;
    color: #92400E !important;
    -webkit-text-fill-color: #92400E !important;
}
div[data-testid="stAlert"]:has(svg[aria-label*="warning" i]) svg {
    color: #D97706 !important;
    fill: #D97706 !important;
}
div[data-testid="stAlert"]:has(svg[aria-label*="error" i]) {
    background: #FEF2F2 !important;
    background-color: #FEF2F2 !important;
    border-color: #FECACA !important;
    border-left-color: #DC2626 !important;
}
div[data-testid="stAlert"]:has(svg[aria-label*="error" i]) * {
    background: transparent !important;
    color: #991B1B !important;
    -webkit-text-fill-color: #991B1B !important;
}
div[data-testid="stAlert"]:has(svg[aria-label*="error" i]) svg {
    color: #DC2626 !important;
    fill: #DC2626 !important;
}

/* Tables and dataframes */
[data-testid="stDataFrame"],
[data-testid="stTable"] {
    background: #FFFFFF !important;
    color: var(--ax-text) !important;
    border: 1px solid var(--ax-border) !important;
    border-radius: 12px !important;
    overflow: hidden !important;
    box-shadow: 0 4px 14px rgba(15,35,60,.04) !important;
}
[data-testid="stDataFrame"] [role="grid"] {
    background: #FFFFFF !important;
    color: var(--ax-text) !important;
}
[data-testid="stDataFrame"] [role="columnheader"] {
    background: #EAF1F8 !important;
    color: var(--ax-navy) !important;
    font-weight: 750 !important;
}
[data-testid="stDataFrame"] [role="gridcell"] {
    color: #26384D !important;
    border-color: #E8EDF3 !important;
}

/* Tabs, radios, checkboxes, sliders and maps */
.stTabs [data-baseweb="tab-list"] { gap: .35rem; }
.stTabs [data-baseweb="tab"] {
    border-radius: 9px 9px 0 0;
    padding: .55rem .9rem;
}
[data-testid="stRadio"] > div { gap: .65rem; }
[data-testid="stIFrame"] iframe,
iframe[title*="streamlit_folium" i],
iframe {
    border-radius: 13px;
}
[data-testid="stProgressBar"] > div {
    background: #E2E8F0 !important;
    border-radius: 999px !important;
}

/* Small screens */
@media (max-width: 768px) {
    .block-container {
        padding: 1rem 1rem 2rem !important;
    }
    [data-testid="stMetric"] {
        min-height: 88px !important;
        padding: .8rem !important;
    }
    h1 { font-size: 1.8rem !important; }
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
        "Evidence Analysis",
        "Verification Queue",
        "System Validation",
        "Route Planner"
    ]
)
st.sidebar.divider()
st.sidebar.caption("PERSONAL PROJECT  •  PROTOTYPE v0.2")

# Fetch actual database records
reports = fetch_reports()
def add_confidence_scores(reports):
    evidence_scores = score_all_reports(reports)
    scored_reports = []

    for evidence in evidence_scores:
        scored_reports.append({
            "Confidence Score": evidence["score"],
            "Confidence Level": evidence["level"],
            "Corroborating Reports": evidence["corroborating_reports"],
            "Evidence Breakdown": evidence["components"],
            "Evidence Details": evidence,
        })

    return scored_reports


confidence_data = add_confidence_scores(reports)

# Overview
# Overview
if page == "Overview":

    st.markdown(
        """
        <div class="aegis-page-header">
            <div class="aegis-eyebrow" style="color:#10243A !important; -webkit-text-fill-color:#10243A !important; opacity:1 !important; visibility:visible !important; font-weight:800 !important;">AEGIS-X / DISASTER INTELLIGENCE NETWORK</div>
            <h1>Disaster Intelligence Dashboard</h1>
            <p>Evidence-Aware Disaster Intelligence &amp; Adaptive Routing Network</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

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

        # Keep the overview table concise and presentation-friendly.
        overview_df = df[[
            "ID", "Hazard", "Location", "Severity",
            "Status", "Confidence Score", "Confidence Level"
        ]].copy()
        overview_df["Location"] = overview_df["Location"].fillna("Unknown").astype(str).str.title()
        overview_df["Hazard"] = overview_df["Hazard"].fillna("Unknown").astype(str).str.title()

        def style_severity(value):
            palette = {
                "Critical": "background-color:#FEE2E2;color:#991B1B;font-weight:700;",
                "High": "background-color:#FFEDD5;color:#9A3412;font-weight:700;",
                "Medium": "background-color:#DBEAFE;color:#1E40AF;font-weight:700;",
                "Low": "background-color:#DCFCE7;color:#166534;font-weight:700;",
            }
            return palette.get(str(value), "")

        def style_status(value):
            palette = {
                "Verified": "background-color:#DCFCE7;color:#166534;font-weight:700;",
                "Pending": "background-color:#FEF3C7;color:#92400E;font-weight:700;",
                "Rejected": "background-color:#FEE2E2;color:#991B1B;font-weight:700;",
            }
            return palette.get(str(value), "")

        def style_confidence(value):
            palette = {
                "High Confidence": "background-color:#DCFCE7;color:#166534;font-weight:700;",
                "Moderate Confidence": "background-color:#DBEAFE;color:#1E40AF;font-weight:700;",
                "Low Confidence": "background-color:#F1F5F9;color:#475569;font-weight:700;",
            }
            return palette.get(str(value), "")

        styled_overview = overview_df.style.map(style_severity, subset=["Severity"]) \
            .map(style_status, subset=["Status"]) \
            .map(style_confidence, subset=["Confidence Level"])

        st.dataframe(
            styled_overview,
            width="stretch",
            hide_index=True,
            column_config={
                "ID": st.column_config.NumberColumn("ID", width="small"),
                "Hazard": st.column_config.TextColumn("Hazard", width="small"),
                "Location": st.column_config.TextColumn("Location", width="medium"),
                "Severity": st.column_config.TextColumn("Severity", width="small"),
                "Status": st.column_config.TextColumn("Status", width="small"),
                "Confidence Score": st.column_config.ProgressColumn(
                    "Confidence Score", min_value=0, max_value=100, format="%d/100"
                ),
                "Confidence Level": st.column_config.TextColumn("Confidence Level", width="medium"),
            }
        )

    else:
        st.info("No hazard reports submitted yet.")
# Report Hazard

# Report Hazard
elif page == "Report Hazard":

    st.title("Submit a Hazard Report")
    st.caption(
        "Share a location-based hazard observation to help build a clearer "
        "picture of local conditions."
    )

    # Page-specific styling: keep the form bright, readable and consistent
    # with the AEGIS-X light dashboard theme.
    st.markdown(
        """
        <style>
        div[data-testid="stForm"] {
            background: #FFFFFF;
            border: 1px solid #DCE5EF;
            border-radius: 18px;
            padding: 24px 26px 20px 26px;
            box-shadow: 0 8px 24px rgba(15, 39, 66, 0.06);
        }
        div[data-testid="stForm"] label,
        div[data-testid="stForm"] p,
        div[data-testid="stForm"] [data-testid="stMarkdownContainer"] {
            color: #243B53 !important;
        }
        div[data-testid="stForm"] input,
        div[data-testid="stForm"] textarea {
            background: #FFFFFF !important;
            color: #172B4D !important;
            border: 1px solid #C8D4E2 !important;
            border-radius: 10px !important;
        }
        div[data-testid="stForm"] input::placeholder,
        div[data-testid="stForm"] textarea::placeholder {
            color: #8292A6 !important;
            opacity: 1 !important;
        }
        div[data-testid="stForm"] button[kind="primaryFormSubmit"],
        div[data-testid="stForm"] button[kind="secondaryFormSubmit"] {
            min-height: 48px;
            border-radius: 11px !important;
            font-weight: 700 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div style="
            background:linear-gradient(110deg,#EAF2FF 0%,#F0FDFA 100%);
            border:1px solid #D8E6F3;border-radius:14px;
            padding:14px 18px;margin:4px 0 18px 0;">
          <div style="font-weight:700;color:#17365D;font-size:0.98rem;">
            Before you submit
          </div>
          <div style="color:#526579;font-size:0.86rem;margin-top:4px;">
            Provide the clearest location and description you can. Reports are
            observations and may require human verification.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("hazard_form"):

        st.markdown("#### 1. Reporter and hazard details")
        reporter_col, hazard_col = st.columns(2)

        with reporter_col:
            reporter = st.text_input(
                "Reporter Name",
                placeholder="Enter your name (optional)",
            )

        with hazard_col:
            hazard = st.selectbox(
                "Hazard Type",
                [
                    "Flood",
                    "Waterlogging",
                    "Road Blockage",
                    "Damaged Road"
                ],
            )

        st.markdown("#### 2. Incident location")
        location = st.text_input(
            "Location",
            placeholder="Area, street, landmark or locality",
        )

        coord_col1, coord_col2 = st.columns(2)

        with coord_col1:
            latitude = st.number_input(
                "Latitude",
                min_value=-90.0,
                max_value=90.0,
                value=0.0,
                format="%.6f",
                help="Latitude must be between -90 and 90.",
            )

        with coord_col2:
            longitude = st.number_input(
                "Longitude",
                min_value=-180.0,
                max_value=180.0,
                value=0.0,
                format="%.6f",
                help="Longitude must be between -180 and 180.",
            )

        st.caption(
            "Tip: Use decimal coordinates from a map. Example: "
            "25.435800, 81.846300."
        )

        st.markdown("#### 3. Severity and situation")
        severity = st.selectbox(
            "Severity",
            ["Low", "Medium", "High", "Critical"],
            help=(
                "Choose the observed severity. Critical should be reserved "
                "for immediately serious situations."
            ),
        )

        severity_guidance = {
            "Low": ("#DCFCE7", "#166534", "Minor issue; limited immediate impact."),
            "Medium": ("#DBEAFE", "#1D4ED8", "Noticeable issue; use caution."),
            "High": ("#FFEDD5", "#9A3412", "Serious issue; significant disruption or risk."),
            "Critical": ("#FEE2E2", "#991B1B", "Severe situation requiring urgent human attention."),
        }
        sev_bg, sev_fg, sev_text = severity_guidance[severity]
        st.markdown(
            f"""
            <div style="background:{sev_bg};border:1px solid {sev_fg}33;
                        border-radius:10px;padding:10px 13px;margin:2px 0 12px 0;">
              <span style="color:{sev_fg};font-weight:700;">{severity}</span>
              <span style="color:{sev_fg};"> — {sev_text}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        description = st.text_area(
            "Describe the situation",
            placeholder=(
                "What happened? What can you observe? Mention nearby landmarks, "
                "road conditions, water level or other useful details."
            ),
            height=150,
            help="Clear, specific descriptions help reviewers assess the report.",
        )

        st.markdown(
            """
            <div style="color:#64748B;font-size:0.8rem;margin:4px 0 12px 0;">
              Please avoid guessing. Submit only details you observed or can
              reasonably identify.
            </div>
            """,
            unsafe_allow_html=True,
        )

        submit = st.form_submit_button(
            "Submit Hazard Report",
            type="primary",
            width="stretch",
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
        "Explore reported hazards geographically. Filters affect the map, "
        "summary metrics and the report list below."
    )

    # Keep only reports with usable geographic coordinates.
    valid_reports = []
    for report in reports:
        try:
            lat = float(report[4])
            lon = float(report[5])
            if -90 <= lat <= 90 and -180 <= lon <= 180 and not (lat == 0 and lon == 0):
                valid_reports.append(report)
        except (TypeError, ValueError):
            continue

    if valid_reports:
        severity_order = ["Critical", "High", "Medium", "Low"]
        hazard_options = sorted({str(r[2]) for r in valid_reports if r[2]})
        severity_options = [s for s in severity_order if any(str(r[6]) == s for r in valid_reports)]
        status_options = ["Pending", "Verified", "Rejected"]
        available_statuses = [s for s in status_options if any(str(r[8]) == s for r in valid_reports)]

        st.subheader("Map Filters")
        filter_col1, filter_col2, filter_col3 = st.columns(3)
        with filter_col1:
            selected_hazards = st.multiselect(
                "Hazard type",
                options=hazard_options,
                default=hazard_options,
                key="live_map_hazard_filter",
            )
        with filter_col2:
            selected_severities = st.multiselect(
                "Severity",
                options=severity_options,
                default=severity_options,
                key="live_map_severity_filter",
            )
        with filter_col3:
            selected_statuses = st.multiselect(
                "Verification status",
                options=available_statuses,
                default=available_statuses,
                key="live_map_status_filter",
            )

        filtered_reports = [
            r for r in valid_reports
            if str(r[2]) in selected_hazards
            and str(r[6]) in selected_severities
            and str(r[8]) in selected_statuses
        ]

        total_mapped = len(filtered_reports)
        critical_count = sum(1 for r in filtered_reports if r[6] == "Critical")
        high_count = sum(1 for r in filtered_reports if r[6] == "High")
        pending_count = sum(1 for r in filtered_reports if r[8] == "Pending")

        st.subheader("Live Hazard Overview")
        metric_cols = st.columns(4)
        metric_cols[0].metric("Mapped Reports", total_mapped)
        metric_cols[1].metric("Critical", critical_count)
        metric_cols[2].metric("High Severity", high_count)
        metric_cols[3].metric("Pending Review", pending_count)

        # Severity legend
        st.markdown("#### Severity legend")
        legend_cols = st.columns(4)
        legend_items = [
            ("Critical", "#DC2626", "Urgent attention"),
            ("High", "#EA580C", "Serious hazard"),
            ("Medium", "#2563EB", "Moderate hazard"),
            ("Low", "#16A34A", "Lower reported severity"),
        ]
        for col, (label, color, description) in zip(legend_cols, legend_items):
            with col:
                st.markdown(
                    f"""
                    <div style="background:#FFFFFF;border:1px solid #DCE5EF;
                                border-radius:12px;padding:10px 12px;
                                min-height:66px;">
                      <div style="display:flex;align-items:center;gap:8px;
                                  color:#172B4D;font-weight:700;">
                        <span style="width:10px;height:10px;border-radius:50%;
                                     background:{color};display:inline-block;"></span>
                        {label}
                      </div>
                      <div style="color:#64748B;font-size:0.78rem;margin-top:4px;">
                        {description}
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.divider()

        if filtered_reports:
            center_lat = sum(float(r[4]) for r in filtered_reports) / len(filtered_reports)
            center_lon = sum(float(r[5]) for r in filtered_reports) / len(filtered_reports)

            hazard_map = folium.Map(
                location=[center_lat, center_lon],
                zoom_start=12,
                tiles="OpenStreetMap",
                control_scale=True,
            )

            severity_colors = {
                "Low": "#16A34A",
                "Medium": "#2563EB",
                "High": "#EA580C",
                "Critical": "#DC2626",
            }

            marker_cluster = MarkerCluster(
                name="Hazard reports",
                options={"showCoverageOnHover": False, "maxClusterRadius": 45},
            ).add_to(hazard_map)

            for report in filtered_reports:
                report_id, reporter, hazard, location, lat, lon, severity, description, status, created_at = report
                color = severity_colors.get(str(severity), "#64748B")

                popup_html = f"""
                <div style="font-family:Arial,sans-serif;min-width:210px;color:#172B4D;">
                    <div style="font-size:15px;font-weight:700;margin-bottom:8px;">
                        {html.escape(str(hazard))} · Report #{report_id}
                    </div>
                    <div><b>Location:</b> {html.escape(str(location))}</div>
                    <div><b>Severity:</b> <span style="color:{color};font-weight:700;">{html.escape(str(severity))}</span></div>
                    <div><b>Status:</b> {html.escape(str(status))}</div>
                    <div><b>Reported:</b> {html.escape(str(created_at))}</div>
                    <hr style="margin:7px 0;">
                    <div style="white-space:normal;max-width:260px;">
                        {html.escape(str(description or "No description provided."))}
                    </div>
                </div>
                """

                folium.CircleMarker(
                    location=[float(lat), float(lon)],
                    radius=9 if severity == "Critical" else 7,
                    color="#FFFFFF",
                    weight=2,
                    fill=True,
                    fill_color=color,
                    fill_opacity=0.92,
                    tooltip=f"{hazard} · {severity} · #{report_id}",
                    popup=folium.Popup(popup_html, max_width=320),
                ).add_to(marker_cluster)

            folium.LayerControl(collapsed=True).add_to(hazard_map)
            if len(filtered_reports) > 1:
                hazard_map.fit_bounds(
                    [[float(r[4]), float(r[5])] for r in filtered_reports],
                    padding=(28, 28),
                )

            st.subheader("Geographical Hazard Map")
            st.caption(
                "Select a marker to inspect its report. Nearby markers are grouped "
                "to keep the map readable when reports overlap."
            )
            st_folium(
                hazard_map,
                height=620,
                width="stretch",
                key="aegis_live_hazard_map_v2",
                returned_objects=[],
            )

            st.subheader("Filtered Hazard Reports")
            table_rows = []
            for r in sorted(filtered_reports, key=lambda item: item[0], reverse=True):
                table_rows.append({
                    "Report ID": r[0],
                    "Hazard": r[2],
                    "Location": str(r[3]).title() if r[3] else "—",
                    "Severity": r[6],
                    "Status": r[8],
                    "Reported At": r[9],
                })
            st.dataframe(
                pd.DataFrame(table_rows),
                use_container_width=True,
                hide_index=True,
            )
            st.caption(
                f"Showing {len(filtered_reports)} of {len(valid_reports)} geocoded reports. "
                "Map markers represent submitted reports, not independently confirmed hazards."
            )
        else:
            st.info(
                "No reports match the selected filters. Select at least one hazard type, "
                "severity and verification status to display map markers."
            )
    else:
        st.info(
            "No reports with valid geographical coordinates are available. "
            "Submit a hazard report with valid latitude and longitude to populate the map."
        )

# Incidents
elif page == "Incidents":

    st.title("Incident Management")
    st.caption(
        "Search, filter and review submitted hazard reports, their verification "
        "status and evidence-confidence scores."
    )

    if reports:
        incident_rows = []
        for index, report in enumerate(reports):
            confidence_item = (
                confidence_data[index]
                if index < len(confidence_data)
                else {"Confidence Score": 0, "Confidence Level": "Unavailable"}
            )

            incident_rows.append({
                "ID": report[0],
                "Reporter": report[1] or "Anonymous",
                "Hazard": report[2],
                "Location": str(report[3]).title() if report[3] else "—",
                "Latitude": report[4],
                "Longitude": report[5],
                "Severity": report[6],
                "Description": report[7] or "",
                "Status": report[8],
                "Created At": report[9],
                "Confidence Score": int(confidence_item.get("Confidence Score", 0) or 0),
                "Confidence Level": confidence_item.get("Confidence Level", "Unavailable"),
            })

        df = pd.DataFrame(incident_rows)

        st.markdown(
            """
            <div style="background:linear-gradient(110deg,#EAF2FF,#F0FDFA);
                        border:1px solid #D8E6F3;border-radius:14px;
                        padding:14px 18px;margin:4px 0 18px 0;">
              <div style="font-weight:700;color:#17365D;">Incident register</div>
              <div style="color:#526579;font-size:0.86rem;margin-top:4px;">
                Use the filters to narrow the register. Select a row in the
                table to inspect the corresponding report below.
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Summary counts reflect the complete incident register.
        summary_cols = st.columns(4)
        summary_cols[0].metric("Total Incidents", len(df))
        summary_cols[1].metric("Critical", int((df["Severity"] == "Critical").sum()))
        summary_cols[2].metric("Pending Review", int((df["Status"] == "Pending").sum()))
        summary_cols[3].metric("Verified", int((df["Status"] == "Verified").sum()))

        st.subheader("Search and filters")
        search_col, hazard_col, severity_col, status_col = st.columns([1.6, 1, 1, 1])

        with search_col:
            search_term = st.text_input(
                "Search incidents",
                placeholder="ID, reporter, location or description",
                key="incident_search",
            )
        with hazard_col:
            hazard_values = sorted(df["Hazard"].dropna().astype(str).unique().tolist())
            selected_hazards = st.multiselect(
                "Hazard type",
                hazard_values,
                default=hazard_values,
                key="incident_hazard_filter",
            )
        with severity_col:
            severity_values = ["Critical", "High", "Medium", "Low"]
            available_severities = [v for v in severity_values if v in df["Severity"].astype(str).values]
            selected_severities = st.multiselect(
                "Severity",
                available_severities,
                default=available_severities,
                key="incident_severity_filter",
            )
        with status_col:
            status_values = ["Pending", "Verified", "Rejected"]
            available_statuses = [v for v in status_values if v in df["Status"].astype(str).values]
            selected_statuses = st.multiselect(
                "Status",
                available_statuses,
                default=available_statuses,
                key="incident_status_filter",
            )

        filtered_df = df[
            df["Hazard"].astype(str).isin(selected_hazards)
            & df["Severity"].astype(str).isin(selected_severities)
            & df["Status"].astype(str).isin(selected_statuses)
        ].copy()

        if search_term.strip():
            query = search_term.strip().lower()
            search_columns = ["ID", "Reporter", "Hazard", "Location", "Description", "Status"]
            search_mask = filtered_df[search_columns].astype(str).apply(
                lambda column: column.str.lower().str.contains(query, regex=False)
            ).any(axis=1)
            filtered_df = filtered_df[search_mask]

        st.caption(f"Showing {len(filtered_df)} of {len(df)} incidents.")

        if not filtered_df.empty:
            display_df = filtered_df[
                [
                    "ID", "Reporter", "Hazard", "Location", "Severity",
                    "Status", "Confidence Score", "Confidence Level", "Created At"
                ]
            ].copy()

            # Apply readable severity and status colors while retaining the
            # underlying report values and database records unchanged.
            def style_severity(value):
                palette = {
                    "Critical": "background-color:#FEE2E2;color:#991B1B;font-weight:700;",
                    "High": "background-color:#FFEDD5;color:#9A3412;font-weight:700;",
                    "Medium": "background-color:#DBEAFE;color:#1D4ED8;font-weight:700;",
                    "Low": "background-color:#DCFCE7;color:#166534;font-weight:700;",
                }
                return palette.get(value, "")

            def style_status(value):
                palette = {
                    "Verified": "background-color:#DCFCE7;color:#166534;font-weight:700;",
                    "Pending": "background-color:#FEF3C7;color:#92400E;font-weight:700;",
                    "Rejected": "background-color:#FEE2E2;color:#991B1B;font-weight:700;",
                }
                return palette.get(value, "")

            styled_display = (
                display_df.style
                .map(style_severity, subset=["Severity"])
                .map(style_status, subset=["Status"])
                .format({"Confidence Score": "{:.0f}/100"})
            )

            st.dataframe(
                styled_display,
                use_container_width=True,
                hide_index=True,
                height=min(440, 76 + 42 * len(display_df)),
                column_config={
                    "ID": st.column_config.NumberColumn("ID", width="small"),
                    "Reporter": st.column_config.TextColumn("Reporter", width="medium"),
                    "Hazard": st.column_config.TextColumn("Hazard", width="medium"),
                    "Location": st.column_config.TextColumn("Location", width="medium"),
                    "Severity": st.column_config.TextColumn("Severity", width="small"),
                    "Status": st.column_config.TextColumn("Status", width="small"),
                    "Confidence Score": st.column_config.TextColumn("Confidence", width="small"),
                    "Confidence Level": st.column_config.TextColumn("Evidence Level", width="medium"),
                    "Created At": st.column_config.TextColumn("Created At", width="medium"),
                },
            )

            st.subheader("Incident details")
            selected_id = st.selectbox(
                "Select an incident to inspect",
                options=filtered_df["ID"].tolist(),
                format_func=lambda value: (
                    f"Report #{value} · "
                    f"{filtered_df.loc[filtered_df['ID'] == value, 'Hazard'].iloc[0]} · "
                    f"{filtered_df.loc[filtered_df['ID'] == value, 'Severity'].iloc[0]}"
                ),
                key="incident_detail_selector",
            )

            selected = filtered_df.loc[filtered_df["ID"] == selected_id].iloc[0]
            detail_col1, detail_col2, detail_col3 = st.columns(3)
            detail_col1.metric("Confidence Score", f"{selected['Confidence Score']}/100")
            detail_col2.metric("Severity", str(selected["Severity"]))
            detail_col3.metric("Verification Status", str(selected["Status"]))

            with st.container(border=True):
                st.markdown(f"#### {selected['Hazard']} · Report #{selected['ID']}")
                st.write(f"**Location:** {selected['Location']}")
                st.write(f"**Reporter:** {selected['Reporter']}")
                st.write(f"**Coordinates:** {selected['Latitude']}, {selected['Longitude']}")
                st.write(f"**Reported at:** {selected['Created At']}")
                st.write("**Description**")
                st.write(selected["Description"] or "No description provided.")

                score = max(0, min(100, int(selected["Confidence Score"])))
                st.write(f"**Evidence confidence: {score}/100 — {selected['Confidence Level']}**")
                st.progress(score / 100)

            st.caption(
                "Confidence is a heuristic evidence-strength score, not the "
                "probability that a hazard is real."
            )
        else:
            st.info("No incidents match the current search and filter settings.")

    else:
        st.info("No incidents available yet. Submit a hazard report to populate this register.")

# Incident Clusters
elif page == "Incident Clusters":

    st.title("Incident Intelligence Clusters")
    st.caption(
        "Reports are grouped by matching hazard type, nearby coordinates, "
        "and a configurable time window. Clustering is a heuristic, not proof "
        "that reports describe the exact same physical event."
    )

    settings_col1, settings_col2 = st.columns(2)
    with settings_col1:
        cluster_radius = st.slider(
            "Geographical radius (metres)",
            min_value=100,
            max_value=2000,
            value=500,
            step=50,
            help="Reports of the same hazard type within this distance may be grouped.",
        )
    with settings_col2:
        cluster_hours = st.slider(
            "Time window (hours)",
            min_value=1,
            max_value=48,
            value=6,
            step=1,
            help="When both report timestamps exist, they must be within this time window.",
        )

    clusters = cluster_incidents(
        reports,
        radius_m=cluster_radius,
        time_window_hours=cluster_hours,
    )

    valid_geocoded_reports = [
        report for report in reports
        if report[4] is not None
        and report[5] is not None
        and -90 <= float(report[4]) <= 90
        and -180 <= float(report[5]) <= 180
        and not (float(report[4]) == 0 and float(report[5]) == 0)
    ]

    clustered_report_ids = {
        report[0]
        for cluster in clusters
        for report in cluster
    }
    unclustered_count = sum(
        1 for report in valid_geocoded_reports
        if report[0] not in clustered_report_ids
    )

    metric1, metric2, metric3 = st.columns(3)
    metric1.metric("Incident Clusters", len(clusters))
    metric2.metric("Reports in Clusters", len(clustered_report_ids))
    metric3.metric("Unclustered Geocoded Reports", unclustered_count)

    st.divider()

    if clusters:
        st.subheader("Cluster Map")

        cluster_map = folium.Map(
            location=[
                sum(float(report[4]) for report in valid_geocoded_reports)
                / max(len(valid_geocoded_reports), 1),
                sum(float(report[5]) for report in valid_geocoded_reports)
                / max(len(valid_geocoded_reports), 1),
            ],
            zoom_start=13,
            tiles="OpenStreetMap",
        )
        marker_group = MarkerCluster(name="Incident clusters").add_to(cluster_map)

        severity_colors = {
            "Low": "green",
            "Medium": "blue",
            "High": "orange",
            "Critical": "red",
        }

        for cluster_number, cluster in enumerate(clusters, start=1):
            summary = summarize_cluster(cluster)
            center_lat = summary["center_latitude"]
            center_lon = summary["center_longitude"]
            if center_lat is None or center_lon is None:
                continue

            color = severity_colors.get(summary["highest_severity"], "gray")
            popup_html = (
                f"<b>Cluster #{cluster_number}</b><br>"
                f"Hazard: {summary['hazard_type']}<br>"
                f"Reports: {summary['report_count']}<br>"
                f"Highest severity: {summary['highest_severity']}<br>"
                f"Report IDs: {', '.join(map(str, summary['report_ids']))}"
            )
            folium.Marker(
                [center_lat, center_lon],
                tooltip=f"Cluster #{cluster_number}: {summary['hazard_type']}",
                popup=folium.Popup(popup_html, max_width=320),
                icon=folium.Icon(color=color, icon="warning-sign"),
            ).add_to(marker_group)

        folium.LayerControl().add_to(cluster_map)
        st_folium(
            cluster_map,
            width=None,
            height=480,
            key="incident_cluster_map",
        )

        st.subheader("Cluster Details")
        for number, cluster in enumerate(clusters, start=1):
            summary = summarize_cluster(cluster)

            with st.expander(
                f"Cluster #{number} — {summary['hazard_type']} "
                f"({summary['report_count']} reports) — "
                f"{summary['highest_severity']}",
                expanded=(number == 1),
            ):
                info1, info2, info3 = st.columns(3)
                info1.metric("Reports", summary["report_count"])
                info2.metric("Highest Severity", summary["highest_severity"])
                info3.metric(
                    "Max distance from centre",
                    f"{summary['max_distance_from_center_m']} m"
                    if summary["max_distance_from_center_m"] is not None
                    else "N/A",
                )

                st.write(
                    "**Approximate cluster centre:**",
                    f"{summary['center_latitude']}, {summary['center_longitude']}",
                )
                st.write(
                    "**Reported locations:**",
                    ", ".join(summary["locations"]) or "Not provided",
                )

                cluster_df = pd.DataFrame(
                    cluster,
                    columns=[
                        "ID", "Reporter", "Hazard", "Location",
                        "Latitude", "Longitude", "Severity",
                        "Description", "Status", "Created At",
                    ],
                )
                st.dataframe(
                    cluster_df[
                        [
                            "ID", "Reporter", "Severity",
                            "Location", "Status", "Created At",
                        ]
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
    else:
        st.info(
            "No clusters found with the current settings. Submit at least "
            "two reports of the same hazard type with valid coordinates "
            "within the selected radius and time window."
        )

    with st.expander("How clustering works"):
        st.markdown(
            """
            1. Reports must have valid latitude and longitude.
            2. Hazard types must match (for example, Flood with Flood).
            3. Report coordinates must be within the selected radius.
            4. If both timestamps are available, they must be within the selected time window.
            5. Connected matching reports are grouped into one cluster.

            **Important:** A cluster indicates related reports, not a verified incident.
            Human verification is still required before treating it as confirmed.
            """
        )

# Evidence Analysis
elif page == "Evidence Analysis":

    st.title("Evidence Confidence Analysis")
    st.caption(
        "Explainable heuristic scores based on corroboration, location, "
        "freshness and description quality. Scores are not probabilities "
        "and do not confirm that an incident is genuine."
    )

    if reports:
        score_values = [
            item["Confidence Score"] for item in confidence_data
        ]
        high_count = sum(
            1 for item in confidence_data
            if item["Confidence Level"] == "High Confidence"
        )
        moderate_count = sum(
            1 for item in confidence_data
            if item["Confidence Level"] == "Moderate Confidence"
        )
        low_count = sum(
            1 for item in confidence_data
            if item["Confidence Level"] == "Low Confidence"
        )

        metric1, metric2, metric3, metric4 = st.columns(4)
        metric1.metric("Reports Analysed", len(reports))
        metric2.metric("High Confidence", high_count)
        metric3.metric("Moderate Confidence", moderate_count)
        metric4.metric("Low Confidence", low_count)

        evidence_rows = []
        for report, evidence in zip(reports, confidence_data):
            evidence_rows.append({
                "Report ID": report[0],
                "Hazard": report[2],
                "Location": report[3],
                "Severity": report[6],
                "Confidence Score": evidence["Confidence Score"],
                "Confidence Level": evidence["Confidence Level"],
                "Corroborating Reports": evidence["Corroborating Reports"],
                "Status": report[8],
            })

        st.subheader("Report Evidence Scores")
        st.dataframe(
            pd.DataFrame(evidence_rows),
            use_container_width=True,
            hide_index=True,
        )

        report_options = {
            f"Report #{report[0]} — {report[2]} — {report[3]}": index
            for index, report in enumerate(reports)
        }
        selected_label = st.selectbox(
            "Inspect an individual report",
            list(report_options.keys()),
        )
        selected_index = report_options[selected_label]
        selected_report = reports[selected_index]
        selected_evidence = confidence_data[selected_index]

        st.subheader("Evidence Breakdown")
        st.write(
            f"**Report #{selected_report[0]}:** "
            f"{selected_report[2]} at {selected_report[3]}"
        )
        st.metric(
            "Evidence Confidence Score",
            f"{selected_evidence['Confidence Score']:.0f} / 100",
            selected_evidence["Confidence Level"],
        )

        breakdown = selected_evidence["Evidence Breakdown"]
        breakdown_columns = st.columns(4)
        for column, (label, value) in zip(
            breakdown_columns, breakdown.items()
        ):
            maximum = int(label.split("(")[1].split(")")[0])
            column.metric(label, f"{value} / {maximum}")

        details = selected_evidence["Evidence Details"]
        st.write(
            "**Corroborating report IDs:**",
            ", ".join(map(str, details["corroborating_report_ids"]))
            if details["corroborating_report_ids"]
            else "None found",
        )
        st.write("**Report freshness:**", details["age_label"])
        st.write(
            "**Description length:**",
            f"{details['description_length']} characters",
        )

        st.info(
            "Interpretation: a higher score means the report has more "
            "supporting evidence under these prototype rules. It is not "
            "a statistical probability, authenticity guarantee, or substitute "
            "for human verification."
        )
    else:
        st.info("No reports available for evidence analysis.")

# Verification Queue
elif page == "Verification Queue":

    st.title("Human Verification Queue")
    st.caption(
        "Review submitted hazard reports and record a human decision. "
        "Automated priority is advisory; it does not verify an incident."
    )

    verification_records = []
    for index, report in enumerate(reports):
        severity = report[6]
        score = confidence_data[index]["Confidence Score"]
        priority = get_verification_priority(severity, score)
        reasons = generate_verification_reason(severity, score)

        verification_records.append({
            "Report ID": report[0],
            "Hazard": report[2],
            "Location": report[3],
            "Severity": severity,
            "Confidence Score": score,
            "Priority": priority,
            "Reason": "; ".join(reasons),
            "Status": report[8],
        })

    priority_order = {
        "Urgent": 0,
        "Needs Verification": 1,
        "Review Recommended": 2,
        "Normal": 3,
    }
    verification_records.sort(
        key=lambda item: (
            priority_order.get(item["Priority"], 4),
            item["Report ID"],
        )
    )

    pending_records = [
        item for item in verification_records
        if item["Status"] == "Pending"
    ]
    verified_count = sum(
        1 for item in verification_records if item["Status"] == "Verified"
    )
    rejected_count = sum(
        1 for item in verification_records if item["Status"] == "Rejected"
    )

    metric_cols = st.columns(4)
    metric_cols[0].metric("Total Reports", len(verification_records))
    metric_cols[1].metric("Pending Review", len(pending_records))
    metric_cols[2].metric("Verified", verified_count)
    metric_cols[3].metric("Rejected", rejected_count)

    st.divider()
    st.subheader("Verification Priority List")

    if verification_records:
        st.dataframe(
            pd.DataFrame(verification_records),
            use_container_width=True,
            hide_index=True,
        )

        st.subheader("Review a Report")
        report_labels = {
            f"#{item['Report ID']} — {item['Hazard']} — "
            f"{item['Location']} — {item['Status']}": item["Report ID"]
            for item in verification_records
        }
        selected_label = st.selectbox(
            "Select report",
            list(report_labels.keys()),
        )
        selected_id = report_labels[selected_label]
        selected_report = next(
            report for report in reports if report[0] == selected_id
        )
        selected_index = next(
            index for index, report in enumerate(reports)
            if report[0] == selected_id
        )
        selected_evidence = confidence_data[selected_index]
        selected_priority = get_verification_priority(
            selected_report[6],
            selected_evidence["Confidence Score"],
        )

        detail_col1, detail_col2, detail_col3 = st.columns(3)
        detail_col1.metric("Severity", selected_report[6])
        detail_col2.metric(
            "Evidence Score",
            f"{selected_evidence['Confidence Score']:.0f}/100",
        )
        detail_col3.metric("Review Priority", selected_priority)

        st.write("**Description:**")
        st.write(selected_report[7] or "No description provided.")

        with st.form(f"verification_form_{selected_id}"):
            status_options = ["Pending", "Verified", "Rejected"]
            current_status = (
                selected_report[8]
                if selected_report[8] in status_options
                else "Pending"
            )
            new_status = st.selectbox(
                "Decision",
                status_options,
                index=status_options.index(current_status),
            )
            reviewer = st.text_input(
                "Reviewer",
                value="Admin",
                help="Enter the name or role of the person reviewing this report.",
            )
            remarks = st.text_area(
                "Verification remarks",
                placeholder=(
                    "Record what was checked, evidence reviewed, "
                    "or why the report was accepted/rejected."
                ),
            )
            submitted = st.form_submit_button(
                "Save Verification Decision",
                type="primary",
            )

            if submitted:
                if new_status in ["Verified", "Rejected"] and not remarks.strip():
                    st.error(
                        "Please add verification remarks before marking "
                        "a report Verified or Rejected."
                    )
                else:
                    try:
                        update_report_verification(
                            selected_id,
                            new_status,
                            verification_notes=remarks,
                            verified_by=reviewer,
                        )
                        st.success(
                            f"Report #{selected_id} updated to {new_status}."
                        )
                        st.rerun()
                    except Exception as error:
                        st.error(f"Could not save the decision: {error}")

        st.caption(
            "A Verified or Rejected decision requires reviewer remarks. "
            "You can keep a report Pending while more evidence is collected."
        )
    else:
        st.info("No hazard reports are available yet.")

    with st.expander("Verification policy"):
        st.markdown(
            """
            - **Urgent:** Critical reports, or high-severity reports with weak evidence.
            - **Needs Verification:** Evidence score below 50.
            - **Review Recommended:** High severity or evidence score below 75.
            - **Normal:** Other reports.

            Priority is an advisory sorting rule. A human reviewer must inspect
            the available evidence before changing a report to Verified or Rejected.
            """
        )


# System Validation
elif page == "System Validation":

    st.title("AEGIS-X | System Validation")
    st.caption(
        "Final integration overview of reports, clustering, evidence scoring, "
        "human verification and routing readiness."
    )

    total_reports = len(reports)
    pending_total = sum(1 for report in reports if report[8] == "Pending")
    verified_total = sum(1 for report in reports if report[8] == "Verified")
    rejected_total = sum(1 for report in reports if report[8] == "Rejected")

    valid_geo_reports = []
    invalid_geo_count = 0
    for report in reports:
        try:
            lat, lon = float(report[4]), float(report[5])
            if -90 <= lat <= 90 and -180 <= lon <= 180 and not (lat == 0 and lon == 0):
                valid_geo_reports.append(report)
            else:
                invalid_geo_count += 1
        except (TypeError, ValueError):
            invalid_geo_count += 1

    clustered_reports = set()
    try:
        all_clusters = cluster_incidents(reports)
        for cluster in all_clusters:
            clustered_reports.update(report[0] for report in cluster)
    except Exception as error:
        all_clusters = []
        st.warning(f"Clustering check could not complete: {error}")

    high_confidence = sum(
        1 for item in confidence_data
        if item["Confidence Level"] == "High Confidence"
    )

    metric_cols = st.columns(4)
    metric_cols[0].metric("Total Reports", total_reports)
    metric_cols[1].metric("Verified", verified_total)
    metric_cols[2].metric("Pending", pending_total)
    metric_cols[3].metric("Rejected", rejected_total)

    st.divider()
    st.subheader("Module Readiness")

    module_rows = [
        {
            "Module": "Hazard Reporting & Database",
            "Current Check": f"{total_reports} report records loaded",
            "Status": "Ready" if total_reports >= 0 else "Check",
        },
        {
            "Module": "Incident Clustering",
            "Current Check": f"{len(all_clusters)} clusters; {len(clustered_reports)} reports grouped",
            "Status": "Ready",
        },
        {
            "Module": "Evidence Confidence",
            "Current Check": f"{len(confidence_data)} reports scored; {high_confidence} high confidence",
            "Status": "Ready" if len(confidence_data) == total_reports else "Check",
        },
        {
            "Module": "Human Verification",
            "Current Check": f"{verified_total} verified; {pending_total} pending; {rejected_total} rejected",
            "Status": "Ready",
        },
        {
            "Module": "Risk-aware Routing",
            "Current Check": "Uses selected eligible reports; run a route test to validate",
            "Status": "Ready for runtime test",
        },
    ]

    st.dataframe(
        pd.DataFrame(module_rows),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Data Quality")
    quality_cols = st.columns(3)
    quality_cols[0].metric("Geocoded Reports", len(valid_geo_reports))
    quality_cols[1].metric("Invalid Coordinates", invalid_geo_count)
    quality_cols[2].metric("Reports in Clusters", len(clustered_reports))

    if invalid_geo_count:
        st.warning(
            f"{invalid_geo_count} report(s) have missing or invalid coordinates. "
            "They are excluded from location-based analysis."
        )
    else:
        st.success("All report coordinates pass basic range validation.")

    st.info(
        "This page is a runtime checklist, not a formal certification. "
        "A module marked Ready means its data and UI components loaded; "
        "real-world reliability still requires field validation."
    )

# Route Planner

elif page == "Route Planner":

    st.title("AEGIS-X | Real Road Route Planner")

    @st.cache_resource
    def load_city_graph(city_name):
        return download_city_network(city_name)

    city_options = {
        "Prayagraj": "Prayagraj, Uttar Pradesh, India",
        "Delhi": "Delhi, India",
        "Mumbai": "Mumbai, Maharashtra, India",
        "Vijayawada": "Vijayawada, Andhra Pradesh, India",
        "Varanasi": "Varanasi, Uttar Pradesh, India",
        "Lucknow": "Lucknow, Uttar Pradesh, India"
    }

    selected_city = st.selectbox(
        "Select Your City",
        list(city_options.keys())
    )

    st.caption(
        f"Real OpenStreetMap Road Network | {selected_city}"
    )

    graph = load_city_graph(
        city_options[selected_city]
    )
    st.session_state.route_graph = graph

    # Filter hazard reports belonging to selected city
    city_nodes = list(graph.nodes(data=True))

    min_lat = min(data["y"] for _, data in city_nodes)
    max_lat = max(data["y"] for _, data in city_nodes)

    min_lon = min(data["x"] for _, data in city_nodes)
    max_lon = max(data["x"] for _, data in city_nodes)

    routing_policy = st.radio(
        "Reports used for route risk analysis",
        [
            "Verified reports only",
            "Verified + Pending (testing mode)",
        ],
        horizontal=True,
        help=(
            "Rejected reports are always excluded. In operational use, "
            "prefer Verified reports only. Pending reports can be included "
            "during prototype testing, clearly as unverified signals."
        ),
    )

    eligible_statuses = (
        {"Verified"}
        if routing_policy == "Verified reports only"
        else {"Verified", "Pending"}
    )

    city_reports = [
        report for report in reports
        if report[8] in eligible_statuses
        and report[4] is not None
        and report[5] is not None
        and min_lat <= float(report[4]) <= max_lat
        and min_lon <= float(report[5]) <= max_lon
    ]

    rejected_city_reports = [
        report for report in reports
        if report[8] == "Rejected"
        and report[4] is not None
        and report[5] is not None
        and min_lat <= float(report[4]) <= max_lat
        and min_lon <= float(report[5]) <= max_lon
    ]

    route_metric_cols = st.columns(3)
    route_metric_cols[0].metric(
        "Eligible Hazard Reports",
        len(city_reports),
    )
    route_metric_cols[1].metric(
        "Verified Reports",
        sum(1 for report in city_reports if report[8] == "Verified"),
    )
    route_metric_cols[2].metric(
        "Rejected Excluded",
        len(rejected_city_reports),
    )

    if not city_reports:
        st.warning(
            "No eligible hazard reports are available for this city and policy. "
            "Choose testing mode to include Pending reports, or verify reports "
            "in the Verification Queue. Rejected reports remain excluded."
        )


    
    st.subheader("Select Locations on Map")

    # Initialize location states
    if "start_location" not in st.session_state:
        st.session_state.start_location = None

    if "end_location" not in st.session_state:
        st.session_state.end_location = None

    if "location_city" not in st.session_state:
        st.session_state.location_city = selected_city

    # Reset selections when city changes
    if st.session_state.location_city != selected_city:
        st.session_state.start_location = None
        st.session_state.end_location = None
        st.session_state.real_route_result = None
        st.session_state.location_city = selected_city

    selection_mode = st.radio(
        "Choose what to select",
        ["Starting Point", "Destination"],
        horizontal=True
    )

    # Center map on selected city's road network
    center_lat = sum(
        data["y"] for _, data in graph.nodes(data=True)
    ) / len(graph.nodes)

    center_lon = sum(
        data["x"] for _, data in graph.nodes(data=True)
    ) / len(graph.nodes)

    picker_map = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=13,
        tiles="OpenStreetMap"
    )

    # Show previously selected points
    if st.session_state.start_location:
        folium.Marker(
            st.session_state.start_location,
            tooltip="Starting Point",
            icon=folium.Icon(color="green")
        ).add_to(picker_map)

    if st.session_state.end_location:
        folium.Marker(
            st.session_state.end_location,
            tooltip="Destination",
            icon=folium.Icon(color="red")
        ).add_to(picker_map)

    st.info(
        f"Click the map to select your {selection_mode.lower()}."
    )

    map_click = st_folium(
        picker_map,
        width=1000,
        height=500,
        key=f"location_picker_{selected_city}"
    )

    if map_click and map_click.get("last_clicked"):

        clicked_lat = map_click["last_clicked"]["lat"]
        clicked_lon = map_click["last_clicked"]["lng"]

        if selection_mode == "Starting Point":
            st.session_state.start_location = [
                clicked_lat,
                clicked_lon
            ]
        else:
            st.session_state.end_location = [
                clicked_lat,
                clicked_lon
            ]

    st.write("Starting Point:", st.session_state.start_location)
    st.write("Destination:", st.session_state.end_location)

    # Manual coordinate entry for precise route testing
    st.markdown("### Or Enter Coordinates Manually")
    st.caption("Enter latitude and longitude for both points, then click Use Manual Coordinates.")

    default_start = st.session_state.start_location or [center_lat, center_lon]
    default_end = st.session_state.end_location or [center_lat, center_lon]

    start_col1, start_col2 = st.columns(2)
    with start_col1:
        manual_start_lat = st.number_input(
            "Starting Point Latitude",
            value=float(default_start[0]),
            format="%.6f",
            key="manual_start_lat"
        )
    with start_col2:
        manual_start_lon = st.number_input(
            "Starting Point Longitude",
            value=float(default_start[1]),
            format="%.6f",
            key="manual_start_lon"
        )

    end_col1, end_col2 = st.columns(2)
    with end_col1:
        manual_end_lat = st.number_input(
            "Destination Latitude",
            value=float(default_end[0]),
            format="%.6f",
            key="manual_end_lat"
        )
    with end_col2:
        manual_end_lon = st.number_input(
            "Destination Longitude",
            value=float(default_end[1]),
            format="%.6f",
            key="manual_end_lon"
        )

    if st.button("Use Manual Coordinates"):
        st.session_state.start_location = [manual_start_lat, manual_start_lon]
        st.session_state.end_location = [manual_end_lat, manual_end_lon]
        st.success("Manual coordinates applied.")
        st.rerun()

    if st.button("Calculate Real Road Route"):

        start_point = st.session_state.start_location
        end_point = st.session_state.end_location

        if start_point is None or end_point is None:
            st.warning("Please select both locations on the map.")

        else:
            start_lat, start_lon = start_point
            end_lat, end_lon = end_point

            st.write("Reports sent to routing:", len(city_reports))

            result = calculate_real_route(
                graph,
                start_lat,
                start_lon,
                end_lat,
                end_lon,
                reports=city_reports
            )

            if result["status"] == "Route Found":
                st.session_state.real_route_result = {
                    **result,
                    "city": selected_city
                }
                st.success("Route calculated successfully!")
            else:
                st.error(result["status"])


    saved_result = st.session_state.get("real_route_result")

    if saved_result is not None:

        graph = st.session_state.get("route_graph")
    
        st.metric(
            "Route Distance",
            f"{saved_result['distance_m']:.2f} metres"
        )
        route_map = folium.Map(
                location=saved_result["coordinates"][0],
                zoom_start=14,
                tiles="OpenStreetMap"
            )

        alternative_routes = saved_result.get(
                "alternative_routes", []
            )

        if alternative_routes:

                best_route_index = min(
                    range(len(alternative_routes)),
                    key=lambda i: alternative_routes[i]["recommendation_score"]
                )

                route_colors = ["blue", "orange", "purple"]

                for index, route_data in enumerate(alternative_routes):

                    is_recommended = index == best_route_index

                    folium.PolyLine(
                        route_data["coordinates"],
                        color="green" if is_recommended else route_colors[index % len(route_colors)],
                        weight=8 if is_recommended else 5,
                        opacity=1.0 if is_recommended else 0.65,
                        tooltip=(
                            "Recommended Route"
                            if is_recommended
                            else f"Alternative Route {index + 1}"
                        )
                    ).add_to(route_map)


        

        # Draw each real road segment using its risk level
        risk_colors = {
            "Low": "green",
            "Medium": "blue",
            "High": "orange",
            "Critical": "red"
        }

        for u, v in zip(
            saved_result["route"][:-1],
            saved_result["route"][1:]
        ):

            edge_options = graph.get_edge_data(u, v)

            if not edge_options:
                continue

            # Select the parallel edge with lowest routing cost
            edge_data = min(
                edge_options.values(),
                key=lambda edge: edge.get(
                    "risk_cost",
                    edge.get("length", 0)
                )
            )

            geometry = edge_data.get("geometry")

            if geometry is not None:
                segment_coordinates = [
                    (lat, lon)
                    for lon, lat in geometry.coords
                ]
            else:
                segment_coordinates = [
                    (
                        graph.nodes[u]["y"],
                        graph.nodes[u]["x"]
                    ),
                    (
                        graph.nodes[v]["y"],
                        graph.nodes[v]["x"]
                    )
                ]

            risk_level = edge_data.get("risk_level", "Low")

            folium.PolyLine(
                segment_coordinates,
                color=risk_colors.get(risk_level, "gray"),
                weight=6,
                opacity=0.9,
                tooltip=f"{risk_level} Risk"
            ).add_to(route_map)

        # Starting point marker
        folium.Marker(
            saved_result["snapped_start"],
            tooltip="Start - Nearest Road",
            popup="Starting point snapped to road network",
            icon=folium.Icon(color="green")
        ).add_to(route_map)

        # Destination marker
        folium.Marker(
            saved_result["snapped_destination"],
            tooltip="Destination - Nearest Road",
            popup="Destination snapped to road network",
            icon=folium.Icon(color="red")
        ).add_to(route_map)


        # Risk Visualization Legend
        st.markdown("### Road Risk Legend")

        legend1, legend2, legend3, legend4 = st.columns(4)

        legend1.markdown("🟢 **Low Risk**")
        legend2.markdown("🔵 **Medium Risk**")
        legend3.markdown("🟠 **High Risk**")
        legend4.markdown("🔴 **Critical Risk**")


        st.subheader("Real Road Route Map")

        st_folium(
            route_map,
            width=1000,
            height=550,
            key="real_prayagraj_route"
        )

        st.caption(
    "Risk colours show the severity of road segments "
    "on the recommended route. Alternative routes are "
    "shown in separate colours."
)

        # Alternative Route Comparison
        st.divider()
        st.subheader("Alternative Route Comparison")

        alternative_routes = saved_result.get(
            "alternative_routes", []
        )

        if alternative_routes:

            route_comparison = []

            for index, route_data in enumerate(
                alternative_routes,
                start=1
            ):

                hazard_data = route_data.get(
                    "hazard_analysis", {}
                )

                route_comparison.append({
                    "Route": f"Route {index}",
                    "Distance (m)": route_data["distance_m"],
                    "Risk Cost": route_data["risk_cost"],
                    "Recommendation Score": route_data["recommendation_score"],
                    "Hazard Exposure (%)": hazard_data.get(
                        "exposure_percentage", 0
                    ),
                    "Affected Segments": (
                        f"{hazard_data.get('affected_segments', 0)} / "
                        f"{hazard_data.get('total_segments', 0)}"
                    ),
                    "Highest Severity": hazard_data.get(
                        "highest_severity", "Unknown"
                    )
                })

            comparison_df = pd.DataFrame(route_comparison)

            st.dataframe(
                comparison_df,
                use_container_width=True,
                hide_index=True
            )


            # Best overall route based on multi-factor score
            best_route = min(
                alternative_routes,
                key=lambda item: item["recommendation_score"]
            )

            st.divider()
            st.subheader("Recommended Route")

            best_route_index = alternative_routes.index(
                best_route
            ) + 1

            st.success(
                f"Route {best_route_index} is the best overall "
                "route based on multi-factor analysis."
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Recommended Distance",
                f"{best_route['distance_m']:.2f} m"
            )

            col2.metric(
                "Risk-Weighted Cost",
                f"{best_route['risk_cost']:.2f}"
            )

            col3.metric(
                "Recommendation Score",
                f"{best_route['recommendation_score']:.2f} / 100"
            )

            st.markdown("### Recommendation Breakdown")

            score_col1, score_col2, score_col3 = st.columns(3)

            score_col1.metric(
                "Distance Score (15%)",
                best_route["distance_score"]
            )

            score_col2.metric(
                "Risk Score (25%)",
                best_route["risk_score"]
            )

            score_col3.metric(
                "Exposure Score (60%)",
                best_route["exposure_score"]
            )

    
            # Explainable route recommendation
            distance_contribution = (
                best_route["distance_score"] * 0.30
            )

            risk_contribution = (
                best_route["risk_score"] * 0.40
            )

            exposure_contribution = (
                best_route["exposure_score"] * 0.30
            )

            st.markdown("### Why This Route Was Recommended?")

            st.success(
                f"Route {best_route_index} received the lowest "
                f"overall score of "
                f"{best_route['recommendation_score']:.2f}."
            )

            st.write(
                f"- **Distance:** Score of "
                f"{best_route['distance_score']:.2f}, "
                f"contributing {distance_contribution:.2f} points."
            )

            st.write(
                f"- **Road Risk:** Score of "
                f"{best_route['risk_score']:.2f}, "
                f"contributing {risk_contribution:.2f} points."
            )

            st.write(
                f"- **Hazard Exposure:** Score of "
                f"{best_route['exposure_score']:.2f}, "
                f"contributing {exposure_contribution:.2f} points."
            )

            st.caption(
                "The recommendation uses relative scores among "
                "available routes. Lower combined scores are preferred. "
                "This is a prototype ranking, not a guarantee of safety."
            )



            # Show hazard analysis for the recommended primary route.
            hazard_data = saved_result.get("hazard_analysis") or {}

            col3, col4 = st.columns(2)

            col3.metric(
                "Nearby Hazard Reports",
                hazard_data.get("nearby_reports", 0)
            )

            col4.metric(
                "Highest Severity",
                hazard_data.get("highest_severity", "Unknown")
            )

            st.caption(
                "Exposure is estimated using a 600-metre "
                "proximity-based heuristic."
            )

            with st.expander("Debug: Distance from each hazard to recommended route"):
                diagnostic_rows = saved_result.get("hazard_diagnostics", [])
                if diagnostic_rows:
                    diagnostic_df = pd.DataFrame(diagnostic_rows)
                    st.dataframe(
                        diagnostic_df,
                        use_container_width=True,
                        hide_index=True
                    )
                    st.caption(
                        "Approximate distance is calculated from sampled points "
                        "along the recommended road geometry. Within 300 m should "
                        "be True for a report counted as nearby."
                    )
                else:
                    st.info("No geocoded hazard reports were available for this route.")

            exposure = hazard_data.get("exposure_percentage", 0)

            if exposure <= 10:
                st.success(
                    "LOW EXPOSURE — Limited nearby hazard impact."
                )

            elif exposure <= 30:
                st.warning(
                    "MODERATE EXPOSURE — Some road segments "
                    "are near hazards."
                )

            else:
                st.error(
                    "HIGH EXPOSURE — Many road segments "
                    "are near reported hazards."
                )

        else:
            st.info("Hazard analysis is not available.")
