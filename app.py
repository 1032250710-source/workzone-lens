
import streamlit as st
import requests
import pandas as pd
import folium
from streamlit_folium import st_folium

# Page configuration
st.set_page_config(
    page_title="WorkZone Lens",
    page_icon="🏗️",
    layout="wide"
)

# Backend URL
import os

# Prefer an explicitly configured environment variable. Fall back to
# Streamlit secrets, then to the deployed FastAPI service.
API_URL = os.getenv("API_URL", "").strip()

if not API_URL:
    try:
        API_URL = str(st.secrets.get("API_URL", "")).strip()
    except Exception:
        API_URL = ""

if not API_URL:
    API_URL = "https://workzone-lens.onrender.com"

API_URL = API_URL.rstrip("/")

# Dashboard heading
st.title("🏗️ WorkZone Lens")
st.subheader("Smart Construction Impact Monitoring System")

st.write(
    "Monitor construction zones, discover nearby infrastructure "
    "and understand potential accessibility impacts."
)

# Check backend connection
try:
    response = requests.get(f"{API_URL}/health", timeout=10)
    if response.status_code == 200:
        st.success("Backend connected successfully!")
    else:
        st.error("Backend connection failed.")

except requests.exceptions.RequestException:
    st.error("Backend is not running. Start your FastAPI server first.")

# Retrieve construction zones
try:
    response = requests.get(
        f"{API_URL}/construction-zones",
        timeout=30
    )

    if response.status_code == 200:
        zones = response.json()["construction_zones"]

        st.header("Registered Construction Zones")

        if zones:
            df = pd.DataFrame(zones)
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No construction zones registered yet.")

except requests.exceptions.RequestException:
    st.error("Unable to retrieve construction zones.")

# Register a construction zone
with st.expander("➕ Register a Construction Zone"):
    with st.form("register_construction_zone_form"):
        new_zone_name = st.text_input("Construction Zone Name")
        new_latitude = st.number_input("Latitude", min_value=-90.0, max_value=90.0, value=19.0760, format="%.6f")
        new_longitude = st.number_input("Longitude", min_value=-180.0, max_value=180.0, value=72.8777, format="%.6f")
        new_construction_type = st.selectbox(
            "Construction Type",
            ["Road Work", "Footpath Repair", "Utility Work", "Building Construction", "Other"]
        )
        date_col1, date_col2 = st.columns(2)
        with date_col1:
            new_start_date = st.date_input("Start Date")
        with date_col2:
            new_completion_date = st.date_input("Expected Completion Date")
        new_radius = st.number_input(
            "Potential Impact Radius (km)",
            min_value=0.1,
            max_value=10.0,
            value=0.5,
            step=0.1
        )
        register_zone = st.form_submit_button("Register Construction Zone")

        if register_zone:
            if not new_zone_name.strip():
                st.error("Please enter a construction zone name.")
            elif new_completion_date < new_start_date:
                st.error("Expected completion date cannot be before the start date.")
            else:
                try:
                    create_response = requests.post(
                        f"{API_URL}/construction-zones",
                        json={
                            "zone_name": new_zone_name.strip(),
                            "latitude": new_latitude,
                            "longitude": new_longitude,
                            "construction_type": new_construction_type,
                            "start_date": new_start_date.isoformat(),
                            "expected_completion_date": new_completion_date.isoformat(),
                            "impact_radius_km": new_radius
                        },
                        timeout=30
                    )
                    if create_response.status_code in (200, 201):
                        st.success("Construction zone registered successfully.")
                        st.rerun()
                    else:
                        st.error(f"Registration failed ({create_response.status_code}): {create_response.text}")
                except requests.exceptions.RequestException as error:
                    st.error(f"Could not register the construction zone: {error}")

# Construction Zone Selection
st.divider()
st.header("Construction Impact Analysis")

