
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Incident, Location
from app.schemas import IncidentCreate, IncidentResponse
from app import models

router = APIRouter(
    prefix="/api/incidents",
    tags=["Road Incidents"]
)


# -----------------------------------------
# CREATE INCIDENT + AUTOMATIC NOTIFICATION
# -----------------------------------------

@router.post(
    "/",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_incident(
    incident_data: IncidentCreate,
    db: Session = Depends(get_db)
):
    try:
        # 1. Create location
        location = Location(
            address=incident_data.location.address,
            city=incident_data.location.city,
            state=incident_data.location.state,
            pincode=incident_data.location.pincode,
            latitude=incident_data.location.latitude,
            longitude=incident_data.location.longitude
        )

        db.add(location)
        db.flush()

        # 2. Create incident
        incident = Incident(
            incident_code=f"RG-{uuid4().hex[:8].upper()}",
            location_id=location.id,
            hazard_type=incident_data.hazard_type,
            description=incident_data.description,
            severity=incident_data.severity,
            status="Awaiting Verification"
        )

        db.add(incident)
        db.flush()

        # 3. Create automatic notification
        # Temporary development user ID: 1
        notification = models.Notification(
            user_id=1,
            incident_id=incident.id,
            title="New Road Incident Reported",
            message=(
                f"Road incident {incident.incident_code} "
                f"has been successfully registered. "
                f"Hazard type: {incident.hazard_type}. "
                f"Severity: {incident.severity}."
            ),
            notification_type="Incident",
            is_read=False
        )

        db.add(notification)

        # 4. Save incident and notification together
        db.commit()

        # 5. Refresh incident
        db.refresh(incident)

        # 6. Return incident with location
        return (
            db.query(Incident)
            .options(joinedload(Incident.location))
            .filter(Incident.id == incident.id)
            .first()
        )

    except Exception as error:
        db.rollback()

        print("Incident creation error:", str(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to create incident. Check server logs."
        )


# -----------------------------------------
# GET ALL INCIDENTS
# -----------------------------------------

@router.get(
    "/",
    response_model=list[IncidentResponse]
)
def get_all_incidents(
    db: Session = Depends(get_db)
):
    incidents = (
        db.query(Incident)
        .options(joinedload(Incident.location))
        .order_by(Incident.created_at.desc())
        .all()
    )

    return incidents


# -----------------------------------------
# GET SINGLE INCIDENT
# -----------------------------------------

@router.get(
    "/{incident_id}",
    response_model=IncidentResponse
)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident = (
        db.query(Incident)
        .options(joinedload(Incident.location))
        .filter(Incident.id == incident_id)
        .first()
    )

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    return incident
