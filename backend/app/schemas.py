from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LocationCreate(BaseModel):
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None

    # Coordinates are optional; address-based reporting is supported.
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)


class LocationResponse(LocationCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class IncidentCreate(BaseModel):
    hazard_type: str = Field(min_length=2, max_length=100)
    description: Optional[str] = None
    severity: str = "Medium"
    location: LocationCreate


class IncidentResponse(BaseModel):
    id: int
    incident_code: str
    hazard_type: str
    description: Optional[str]
    severity: str
    status: str
    is_verified: bool
    is_resolved: bool
    created_at: Optional[datetime]
    location: LocationResponse

    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    full_name: str
    email: str
    phone: Optional[str] = None
    role: str = "citizen"


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class ComplaintCreate(BaseModel):
    incident_id: int
    authority_name: Optional[str] = None
    department: Optional[str] = None
    complaint_text: str


class ComplaintResponse(BaseModel):
    id: int
    incident_id: int
    complaint_reference: Optional[str]
    authority_name: Optional[str]
    department: Optional[str]
    complaint_text: Optional[str]
    status: str

    model_config = ConfigDict(from_attributes=True)