if 'zones' in locals() and zones:

    zone_options = {
        f"{zone['zone_name']} (ID: {zone['id']})": zone
        for zone in zones
    }

    selected_zone_name = st.selectbox(
        "Select a Construction Zone",
        list(zone_options.keys())
    )

    selected_zone = zone_options[selected_zone_name]
    zone_id = selected_zone["id"]

    # Get impact analysis
    try:
        impact_response = requests.get(
            f"{API_URL}/construction-zones/{zone_id}/impact-analysis",
            params={"radius_km": 1.0},
            timeout=45
        )

        if impact_response.status_code == 200:

            impact_data = impact_response.json()["impact_analysis"]

            score = impact_data["overall_impact_score"]
            level = impact_data["overall_impact_level"]

            col1, col2 = st.columns(2)

            with col1:
                st.metric("Overall Impact Score", f"{score}/100")

            with col2:
                st.metric("Impact Level", level)

            st.subheader("Nearby Infrastructure Impact")

            facility_impacts = impact_data["facility_impacts"]

            if facility_impacts:
                impact_df = pd.DataFrame(facility_impacts)
                st.dataframe(impact_df, use_container_width=True)
            else:
                st.info("No nearby infrastructure found.")

        else:
            st.error(
                f"Unable to retrieve impact analysis. "
                f"Status Code: {impact_response.status_code}"
            )
            st.write("API Response:", impact_response.text)

    except requests.exceptions.RequestException:
        st.error("Could not connect to the impact analysis API.")

else:
    st.info("Please register a construction zone first.")
    # Interactive Geospatial Map


# Pedestrian Network Analysis

st.divider()
st.header("🚶 Pedestrian Network Analysis")

if 'zones' in locals() and zones:

    try:
        pedestrian_response = requests.get(
            f"{API_URL}/construction-zones/{zone_id}/pedestrian-analysis",
            params={"radius_km": 1.0},
            timeout=120
        )

        if pedestrian_response.status_code == 200:

            pedestrian_data = pedestrian_response.json()[
                "pedestrian_analysis"
            ]

            if pedestrian_data.get("status") == "success":

                st.success("Pedestrian network analysis completed!")

                st.metric(
                    "Mapped Pedestrian Segments",
                    pedestrian_data.get(
                        "total_pedestrian_segments", 0
                    )
                )

                accessibility = pedestrian_data.get(
                    "accessibility_data", {}
                )

                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric(
                        "Footway Segments",
                        accessibility.get("footway_count", 0)
                    )

                with col2:
                    st.metric(
                        "Crossing Segments",
                        accessibility.get("crossing_count", 0)
                    )

                with col3:
                    st.metric(
                        "Steps Segments",
                        accessibility.get("steps_count", 0)
                    )

                with col4:
                    st.metric(
                        "Mapped Ramp Segments",
                        accessibility.get("ramp_count", 0)
                    )

                st.caption(
                    "Counts represent mapped pedestrian-network "
                    "features returned by OpenStreetMap. They do not "
                    "confirm route accessibility or construction blockage."
                )

            else:
                st.warning(
                    pedestrian_data.get(
                        "message",
                        "Pedestrian network data is unavailable."
                    )
                )

        else:
            st.error(
                f"Pedestrian analysis failed: "
                f"{pedestrian_response.status_code}"
            )

    except requests.exceptions.RequestException as e:
        st.error(f"Unable to retrieve pedestrian analysis: {e}")

else:
    st.info("Register a construction zone to analyse its pedestrian network.")

# Interactive Geospatial Map

st.divider()
st.header("🗺️ Interactive Construction & Pedestrian Map")

