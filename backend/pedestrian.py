
import osmnx as ox

from backend.overpass import run_overpass_query

def get_tag_values(value):
    """Convert an OpenStreetMap tag into a list of strings."""
    if value is None:
        return []

    if isinstance(value, (list, tuple, set)):
        return [str(item).lower() for item in value]

    return [str(value).lower()]

def analyze_pedestrian_network(latitude, longitude, radius_km=0.5):

    try:
        center = (latitude, longitude)

        # Retrieve the walking network from OpenStreetMap
        graph = run_overpass_query(
            lambda: ox.graph_from_point(
                center,
                dist=radius_km * 1000,
                network_type="walk",
                simplify=True
            ),
            operation="pedestrian network lookup"
        )

        nodes, edges = ox.graph_to_gdfs(graph)

        pedestrian_segments = []
        crossing_points = []

        footway_count = 0
        steps_count = 0
        ramp_count = 0

        for _, edge in edges.iterrows():

            geometry = edge.geometry

            if geometry is None or geometry.is_empty:
                continue

            highway_tags = get_tag_values(edge.get("highway"))

            footway_tags = get_tag_values(edge.get("footway"))
            ramp_tags = get_tag_values(edge.get("ramp"))

            if "steps" in highway_tags:
                path_type = "steps"
                steps_count += 1

            elif "footway" in highway_tags or footway_tags:
                path_type = "footway"
                footway_count += 1

            elif "pedestrian" in highway_tags:
                path_type = "pedestrian"

            elif "path" in highway_tags:
                path_type = "path"

            else:
                path_type = "walkable_street"

            if "yes" in ramp_tags:
                ramp_count += 1

            # Handle LineString and MultiLineString geometries
            if geometry.geom_type == "LineString":
                lines = [geometry]

            elif geometry.geom_type == "MultiLineString":
                lines = list(geometry.geoms)

            else:
                continue

            for line in lines:

                coordinates = [
                    [float(lat), float(lon)]
                    for lon, lat, *rest in line.coords
                ]

                if len(coordinates) < 2:
                    continue

                pedestrian_segments.append({
                    "name": str(edge.get("name", "Unnamed Path")),
                    "path_type": path_type,
                    "length_m": round(
                        float(edge.get("length", 0)), 2
                    ),
                    "coordinates": coordinates,
                    "surface": str(edge.get("surface", "Unknown")),
                    "wheelchair": str(
                        edge.get("wheelchair", "Unknown")
                    )
                })

        # Identify crossing nodes where OSM contains crossing tags
        for _, node in nodes.iterrows():

            highway_tags = get_tag_values(node.get("highway"))
            crossing_tag = get_tag_values(node.get("crossing"))

            if "crossing" in highway_tags or crossing_tag:

                geometry = node.geometry

                if geometry is not None and not geometry.is_empty:

                    crossing_points.append({
                        "latitude": float(geometry.y),
                        "longitude": float(geometry.x)
                    })

        total_segments = len(pedestrian_segments)

        # Preliminary Pedestrian Disruption Score
        crossing_count = len(crossing_points)

        score_components = {
            "Walking Network Exposure": min(
                total_segments / 100, 1
            ) * 40,

            "Footway Exposure": min(
                footway_count / 30, 1
            ) * 25,

            "Crossing Network Exposure": min(
                crossing_count / 10, 1
            ) * 20,

            "Mapped Steps Consideration": min(
                steps_count / 10, 1
            ) * 15
        }

        disruption_score = round(
            sum(score_components.values())
        )

        if disruption_score >= 60:
            disruption_level = "High"
        elif disruption_score >= 30:
            disruption_level = "Moderate"
        else:
            disruption_level = "Low"

        # Limit returned map features to keep the dashboard responsive
        max_map_segments = 1200

        return {
            "status": "success",
            "center": {
                "latitude": latitude,
                "longitude": longitude
            },
            "search_radius_km": radius_km,
            "total_pedestrian_segments": total_segments,
            "pedestrian_disruption_score": (
    disruption_score if total_segments > 0 else None
),
"pedestrian_disruption_level": (
    disruption_level if total_segments > 0 else "Insufficient data"
),
"score_components": {
    key: round(value, 1)
    for key, value in score_components.items()
},
            "segments_displayed": min(
                total_segments, max_map_segments
            ),
            "segments_truncated": total_segments > max_map_segments,
            "pedestrian_segments": pedestrian_segments[:max_map_segments],
            "crossing_points": crossing_points,
            "accessibility_data": {
                "footway_count": footway_count,
                "crossing_count": len(crossing_points),
                "steps_count": steps_count,
                "ramp_count": ramp_count
            }
        }

    except Exception as error:

        return {
            "status": "error",
            "message": str(error),
            "total_pedestrian_segments": 0,
            "pedestrian_segments": [],
            "crossing_points": [],
            "accessibility_data": {}
        }