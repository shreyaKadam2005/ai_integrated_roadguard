
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Incident, DetectionResult, SocialMediaPost
from app.services.gemini_service import generate_ai_response


router = APIRouter(
    prefix="/api/social-media",
    tags=["Social Media Integration"]
)


class SocialPostUpdate(BaseModel):
    post_content: str = Field(
        min_length=1,
        max_length=280
    )


def get_incident_social_data(incident_id: int, db: Session):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    detections = db.query(DetectionResult).filter(
        DetectionResult.incident_id == incident_id
    ).all()

    if not detections:
        raise HTTPException(
            status_code=400,
            detail="No YOLO detections found. Run road damage detection first."
        )

    location = incident.location

    location_data = {
        "address": location.address,
        "city": location.city,
        "state": location.state,
        "pincode": location.pincode
    }

    detection_data = []

    for detection in detections:
        detection_data.append({
            "detected_class": detection.detected_class,
            "confidence_score": detection.confidence_score,
            "severity": detection.severity
        })

    return incident, location_data, detection_data


@router.post("/generate/{incident_id}")
def generate_social_post(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident, location, detections = get_incident_social_data(
        incident_id,
        db
    )

    prompt = f"""
    Write one clear, professional X (Twitter) post about this
    road damage incident.

    INCIDENT CODE: {incident.incident_code}
    HAZARD TYPE: {incident.hazard_type}
    DESCRIPTION: {incident.description}
    SEVERITY: {incident.severity}
    LOCATION: {location}
    ACTUAL YOLO DETECTIONS: {detections}

    Requirements:
    - Maximum 280 characters.
    - Mention the actual road hazard and available location.
    - Request the responsible road authority to inspect and repair it.
    - Use a respectful, public-awareness tone.
    - Include relevant hashtags such as #RoadSafety and #RoadRepair.
    - Do not invent an authority, official, location, detection or action.
    - Do not claim that a complaint has been submitted or a repair completed.
    - Do not include a made-up URL or phone number.
    - Return only the post text, without a heading or explanation.
    """

    try:
        post_content = generate_ai_response(prompt).strip()

        # Remove surrounding quotation marks if the AI adds them.
        post_content = post_content.strip('"').strip("'").strip()

        if not post_content:
            raise RuntimeError("AI returned an empty social media post.")

        if len(post_content) > 280:
            post_content = post_content[:277].rstrip() + "..."

        social_post = SocialMediaPost(
            incident_id=incident.id,
            platform="X",
            post_content=post_content,
            status="Draft",
            approved_by_user=False
        )

        db.add(social_post)
        db.commit()
        db.refresh(social_post)

        return {
            "success": True,
            "message": "Social media post generated and saved as a draft. It has not been published.",
            "post": {
                "id": social_post.id,
                "incident_id": social_post.incident_id,
                "incident_code": incident.incident_code,
                "platform": social_post.platform,
                "post_content": social_post.post_content,
                "status": social_post.status,
                "approved_by_user": social_post.approved_by_user,
                "post_url": social_post.post_url,
                "created_at": social_post.created_at
            }
        }

    except RuntimeError as error:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail=str(error)
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not generate or save the social media draft."
        )


@router.get("/incident/{incident_id}")
def get_social_posts(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    posts = db.query(SocialMediaPost).filter(
        SocialMediaPost.incident_id == incident_id
    ).order_by(
        SocialMediaPost.created_at.desc()
    ).all()

    return {
        "success": True,
        "incident_id": incident_id,
        "total_posts": len(posts),
        "posts": [
            {
                "id": post.id,
                "platform": post.platform,
                "post_content": post.post_content,
                "post_url": post.post_url,
                "status": post.status,
                "approved_by_user": post.approved_by_user,
                "published_at": post.published_at,
                "created_at": post.created_at
            }
            for post in posts
        ]
    }


@router.put("/{post_id}")
def update_social_post(
    post_id: int,
    post_data: SocialPostUpdate,
    db: Session = Depends(get_db)
):
    post = db.query(SocialMediaPost).filter(
        SocialMediaPost.id == post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Social media post not found."
        )

    if post.status != "Draft":
        raise HTTPException(
            status_code=400,
            detail="Only draft posts can be edited."
        )

    post.post_content = post_data.post_content.strip()
    post.approved_by_user = False

    db.commit()
    db.refresh(post)

    return {
        "success": True,
        "message": "Social media draft updated successfully.",
        "post": {
            "id": post.id,
            "incident_id": post.incident_id,
            "post_content": post.post_content,
            "status": post.status,
            "approved_by_user": post.approved_by_user
        }
    }