if 'zones' in locals() and zones:

    try:
        # Fetch each external data source independently. A failed
        # Overpass request must not prevent the base construction map
        # from being displayed.
        nearby_places = []
        nearby_error = None

        try:
            nearby_response = requests.get(
                f"{API_URL}/construction-zones/{zone_id}/nearby-infrastructure",
                params={"radius_km": 1.0},
                timeout=45
            )
            if nearby_response.status_code == 200:
                nearby_places = nearby_response.json().get(
                    "nearby_infrastructure", []
                )
            else:
                nearby_error = (
                    f"Nearby infrastructure service returned "
                    f"{nearby_response.status_code}: "
                    f"{nearby_response.text[:300]}"
                )
        except requests.exceptions.RequestException as error:
            nearby_error = str(error)

        pedestrian_data = {}
        pedestrian_error = None

        try:
            pedestrian_response = requests.get(
                f"{API_URL}/construction-zones/{zone_id}/pedestrian-analysis",
                params={"radius_km": 1.0},
                timeout=45
            )
            if pedestrian_response.status_code == 200:
                pedestrian_data = pedestrian_response.json().get(
                    "pedestrian_analysis", {}
                )
                if pedestrian_data.get("status") != "success":
                    pedestrian_error = pedestrian_data.get(
                        "message", "Pedestrian network data is unavailable."
                    )
            else:
                pedestrian_error = (
                    f"Pedestrian analysis service returned "
                    f"{pedestrian_response.status_code}: "
                    f"{pedestrian_response.text[:300]}"
                )
        except requests.exceptions.RequestException as error:
            pedestrian_error = str(error)

        if nearby_error:
            st.warning(
                "The construction map will still be shown, but nearby "
                f"facility markers are unavailable: {nearby_error}"
            )

        if pedestrian_error:
            st.warning(
                "The construction map will still be shown, but mapped "
                f"pedestrian paths/crossings are unavailable: {pedestrian_error}"
            )

        # Create map
        map_center = [
            selected_zone["latitude"],
            selected_zone["longitude"]
        ]

        construction_map = folium.Map(
            location=map_center,
            zoom_start=15,
            control_scale=True
        )

        # Construction zone
        folium.Marker(
            location=map_center,
            popup=selected_zone["zone_name"],
            tooltip="Construction Zone",
            icon=folium.Icon(
                color="red",
                icon="wrench",
                prefix="fa"
            )
        ).add_to(construction_map)

        # Potential impact radius
        impact_radius = float(
            selected_zone.get("impact_radius_km") or 0.5
        )

        folium.Circle(
            location=map_center,
            radius=impact_radius * 1000,
            color="red",
            fill=True,
            fill_opacity=0.12,
            tooltip="Potential Construction Impact Radius"
        ).add_to(construction_map)

        # Nearby facilities layer
        facility_layer = folium.FeatureGroup(
            name="Nearby Essential Facilities"
        )

        for place in nearby_places:

            try:
                lat = float(place["latitude"])
                lon = float(place["longitude"])
            except (KeyError, TypeError, ValueError):
                continue

            category = str(place.get("category", "Other"))
            name = place.get("name", "Unknown Facility")

            if category == "Healthcare":
                marker_color = "green"
            elif category == "Education":
                marker_color = "orange"
            elif category in ["Public Transport", "Bus Stop"]:
                marker_color = "blue"
            else:
                marker_color = "purple"

            folium.Marker(
                location=[lat, lon],
                popup=f"{name}<br>Category: {category}",
                tooltip=name,
                icon=folium.Icon(
                    color=marker_color,
                    icon="info-sign"
                )
            ).add_to(facility_layer)

        facility_layer.add_to(construction_map)

        # Pedestrian paths layer
        pedestrian_layer = folium.FeatureGroup(
            name="Mapped Pedestrian Network"
        )

        segments = pedestrian_data.get(
            "pedestrian_segments", []
        )

        for segment in segments[:500]:

            coordinates = segment.get("coordinates", [])

            if len(coordinates) < 2:
                continue

            path_type = segment.get("path_type", "path")

            if path_type == "steps":
                line_color = "orange"
            elif path_type == "footway":
                line_color = "blue"
            else:
                line_color = "green"

            folium.PolyLine(
                locations=coordinates,
                color=line_color,
                weight=3,
                opacity=0.8,
                tooltip=f"Pedestrian path: {path_type}",
                popup=(
                    f"Type: {path_type}<br>"
                    f"Length: {segment.get('length_m', 'N/A')} m<br>"
                    f"Surface: {segment.get('surface', 'Unknown')}<br>"
                    f"Wheelchair data: {segment.get('wheelchair', 'Unknown')}"
                )
            ).add_to(pedestrian_layer)

        pedestrian_layer.add_to(construction_map)

        # Pedestrian crossings layer
        crossing_layer = folium.FeatureGroup(
            name="Mapped Pedestrian Crossings"
        )

        crossings = pedestrian_data.get(
            "crossing_points", []
        )

        for crossing in crossings[:300]:

            folium.CircleMarker(
                location=[
                    crossing["latitude"],
                    crossing["longitude"]
                ],
                radius=5,
                color="purple",
                fill=True,
                fill_opacity=0.9,
                tooltip="Mapped Pedestrian Crossing"
            ).add_to(crossing_layer)

        crossing_layer.add_to(construction_map)

        # Layer selector
        folium.LayerControl().add_to(construction_map)

        # Display map
        st_folium(
            construction_map,
            width=None,
            height=600,
            key="complete_workzone_map"
        )

        st.subheader("Map Information")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Nearby Facilities",
                len(nearby_places)
            )

        with col2:
            st.metric(
                "Mapped Pedestrian Segments",
                pedestrian_data.get(
                    "total_pedestrian_segments", 0
                )
            )

        with col3:
            st.metric(
                "Mapped Crossings",
                len(crossings)
            )

        st.caption(
            "Blue lines represent mapped footways, orange lines "
            "represent mapped steps, green lines represent other "
            "mapped walking-network segments, and purple markers "
            "represent mapped crossings. These do not indicate "
            "verified construction blockages or accessible routes."
        )

        if pedestrian_data.get("segments_truncated"):
            st.info("Only the first 500 pedestrian segments are displayed.")

    except Exception as e:
        st.error(f"Map loading error: {e}")

