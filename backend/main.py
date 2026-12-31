
from fastapi import FastAPI
from pydantic import BaseModel
from backend.database import get_connection, create_tables
from fastapi import FastAPI, HTTPException, Query
from backend.geospatial import find_nearby_infrastructure
from backend.geospatial import find_nearby_infrastructure
from backend.impact import calculate_impact
class ConstructionZone(BaseModel):
    zone_name: str
    latitude: float
    longitude: float
    construction_type: str = "Road Work"
    start_date: str
    expected_completion_date: str
    impact_radius_km: float = 0.5

app = FastAPI(
    title="WorkZone Lens API",
    description="Pedestrian Accessibility During Public Construction",
    version="1.0.0"
)

@app.on_event("startup")
def startup():
    create_tables()

@app.get("/")
def home():
    return {
        "message": "Welcome to WorkZone Lens!",
        "status": "Backend is running"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/construction-zones")
def add_construction_zone(zone: ConstructionZone):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO construction_zones
        (zone_name, latitude, longitude, construction_type,
         start_date, expected_completion_date, impact_radius_km)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        zone.zone_name,
        zone.latitude,
        zone.longitude,
        zone.construction_type,
        zone.start_date,
        zone.expected_completion_date,
        zone.impact_radius_km
    ))

    connection.commit()
    zone_id = cursor.lastrowid
    connection.close()

    return {
        "message": "Construction zone added successfully",
        "zone_id": zone_id
    }
@app.get("/construction-zones")
def get_construction_zones():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM construction_zones")
    zones = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return {"construction_zones": zones}

@app.get("/construction-zones/{zone_id}/nearby-infrastructure")
def get_nearby_infrastructure(
    zone_id: int,
    radius_km: float = Query(default=1.0, gt=0, le=10)
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM construction_zones WHERE id = ?",
        (zone_id,)
    )

    zone = cursor.fetchone()
    connection.close()

    if zone is None:
        raise HTTPException(
            status_code=404,
            detail="Construction zone not found"
        )

    nearby_places = find_nearby_infrastructure(
        zone["latitude"],
        zone["longitude"],
        radius_km
    )

    return {
        "zone_id": zone_id,
        "zone_name": zone["zone_name"],
        "search_radius_km": radius_km,
        "total_nearby_places": len(nearby_places),
        "nearby_infrastructure": nearby_places
    }

@app.get("/construction-zones/{zone_id}/impact-analysis")
def get_impact_analysis(
    zone_id: int,
    radius_km: float = Query(default=1.0, gt=0, le=10)
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM construction_zones WHERE id = ?",
        (zone_id,)
    )

    zone = cursor.fetchone()
    connection.close()

    if zone is None:
        raise HTTPException(
            status_code=404,
            detail="Construction zone not found"
        )

    nearby_places = find_nearby_infrastructure(
        zone["latitude"],
        zone["longitude"],
        radius_km
    )

    impact_data = calculate_impact(nearby_places)

    return {
        "zone_id": zone_id,
        "zone_name": zone["zone_name"],
        "impact_analysis": impact_data
    }