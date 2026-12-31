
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
API_URL = "http://127.0.0.1:8000"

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
            timeout=120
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

st.divider()
st.header("🗺️ Interactive Construction Impact Map")

if 'zones' in locals() and zones:

    try:
        nearby_response = requests.get(
            f"{API_URL}/construction-zones/{zone_id}/nearby-infrastructure",
            params={"radius_km": 1.0},
            timeout=120
        )

        if nearby_response.status_code == 200:

            nearby_places = nearby_response.json()["nearby_locations"]

            map_center = [
                selected_zone["latitude"],
                selected_zone["longitude"]
            ]

            construction_map = folium.Map(
                location=map_center,
                zoom_start=14
            )

            # Construction Zone Marker
            folium.Marker(
                location=map_center,
                popup=selected_zone["zone_name"],
                tooltip="Construction Zone",
                icon=folium.Icon(color="red")
            ).add_to(construction_map)

            # Nearby Infrastructure Markers
            for place in nearby_places:

                folium.Marker(
                    location=[
                        place["latitude"],
                        place["longitude"]
                    ],
                    popup=(
                        f"Name: {place['name']}<br>"
                        f"Category: {place['category']}<br>"
                        f"Distance: {place['distance_km']} km"
                    ),
                    tooltip=place["name"],
                    icon=folium.Icon(color="blue")
                ).add_to(construction_map)

            st_folium(
                construction_map,
                width=1100,
                height=550
            )

        else:
            st.error(
                f"Unable to load map data: "
                f"{nearby_response.status_code}"
            )

    except Exception as e:
        st.error(f"Map loading error: {e}")