else:
    st.info("Register a construction zone to view the map.")

# Essential Service Monitor and Preventive Recommendations

st.divider()
st.header("🏥 Essential-Service Accessibility Monitor")

current_impact = locals().get("impact_data", {})
current_pedestrian = locals().get("pedestrian_data", {})

facility_impacts = current_impact.get("facility_impacts", [])
healthcare = []
education = []
transport = []

if facility_impacts:

    healthcare = [
        p for p in facility_impacts
        if p.get("category") == "Healthcare"
    ]

    education = [
        p for p in facility_impacts
        if p.get("category") == "Education"
    ]

    transport = [
        p for p in facility_impacts
        if p.get("category") in ["Public Transport", "Bus Stop"]
    ]

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Healthcare Facilities", len(healthcare))

    with col2:
        st.metric("Educational Facilities", len(education))

    with col3:
        st.metric("Transport Facilities", len(transport))

    st.subheader("Facility Impact Details")

    monitor_df = pd.DataFrame(facility_impacts)

    st.dataframe(
        monitor_df,
        use_container_width=True
    )

else:
    st.info("No facility impact data is currently available.")

# Preventive Recommendations

st.divider()
st.header("💡 Preventive Construction Recommendations")

recommendations = []

if healthcare:
    recommendations.append(
        "Prioritise uninterrupted pedestrian access to nearby "
        "hospitals and healthcare facilities."
    )

if education:
    recommendations.append(
        "Provide clearly marked pedestrian diversions near "
        "schools and educational institutions."
    )

if transport:
    recommendations.append(
        "Maintain safe pedestrian connections to nearby bus stops "
        "and public transport facilities."
    )

accessibility = current_pedestrian.get(
    "accessibility_data", {}
)

if accessibility.get("steps_count", 0) > 0:
    recommendations.append(
        "Review mapped stair segments and investigate suitable "
        "step-free alternatives before approving pedestrian diversions."
    )

if accessibility.get("crossing_count", 0) == 0:
    recommendations.append(
        "Verify pedestrian crossing availability through a site "
        "inspection before finalising temporary walking routes."
    )

if accessibility.get("footway_count", 0) > 0:
    recommendations.append(
        "Inspect nearby footways and keep temporary pedestrian "
        "paths clear of construction materials and obstructions."
    )

if not recommendations:
    recommendations.append(
        "Conduct a pedestrian accessibility survey before "
        "construction begins and plan suitable temporary routes."
    )

for index, recommendation in enumerate(recommendations, 1):
    st.markdown(f"**{index}.** {recommendation}")

st.caption(
    "Recommendations are generated using available facility and "
    "OpenStreetMap data. On-site verification is required before "
    "implementing construction diversions."
)

# Citizen Footpath Reporting Dashboard

st.divider()
st.header("📸 Citizen Footpath Reporting")

st.write(
    "Citizens can report blocked footpaths, unsafe crossings "
    "and other pedestrian accessibility problems."
)

