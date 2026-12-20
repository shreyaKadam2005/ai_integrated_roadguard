
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app import models


router = APIRouter(
    prefix="/api/notifications",
    tags=["Notifications"]
)


# -----------------------------
# PYDANTIC SCHEMAS
# -----------------------------

class NotificationCreate(BaseModel):
    user_id: int
    incident_id: Optional[int] = None
    title: str = Field(..., max_length=200)
    message: str
    notification_type: str = "General"


class NotificationResponse(BaseModel):
    id: int
    user_id: int
    incident_id: Optional[int] = None
    title: str
    message: str
    notification_type: str
    is_read: bool
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# -----------------------------
# CREATE NOTIFICATION
# -----------------------------

@router.post("/", response_model=NotificationResponse)
def create_notification(
    notification_data: NotificationCreate,
    db: Session = Depends(get_db)
):
    user = db.query(models.User).filter(
        models.User.id == notification_data.user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if notification_data.incident_id is not None:
        incident = db.query(models.Incident).filter(
            models.Incident.id == notification_data.incident_id
        ).first()

        if not incident:
            raise HTTPException(
                status_code=404,
                detail="Incident not found"
            )

    notification = models.Notification(
        user_id=notification_data.user_id,
        incident_id=notification_data.incident_id,
        title=notification_data.title,
        message=notification_data.message,
        notification_type=notification_data.notification_type,
        is_read=False
    )

    db.add(notification)
    db.commit()
    db.refresh(notification)

    return notification


# -----------------------------
# GET ALL USER NOTIFICATIONS
# -----------------------------

@router.get("/")
def get_notifications(
    user_id: int,
    db: Session = Depends(get_db)
):
    notifications = (
        db.query(models.Notification)
        .filter(models.Notification.user_id == user_id)
        .order_by(models.Notification.created_at.desc())
        .all()
    )

    unread_count = sum(
        1 for item in notifications if not item.is_read
    )

    return {
        "total": len(notifications),
        "unread_count": unread_count,
        "notifications": notifications
    }


# -----------------------------
# GET UNREAD COUNT
# -----------------------------

@router.get("/unread-count")
def get_unread_count(
    user_id: int,
    db: Session = Depends(get_db)
):
    count = (
        db.query(models.Notification)
        .filter(
            models.Notification.user_id == user_id,
            models.Notification.is_read == False
        )
        .count()
    )

    return {
        "user_id": user_id,
        "unread_count": count
    }


# -----------------------------
# MARK ONE AS READ
# -----------------------------

@router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    notification = (
        db.query(models.Notification)
        .filter(
            models.Notification.id == notification_id,
            models.Notification.user_id == user_id
        )
        .first()
    )

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    notification.is_read = True

    db.commit()
    db.refresh(notification)

    return {
        "message": "Notification marked as read",
        "notification_id": notification.id,
        "is_read": notification.is_read
    }


# -----------------------------
# MARK ALL AS READ
# -----------------------------

@router.patch("/read-all")
def mark_all_notifications_read(
    user_id: int,
    db: Session = Depends(get_db)
):
    updated_count = (
        db.query(models.Notification)
        .filter(
            models.Notification.user_id == user_id,
            models.Notification.is_read == False
        )
        .update(
            {models.Notification.is_read: True},
            synchronize_session=False
        )
    )

    db.commit()

    return {
        "message": "All notifications marked as read",
        "updated_count": updated_count
    }


# -----------------------------
# DELETE NOTIFICATION
# -----------------------------

@router.delete("/{notification_id}")
def delete_notification(
    notification_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    notification = (
        db.query(models.Notification)
        .filter(
            models.Notification.id == notification_id,
            models.Notification.user_id == user_id
        )
        .first()
    )

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    db.delete(notification)
    db.commit()

    return {
        "message": "Notification deleted successfully"
    }
