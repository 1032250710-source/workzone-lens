
import osmnx as ox
from geopy.distance import geodesic

from backend.overpass import run_overpass_query

def find_nearby_infrastructure(latitude, longitude, radius_km=1.0):

    # Define the infrastructure categories
    tags = {
        "amenity": [
            "hospital",
            "clinic",
            "school",
            "college",
            "university"
        ],
        "public_transport": [
            "platform",
            "station"
        ],
        "railway": [
            "station",
            "halt"
        ],
        "highway": "bus_stop"
    }

    # Fetch infrastructure from OpenStreetMap
    center = (latitude, longitude)

    places = run_overpass_query(
        lambda: ox.features_from_point(
            center,
            tags=tags,
            dist=radius_km * 1000
        ),
        operation="nearby infrastructure lookup"
    )

    results = []

    # Process each nearby location
    for _, row in places.iterrows():

        geometry = row.geometry

        if geometry is None or geometry.is_empty:
            continue

        # Get the geographic center
        point = geometry.centroid

        place_latitude = point.y
        place_longitude = point.x

        # Calculate distance from construction zone
        distance = geodesic(
            center,
            (place_latitude, place_longitude)
        ).km
        if distance > radius_km:
          continue

        # Identify infrastructure category
        category = "Other"

        if row.get("amenity") in ["hospital", "clinic"]:
            category = "Healthcare"

        elif row.get("amenity") in [
            "school", "college", "university"
        ]:
            category = "Education"

        elif row.get("public_transport") or row.get("railway"):
            category = "Public Transport"

        elif row.get("highway") == "bus_stop":
            category = "Bus Stop"

        results.append({
            "name": (
                      str(row.get("name"))
                      if row.get("name") is not None
                      and str(row.get("name")) != "nan"
                       else "Unnamed Location"
            ),
            "category": category,
            "latitude": place_latitude,
            "longitude": place_longitude,
            "distance_km": round(distance, 3)
        })

    return results