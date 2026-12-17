# AEGIS-X
### Evidence-Aware Disaster Intelligence & Adaptive Routing Network

AEGIS-X is a prototype disaster-intelligence and decision-support platform designed to collect community hazard reports, group related reports into incident clusters, assess the strength of available evidence, support human verification, and compare road routes using proximity-based hazard-risk estimates.

The current prototype focuses on urban hazards such as flooding and road blockages. It combines a Streamlit dashboard, a local SQLite database, OpenStreetMap road-network data, geospatial analysis, explainable heuristic scoring, and human-in-the-loop verification.

> **Important:** AEGIS-X is an experimental prototype, not a certified emergency-response system. Its confidence and risk scores are heuristic indicators, not statistically calibrated probabilities or guarantees of safety. Routes must not be treated as confirmed safe or used as a substitute for official emergency guidance.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Project Goals](#project-goals)
- [Key Features](#key-features)
- [How AEGIS-X Works](#how-aegis-x-works)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Installation and Setup](#installation-and-setup)
- [Running the Application](#running-the-application)
- [Using the Dashboard](#using-the-dashboard)
- [Core Modules and Methodology](#core-modules-and-methodology)
- [Database Design](#database-design)
- [Testing and Demonstration](#testing-and-demonstration)
- [Current Limitations](#current-limitations)
- [Future Improvements](#future-improvements)
- [Contributing](#contributing)
- [Disclaimer](#disclaimer)
---

## Project Overview

During an urban emergency, useful information may arrive from multiple people and locations. Reports can be incomplete, duplicated, outdated, inaccurate, or contradictory. At the same time, the shortest road route may pass near a reported hazard.

AEGIS-X aims to bring these tasks into one workflow:

1. Collect hazard reports with location, severity, description, and timestamp.
2. Identify potentially related reports using hazard type, geographic distance, and time.
3. calculate an explainable evidence-strength score for each report.
4. Prioritize reports for human verification.
5. Use eligible reports to estimate road-segment risk on an OpenStreetMap road network.
6. Generate and compare alternative routes using distance and estimated risk.
7. Present the results through an interactive dashboard and map.

The system is designed as a decision-support prototype with human review, rather than an automated authority that confirms incidents or guarantees safe travel.

## Problem Statement

Disaster-related information is often fragmented across individual reports. Decision-makers may have difficulty identifying repeated reports about the same event, judging how much supporting evidence exists, and understanding how reported hazards could affect road travel.

A useful prototype should therefore support:

- Centralized collection of geolocated reports.
- Detection of potentially related reports.
- Transparent evidence scoring instead of unexplained labels.
- Human verification and review history.
- Risk-aware route comparison based on available reports.
- Clear presentation of uncertainty and limitations.

## Project Goals

- Build a working, modular disaster-intelligence prototype.
- Support structured hazard reporting and persistent storage.
- Group nearby reports of the same hazard type within a configurable time window.
- Calculate explainable evidence-strength scores.
- Provide a human verification workflow.
- Use real road-network geometry from OpenStreetMap.
- Compare multiple candidate routes using distance and heuristic hazard costs.
- Keep the implementation understandable, testable, and extensible.

## Key Features

### 1. Hazard Reporting

Users can submit a report containing:

- Reporter name
- Hazard type
- Location name
- Latitude and longitude
- Severity level
- Description
- Submission timestamp

Reports are stored in a local SQLite database and assigned an initial `Pending` status.

### 2. Live Hazard Map

The map displays geolocated reports using severity-based marker colours:

| Severity | Map colour |
|---|---|
| Low | Green |
| Medium | Blue |
| High | Orange |
| Critical | Red |

Selecting a marker provides report information such as hazard type, location, severity, and status.

### 3. Incident Clustering

The clustering module groups potentially related reports when they satisfy the configured conditions:

- Same hazard type.
- Valid geographic coordinates.
- Within the selected distance radius.
- Within the selected time window, when both timestamps are available.

The default prototype settings are:

- Geographic radius: 500 metres.
- Time window: 6 hours.

Each cluster can show:

- Number of reports.
- Hazard type.
- Highest reported severity.
- Approximate geographic centre.
- Report IDs.
- Reported locations.
- Maximum distance from the calculated centre.

Clustering uses connected matching relationships. Therefore, two reports in the same cluster may be connected through an intermediate report even if they are not directly within the radius of each other.

A cluster indicates potentially related reports. It does **not** prove that all reports describe one confirmed incident.

### 4. Evidence Confidence Analysis

The evidence engine produces an explainable score from 0 to 100 using four components:

| Evidence component | Maximum points |
|---|---:|
| Corroboration by nearby reports | 40 |
| Location quality | 20 |
| Report freshness | 20 |
| Description quality | 20 |
| **Total** | **100** |

#### Corroboration

Other reports can contribute supporting evidence when they:

- Have a different report ID.
- Describe the same hazard type.
- Have valid coordinates within the configured geographic radius.
- Have timestamps within the configured time window.

The prototype awards:
- 0 points when no corroborating report is found.
- 20 points for one corroborating report.
- 40 points for two or more corroborating reports.

#### Location quality

A report with valid latitude and longitude receives the location component points.

#### Freshness

The score decreases as a report becomes older:

| Report age | Freshness points |
|---|---:|
| Up to 30 minutes | 20 |
| Up to 2 hours | 16 |
| Up to 6 hours | 12 |
| Up to 24 hours | 6 |
| Older than 24 hours or unknown | 0 |

#### Description quality

Description points are based on the amount of text supplied:

| Description length | Points |
|---|---:|
| 100 or more characters | 20 |
| 40–99 characters | 15 |
| 1–39 characters | 8 |
| Empty | 0 |

The dashboard also displays the component-level breakdown for an individual report.

**Interpretation:** This score is a heuristic measure of available evidence strength. It is not a probability that a report is true, a machine-learning prediction, or a guarantee of authenticity.

### 5. Human Verification Queue

The verification workflow supports human review of reports.

Available statuses:

- `Pending`
- `Verified`
- `Rejected`

The queue uses severity and evidence score to suggest a review priority:

- **Urgent:** Critical reports, or high-severity reports with weak evidence.
- **Needs Verification:** Evidence score below 50.
- **Review Recommended:** High severity or evidence score below 75.
- **Normal:** Other reports.

A reviewer can select a report and record:

- Decision/status.
- Reviewer name or role.
- Verification remarks.
- Verification timestamp.

Verified and rejected decisions require remarks in the application workflow. Review metadata is persisted in SQLite.

Priority labels are advisory. A human reviewer must examine available evidence before changing a report's status.

### 6. Real Road Network

AEGIS-X uses OpenStreetMap road-network data through OSMnx.

The prototype supports selecting a city and downloading/caching its drivable road graph. The graph is stored locally in GraphML format for reuse.

Configured city options include:

- Prayagraj
- Delhi
- Mumbai
- Vijayawada
- Varanasi
- Lucknow

The first download for a city may take time and requires an internet connection. Later runs can load the cached graph.

### 7. Risk-Aware Route Planner

The route planner allows the user to:

- Select a city.
- Choose start and destination points on a map.
- Enter coordinates manually.
- Snap the selected points to nearby road-network nodes.
- Generate alternative road paths.
- Compare route distance, estimated risk cost, and hazard exposure.
- View route alternatives and severity-coloured road segments on a map.

#### Hazard proximity model

The prototype checks report proximity to sampled points along road-edge geometry. It uses a configurable proximity radius (currently 600 metres in the Phase 5 routing engine).

Severity multipliers used by the current routing prototype:

| Severity | Risk multiplier |
|---|---:|
| Low | 1x |
| Medium | 4x |
| High | 15x |
| Critical | 100x |

The edge risk cost is calculated using:

`risk_cost = edge_length × severity_multiplier`

When multiple hazards affect an edge, the highest applicable severity multiplier is used.

This is a proximity-based heuristic. It does not establish that a road is physically blocked, flooded, passable, or safe.

#### Alternative route generation and ranking

The routing engine:

- Preserves directed road edges to respect one-way road direction.
- Generates candidate paths using NetworkX shortest-simple-path search with risk cost as the path weight.
- Evaluates candidate distance, risk cost, and hazard exposure.
- Prefers diverse candidate paths when selecting alternatives.
- Ranks routes using a weighted score.

Current ranking weights:

| Component | Weight |
|---|---:|
| Distance score | 15% |
| Risk-cost score | 25% |
| Hazard-burden score | 60% |

A lower recommendation score is preferred among the evaluated alternatives.

The displayed score is relative to the candidate routes being compared. It is not an absolute safety score.

### 8. System Validation Dashboard

The System Validation page provides a consolidated view of:

- Total reports.
- Verified, Pending, and Rejected report counts.
- Incident cluster count.
- Number of reports included in clusters.
- Evidence scores generated.
- Geocoded and invalid-coordinate report counts.
- Module readiness indicators.

This is a runtime checklist and data-quality overview, not a formal certification or proof of field reliability.

---

## How AEGIS-X Works

```text
Citizen / Test User
        |
        v
  Hazard Reporting
        |
        v
   SQLite Database
        |
        +----------------------+
        |                      |
        v                      v
 Incident Clustering    Evidence Confidence
        |                      |
        v                      v
 Related Report Groups  Evidence Breakdown
        |                      |
        +----------+-----------+
                   |
                   v
          Human Verification
                   |
          +--------+--------+
          |        |        |
          v        v        v
       Pending  Verified  Rejected
                   |
                   v
          Eligible Hazard Data
                   |
                   v
       OpenStreetMap Road Graph
                   |
                   v
         Risk-Aware Routing
                   |
                   v
      Alternative Route Comparison
                   |
                   v
          Streamlit Dashboard
```

For routing, the current application provides two report-selection policies:

- **Verified reports only:** Only reports marked Verified are used.
- **Verified + Pending (testing mode):** Verified and Pending reports are used for controlled prototype testing.

Rejected reports are excluded from routing in both policies.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Interactive web application and dashboard |
| SQLite | Local relational database |
| Pandas | Report tables and data handling |
| Folium | Interactive maps |
| streamlit-folium | Folium integration with Streamlit |
| OpenStreetMap | Geographic road-network data |
| OSMnx | Downloading and processing road networks |
| NetworkX | Graph representation and route algorithms |
| Shapely | Road-edge geometry operations |
| scikit-learn | Geospatial dependency used by the OSMnx environment |
| Git and GitHub | Version control and project collaboration |

---

## System Architecture

The project is organized into three main layers:

### Application layer

`app/main.py` contains the Streamlit user interface, navigation, forms, tables, maps, and module integration.

### Core logic layer

The `core/` directory contains reusable logic for:

- Duplicate and distance calculations.
- Incident clustering.
- Evidence scoring.
- Verification priority.
- Road-network loading.
- Hazard-aware routing.

### Data layer

The `database/` directory contains SQLite database operations and schema initialization. The local database file is generated at runtime.

---

## Project Structure

```text
AEGIS-X/
│
├── app/
│   └── main.py
│
├── core/
│   ├── duplicate_detector.py
│   ├── incident_clustering.py
│   ├── confidence_engine.py
│   ├── verification_engine.py
│   ├── road_network.py
│   └── routing_engine.py
│
├── database/
│   ├── database.py
│   └── aegis.db              # Generated locally; do not commit
│
├── data/
│   └── *.graphml             # Cached city road networks
│
├── assets/
│
├── tests/
│   ├── test_confidence.py
│   ├── test_road_network.py
│   └── test_routing.py
│
├── requirements.txt
├── .gitignore
└── README.md
```

The exact contents of folders may change as the project evolves. Generated database and road-network files should remain local unless there is a deliberate reason to distribute sample data.

---

## Installation and Setup

### Prerequisites

- Python 3.10 or a compatible version supported by the installed dependencies.
- Git.
- Visual Studio Code or another Python editor.
- Internet access for the first OpenStreetMap road-network download.

### 1. Clone the repository

```bash
git clone https://github.com/randhir0003/AEGIS--X.git
cd AEGIS--X
```

### 2. Create a virtual environment

On Windows CMD:

```cmd
python -m venv venv
venv\Scripts\activate
```

On macOS/Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If a dependency is missing, install the corresponding package and update `requirements.txt` so the environment can be reproduced.

### 4. Run the application

```bash
python -m streamlit run app/main.py
```

Streamlit will display a local URL in the terminal. Open that URL in a browser.

---

## Using the Dashboard

### Overview

View report totals, high-risk reports, verified reports, pending reports, and recent submissions.

### Live Map

View geolocated hazard reports with severity-based markers.

### Report Hazard

Submit a new report with hazard type, location, coordinates, severity, and description.

### Incidents

Review stored reports in tabular form.

### Incident Clusters

Adjust the geographic radius and time window, inspect clusters on the map, and expand cluster details.

### Evidence Analysis

Compare evidence scores and inspect the corroboration, location, freshness, and description components of an individual report.

### Verification Queue

Select a report, review its details, choose Pending/Verified/Rejected, provide reviewer information and remarks, and save the decision.

### Route Planner

Select a city, choose start and destination points, select the report inclusion policy, calculate routes, and compare alternatives.

### System Validation

Inspect module readiness, report status counts, cluster information, and coordinate data quality.

---

## Database Design

The primary table is `reports`.

| Field | Description |
|---|---|
| `id` | Unique report identifier |
| `reporter_name` | Name of the person submitting the report |
| `hazard_type` | Type of reported hazard |
| `location` | Human-readable location |
| `latitude` | Report latitude |
| `longitude` | Report longitude |
| `severity` | Low, Medium, High, or Critical |
| `description` | Report description |
| `status` | Pending, Verified, or Rejected |
| `created_at` | Report creation timestamp |
| `verification_notes` | Human review remarks |
| `verified_by` | Reviewer name or role |
| `verified_at` | Review timestamp |

The database initialization function creates the reports table and adds the verification metadata columns when they are missing from an existing database.

The local SQLite file is normally stored at:

`database/aegis.db`

Back up this file before performing manual database maintenance.

---

## Testing and Demonstration

The following checks have been performed during development of the prototype:

### Hazard reporting and map

- Submitted hazard reports through the Streamlit form.
- Confirmed reports were saved in SQLite.
- Confirmed geolocated reports appeared on the Live Map with severity markers.

### Road network and routing

- Downloaded and loaded real OpenStreetMap road networks for selected cities.
- Tested route calculation and alternative route comparison.
- Tested hazard proximity using a synthetic Critical Flood report.
- Compared a route near a hazard with a route outside the configured proximity radius.

### Incident clustering

- Submitted two nearby Flood reports.
- Confirmed they were grouped into one cluster.
- Checked report count, highest severity, approximate centre, and report IDs.
- Removed known dummy records from the local test database.

### Evidence analysis

- Confirmed that report-wise evidence scores were generated.
- Inspected corroboration, location, freshness, and description components.
- Confirmed nearby reports of the same hazard type could corroborate each other under the configured rules.

### Human verification

- Changed a report status through the Verification Queue.
- Saved reviewer remarks.
- Confirmed the status update persisted after the page refreshed.

### Final integration

- Added a System Validation dashboard.
- Added route report-selection policies:
  - Verified reports only.
  - Verified + Pending for testing.
- Excluded Rejected reports from routing.

**Testing note:** These are prototype development checks using the available local data and test scenarios. They do not establish production reliability, complete hazard avoidance, or real-world emergency safety.

---

## Current Limitations

AEGIS-X is an evolving prototype. Important limitations include:

1. **Heuristic confidence score:** Evidence scores are manually designed rules, not calibrated probabilities or a trained classifier.
2. **Report reliability:** Corroborating reports may be inaccurate, coordinated, duplicated, or based on the same original source.
3. **Approximate clustering:** Geographic and time thresholds can group unrelated reports or split reports about the same incident.
4. **Approximate hazard-to-road matching:** Sampled points and a fixed proximity radius do not establish whether a road is actually affected.
5. **No live sensor confirmation:** The current prototype does not independently validate hazards using official sensors, satellite feeds, or emergency-service systems.
6. **Route availability:** A mathematically lower-cost route may still be blocked, inaccessible, unsafe, or affected by an unreported hazard.
7. **Relative route ranking:** Recommendation scores compare the generated candidates; they are not absolute safety ratings.
8. **City boundary filtering:** The current city report filter uses the downloaded road graph's geographic bounding box, not an authoritative administrative boundary.
9. **Local database:** SQLite is suitable for the current prototype but is not designed as a multi-user production database.
10. **No certified dispatch integration:** The application does not dispatch emergency services or replace official emergency instructions.

---

## Future Improvements

Potential future development includes:

- Integration with trusted official disaster and weather data sources.
- Image-based report evidence and metadata checks.
- Better duplicate detection using text similarity and spatial-temporal methods.
- More robust geospatial distance-to-road calculations.
- Road closures and accessibility constraints from verified sources.
- Route-diversity and detour validation with dedicated test scenarios.
- Role-based authentication for reviewers and administrators.
- Full audit history for verification decisions.
- PostgreSQL/PostGIS for scalable geospatial storage.
- Automated unit, integration, and regression testing.
- Deployment with secure configuration and monitoring.
- Field evaluation with local stakeholders and emergency-management experts.

---

## Contributing

Contributions, suggestions, and issue reports are welcome.

A useful contribution workflow:

1. Fork the repository.
2. Create a feature branch.
3. Make a focused change.
4. Run relevant tests.
5. Submit a pull request describing the change and its validation.

Please avoid committing local databases, cached road-network files, virtual environments, secrets, or personal information.

---

## Disclaimer

AEGIS-X is a research and hackathon prototype intended for demonstration and experimentation. It is not an official disaster-warning platform, emergency dispatch system, or certified navigation service.

Do not rely on its scores or routes for life-critical decisions. Always follow official emergency instructions and verified local information.

---