if 'zones' in locals() and zones:

    zone_options = {
        f"{zone['zone_name']} (ID: {zone['id']})": zone
        for zone in zones
    }

    selected_report_zone = st.selectbox(
        "Select Construction Zone",
        list(zone_options.keys()),
        key="citizen_report_zone"
    )

    report_zone = zone_options[selected_report_zone]

    with st.form("citizen_reporting_form"):

        issue_type = st.selectbox(
            "Issue Type",
            [
                "Blocked Footpath",
                "Unsafe Pedestrian Crossing",
                "Missing Accessibility Ramp",
                "Obstructed Pedestrian Path",
                "Other"
            ]
        )

        description = st.text_area(
            "Issue Description",
            placeholder="Describe the problem..."
        )

        col1, col2 = st.columns(2)

        with col1:
            latitude = st.number_input(
                "Latitude",
                value=float(report_zone["latitude"]),
                format="%.6f"
            )

        with col2:
            longitude = st.number_input(
                "Longitude",
                value=float(report_zone["longitude"]),
                format="%.6f"
            )

        photo = st.file_uploader(
            "Upload Issue Photograph",
            type=["jpg", "jpeg", "png", "webp"]
        )

        submitted = st.form_submit_button(
            "Submit Citizen Report"
        )

        if submitted:

            if photo is None:
                st.error("Please upload a photograph.")

            else:
                try:
                    response = requests.post(
                        f"{API_URL}/citizen-reports",
                        data={
                            "zone_id": report_zone["id"],
                            "issue_type": issue_type,
                            "description": description,
                            "latitude": latitude,
                            "longitude": longitude
                        },
                        files={
                            "photo": (
                                photo.name,
                                photo.getvalue(),
                                photo.type
                            )
                        },
                        timeout=60
                    )

                    if response.status_code == 200:
                        st.success(
                            "Citizen report submitted successfully!"
                        )
                        st.json(response.json())

                    else:
                        st.error(
                            f"Report submission failed: {response.text}"
                        )

                except requests.exceptions.RequestException as e:
                    st.error(f"Backend connection error: {e}")

    # Retrieve previously submitted reports
    st.subheader("📋 Submitted Citizen Reports")

    try:
        reports_response = requests.get(
            f"{API_URL}/citizen-reports",
            params={"zone_id": report_zone["id"]},
            timeout=30
        )

        if reports_response.status_code == 200:

            reports = reports_response.json().get("reports", [])

            if reports:

                st.dataframe(
                    pd.DataFrame(reports),
                    use_container_width=True
                )

                for report in reports:

                    st.markdown(
                        f"**Report #{report['id']} — "
                        f"{report['issue_type']}**"
                    )

                    st.write(
                        report.get("description") or "No description"
                    )

                    st.write(
                        f"Location: {report['latitude']}, "
                        f"{report['longitude']}"
                    )

                    photo_url = report.get("photo_url")

                    if photo_url:
                        image_response = requests.get(
                            f"{API_URL}{photo_url}",
                            timeout=20
                        )

                        if image_response.status_code == 200:
                            st.image(
                                image_response.content,
                                width=250
                            )

                    st.divider()

            else:
                st.info("No reports submitted for this construction zone yet.")

        else:
            st.error("Unable to retrieve citizen reports.")

    except requests.exceptions.RequestException as e:
        st.error(f"Could not retrieve reports: {e}")

else:
    st.info("Register a construction zone to use citizen reporting.")

# Pedestrian Disruption Score

st.divider()
st.header("📊 Pedestrian Disruption Score")

if 'zones' in locals() and zones:

    try:
        score_response = requests.get(
            f"{API_URL}/construction-zones/{zone_id}/pedestrian-analysis",
            params={"radius_km": 1.0},
            timeout=120
        )

        if score_response.status_code == 200:

            score_data = score_response.json().get(
                "pedestrian_analysis", {}
            )

            score = score_data.get(
                "pedestrian_disruption_score"
            )

            level = score_data.get(
                "pedestrian_disruption_level",
                "Insufficient data"
            )

            if score is not None:

                col1, col2 = st.columns(2)

                with col1:
                    st.metric(
                        "Pedestrian Disruption Score",
                        f"{score}/100"
                    )

                with col2:
                    st.metric(
                        "Potential Impact Level",
                        level
                    )

                st.progress(int(score))

                st.subheader("Score Breakdown")

                components = score_data.get(
                    "score_components", {}
                )

                if components:
                    component_df = pd.DataFrame(
                        list(components.items()),
                        columns=["Assessment Factor", "Score"]
                    )

                    st.dataframe(
                        component_df,
                        use_container_width=True
                    )

            else:
                st.warning(
                    "Insufficient pedestrian-network data "
                    "to calculate the preliminary score."
                )

            st.caption(
                "This is a preliminary network-exposure estimate "
                "based on available OpenStreetMap features. It is "
                "not a verified measure of construction blockage "
                "or pedestrian safety."
            )

        else:
            st.error(
                f"Unable to calculate score: "
                f"{score_response.status_code}"
            )

    except requests.exceptions.RequestException as e:
        st.error(f"Score calculation error: {e}")

