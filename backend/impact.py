
def calculate_impact(nearby_places):

    category_weights = {
        "Healthcare": 40,
        "Education": 30,
        "Public Transport": 20,
        "Bus Stop": 15,
        "Other": 10
    }

    impact_results = []
    total_score = 0

    for place in nearby_places:

        category = place.get("category", "Other")
        distance = float(place.get("distance_km", 0))

        base_score = category_weights.get(category, 10)

        # Give greater priority to closer facilities
        if distance <= 0.25:
            multiplier = 1.0
        elif distance <= 0.5:
            multiplier = 0.8
        elif distance <= 1.0:
            multiplier = 0.6
        else:
            multiplier = 0.3

        score = round(base_score * multiplier)

        if score >= 30:
            level = "High"
        elif score >= 15:
            level = "Medium"
        else:
            level = "Low"

        total_score += score

        # Store every facility inside the loop
        impact_results.append({
            "name": place.get("name", "Unnamed Location"),
            "category": category,
            "latitude": place.get("latitude"),
            "longitude": place.get("longitude"),
            "distance_km": distance,
            "impact_score": score,
            "impact_level": level
        })

    overall_score = min(total_score, 100)

    if overall_score >= 60:
        overall_level = "High"
    elif overall_score >= 30:
        overall_level = "Medium"
    else:
        overall_level = "Low"

    return {
        "overall_impact_score": overall_score,
        "overall_impact_level": overall_level,
        "facility_impacts": impact_results
    }

