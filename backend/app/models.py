from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean,
    DateTime, ForeignKey, JSON, func
)
from sqlalchemy.orm import relationship

from app.database import Base


# 1. USERS TABLE
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=True)
    role = Column(String(30), default="citizen", nullable=False)
    phone = Column(String(20), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

    incidents = relationship("Incident", back_populates="reporter")
    notifications = relationship("Notification", back_populates="user")


# 2. LOCATIONS TABLE
class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, index=True)
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    pincode = Column(String(15), nullable=True)

    # GPS coordinates are optional. Road reports can use address details only.
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    created_at = Column(DateTime, server_default=func.now())

    incidents = relationship("Incident", back_populates="location")


# 3. INCIDENTS TABLE
class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    incident_code = Column(String(30), unique=True, nullable=False, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)

    hazard_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)

    severity = Column(String(30), default="Medium")
    status = Column(
        String(50),
        default="Awaiting Verification",
        nullable=False
    )

    is_verified = Column(Boolean, default=False)
    is_resolved = Column(Boolean, default=False)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )

    reporter = relationship("User", back_populates="incidents")
    location = relationship("Location", back_populates="incidents")

    detection_results = relationship(
        "DetectionResult", back_populates="incident"
    )
    media_files = relationship("MediaFile", back_populates="incident")
    complaints = relationship(
        "GovernmentComplaint", back_populates="incident"
    )
    social_posts = relationship(
        "SocialMediaPost", back_populates="incident"
    )
    verifications = relationship(
        "IncidentVerification", back_populates="incident"
    )
    notifications = relationship(
        "Notification", back_populates="incident"
    )


# 4. DETECTION RESULTS TABLE
class DetectionResult(Base):
    __tablename__ = "detection_results"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(
        Integer, ForeignKey("incidents.id"), nullable=False
    )

    detected_class = Column(String(100), nullable=False)
    confidence_score = Column(Float, nullable=False)
    severity = Column(String(30), nullable=True)

    bounding_box = Column(JSON, nullable=True)
    model_name = Column(String(150), nullable=True)
    model_version = Column(String(50), nullable=True)

    created_at = Column(DateTime, server_default=func.now())

    incident = relationship(
        "Incident", back_populates="detection_results"
    )


# 5. MEDIA FILES TABLE
class MediaFile(Base):
    __tablename__ = "media_files"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(
        Integer, ForeignKey("incidents.id"), nullable=False
    )

    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size = Column(Integer, nullable=True)

    media_purpose = Column(String(50), default="original")
    uploaded_at = Column(DateTime, server_default=func.now())

    incident = relationship("Incident", back_populates="media_files")


# 6. GOVERNMENT COMPLAINTS TABLE
class GovernmentComplaint(Base):
    __tablename__ = "government_complaints"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(
        Integer, ForeignKey("incidents.id"), nullable=False
    )

    complaint_reference = Column(String(150), nullable=True)
    authority_name = Column(String(200), nullable=True)
    department = Column(String(150), nullable=True)

    complaint_text = Column(Text, nullable=True)
    official_portal_url = Column(String(500), nullable=True)

    status = Column(String(50), default="Complaint Drafted")
    submitted_at = Column(DateTime, nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)
    due_date = Column(DateTime, nullable=True)

    proof_file_path = Column(String(500), nullable=True)
    submission_method = Column(String(50), default="manual")

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )

    incident = relationship(
        "Incident", back_populates="complaints"
    )
    updates = relationship(
        "ComplaintUpdate",
        back_populates="complaint",
        cascade="all, delete-orphan"
    )


# 7. COMPLAINT UPDATES TABLE
class ComplaintUpdate(Base):
    __tablename__ = "complaint_updates"

    id = Column(Integer, primary_key=True, index=True)

    complaint_id = Column(
        Integer,
        ForeignKey("government_complaints.id"),
        nullable=False
    )

    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    old_status = Column(String(50), nullable=True)
    new_status = Column(String(50), nullable=False)

    remarks = Column(Text, nullable=True)
    evidence_path = Column(String(500), nullable=True)

    created_at = Column(DateTime, server_default=func.now())

    complaint = relationship(
        "GovernmentComplaint", back_populates="updates"
    )


# 8. SOCIAL MEDIA POSTS TABLE
class SocialMediaPost(Base):
    __tablename__ = "social_media_posts"

    id = Column(Integer, primary_key=True, index=True)

    incident_id = Column(
        Integer, ForeignKey("incidents.id"), nullable=False
    )
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    platform = Column(String(50), default="X")
    post_content = Column(Text, nullable=False)
    post_url = Column(String(500), nullable=True)

    status = Column(String(50), default="Draft")
    approved_by_user = Column(Boolean, default=False)

    published_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    incident = relationship(
        "Incident", back_populates="social_posts"
    )


# 9. INCIDENT VERIFICATIONS TABLE
class IncidentVerification(Base):
    __tablename__ = "incident_verifications"

    id = Column(Integer, primary_key=True, index=True)

    incident_id = Column(
        Integer, ForeignKey("incidents.id"), nullable=False
    )
    verified_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    verification_type = Column(String(50), nullable=False)
    verification_status = Column(String(50), nullable=False)

    before_image_path = Column(String(500), nullable=True)
    after_image_path = Column(String(500), nullable=True)

    similarity_score = Column(Float, nullable=True)
    remarks = Column(Text, nullable=True)

    created_at = Column(DateTime, server_default=func.now())

    incident = relationship(
        "Incident", back_populates="verifications"
    )


# 10. INCIDENT DUPLICATES TABLE
class IncidentDuplicate(Base):
    __tablename__ = "incident_duplicates"

    id = Column(Integer, primary_key=True, index=True)

    main_incident_id = Column(
        Integer, ForeignKey("incidents.id"), nullable=False
    )
    duplicate_incident_id = Column(
        Integer, ForeignKey("incidents.id"), nullable=False
    )

    similarity_score = Column(Float, nullable=True)
    verification_status = Column(
        String(50), default="Pending"
    )

    created_at = Column(DateTime, server_default=func.now())


# 11. NOTIFICATIONS TABLE
class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    incident_id = Column(
        Integer, ForeignKey("incidents.id"), nullable=True
    )

    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)

    notification_type = Column(String(50), default="General")
    is_read = Column(Boolean, default=False)

    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="notifications")
    incident = relationship(
        "Incident", back_populates="notifications"
    )
