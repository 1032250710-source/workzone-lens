from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.database import get_connection, create_tables
from backend.geospatial import find_nearby_infrastructure
from backend.impact import calculate_impact
from backend.overpass import OverpassUnavailableError
from backend.pedestrian import analyze_pedestrian_network

class ConstructionZone(BaseModel):
    zone_name: str
    latitude: float
    longitude: float
    construction_type: str = "Road Work"
    start_date: str
    expected_completion_date: str
    impact_radius_km: float = 0.5
class ConstructionStatusUpdate(BaseModel):
    status: str

app = FastAPI(
    title="WorkZone Lens API",
    description="Pedestrian Accessibility During Public Construction",
    version="1.0.0"
)
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app.mount(
    "/uploads",
    StaticFiles(directory=str(UPLOAD_DIR)),
    name="uploads"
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
@app.patch("/construction-zones/{zone_id}/status")
def update_construction_status(
    zone_id: int,
    update: ConstructionStatusUpdate
):
    allowed_statuses = ["Planned", "Ongoing", "Completed"]

    if update.status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid status. Choose Planned, Ongoing, or Completed."
        )

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT id FROM construction_zones WHERE id = ?",
            (zone_id,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Construction zone not found"
            )

        cursor.execute(
            "UPDATE construction_zones SET status = ? WHERE id = ?",
            (update.status, zone_id)
        )

        connection.commit()

        return {
            "message": "Construction status updated successfully",
            "zone_id": zone_id,
            "new_status": update.status
        }

    finally:
        connection.close()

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

    try:
        nearby_places = find_nearby_infrastructure(
            zone["latitude"],
            zone["longitude"],
            radius_km
        )
    except OverpassUnavailableError as error:
        raise HTTPException(
            status_code=503,
            detail=(
                "OpenStreetMap data is temporarily unavailable. "
                "Please retry shortly. " + str(error)
            )
        ) from error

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

    try:
        nearby_places = find_nearby_infrastructure(
            zone["latitude"],
            zone["longitude"],
            radius_km
        )
    except OverpassUnavailableError as error:
        raise HTTPException(
            status_code=503,
            detail=(
                "OpenStreetMap data is temporarily unavailable. "
                "Please retry shortly. " + str(error)
            )
        ) from error

    impact_data = calculate_impact(nearby_places)

    return {
        "zone_id": zone_id,
        "zone_name": zone["zone_name"],
        "impact_analysis": impact_data
    }

@app.get("/construction-zones/{zone_id}/pedestrian-analysis")
def get_pedestrian_analysis(
    zone_id: int,
    radius_km: float = Query(default=0.5, gt=0, le=2)
):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT * FROM construction_zones WHERE id = ?",
            (zone_id,)
        )
        zone = cursor.fetchone()

        if zone is None:
            raise HTTPException(
                status_code=404,
                detail="Construction zone not found"
            )

        pedestrian_data = analyze_pedestrian_network(
            zone["latitude"],
            zone["longitude"],
            radius_km
        )

        return {
            "zone_id": zone_id,
            "zone_name": zone["zone_name"],
            "pedestrian_analysis": pedestrian_data
        }

    finally:
        connection.close()

@app.post("/citizen-reports")
async def create_citizen_report(
    zone_id: int = Form(...),
    issue_type: str = Form(...),
    description: str = Form(""),
    latitude: float = Form(...),
    longitude: float = Form(...),
    photo: UploadFile = File(...)
):
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise HTTPException(status_code=400, detail="Invalid coordinates")

    allowed_extensions = [".jpg", ".jpeg", ".png", ".webp"]
    extension = Path(photo.filename or "").suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Invalid image format")

    if not (photo.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Invalid image file")

    image_data = await photo.read(5 * 1024 * 1024 + 1)

    if len(image_data) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image exceeds 5 MB")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id FROM construction_zones WHERE id = ?",
            (zone_id,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Construction zone not found")

        filename = f"{uuid4().hex}{extension}"
        (UPLOAD_DIR / filename).write_bytes(image_data)

        cursor.execute("""
            INSERT INTO citizen_reports
            (zone_id, issue_type, description, latitude,
             longitude, photo_filename)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            zone_id, issue_type, description,
            latitude, longitude, filename
        ))

        connection.commit()

        return {
            "message": "Citizen report submitted successfully",
            "report_id": cursor.lastrowid,
            "photo_url": f"/uploads/{filename}"
        }

    finally:
        connection.close()

@app.get("/citizen-reports")
def get_citizen_reports(zone_id: int = None):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        if zone_id is not None:
            cursor.execute(
                "SELECT * FROM citizen_reports WHERE zone_id = ? ORDER BY id DESC",
                (zone_id,)
            )
        else:
            cursor.execute(
                "SELECT * FROM citizen_reports ORDER BY id DESC"
            )

        reports = [dict(row) for row in cursor.fetchall()]

        for report in reports:
            report["photo_url"] = f"/uploads/{report['photo_filename']}"

        return {"reports": reports}

    finally:
        connection.close()
