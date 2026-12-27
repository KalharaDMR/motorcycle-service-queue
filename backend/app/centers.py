from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Bay, Center, OpeningHours, ServiceType
from app.schemas import CenterRead, CenterUpdate, ServiceInput, ServiceRead

router = APIRouter(prefix="/api/v1/centers", tags=["centers"])


def find_center(center_id: str, db: Session) -> Center:
    center = db.get(Center, center_id)
    if center is None:
        raise HTTPException(status_code=404, detail="Center not found")
    return center


@router.get("", response_model=list[CenterRead])
def list_centers(db: Session = Depends(get_db)):
    return list(db.scalars(select(Center).order_by(Center.name)))


@router.get("/{center_id}/settings", response_model=CenterRead)
def get_settings(center_id: str, db: Session = Depends(get_db)):
    return find_center(center_id, db)


@router.put("/{center_id}/settings", response_model=CenterRead)
def update_settings(center_id: str, data: CenterUpdate, db: Session = Depends(get_db)):
    center = find_center(center_id, db)
    center.name = data.name
    center.time_zone = data.time_zone
    center.daily_intake_limit = data.daily_intake_limit
    center.hours.clear()
    db.flush()
    center.hours.extend(OpeningHours(**day.model_dump()) for day in data.hours)

    existing = {bay.number: bay for bay in center.bays}
    for number, bay in existing.items():
        bay.is_active = number <= data.bay_count
    for number in range(1, data.bay_count + 1):
        if number not in existing:
            center.bays.append(Bay(number=number, is_active=True))

    db.commit()
    db.refresh(center)
    return center


@router.post("/{center_id}/services", response_model=ServiceRead, status_code=status.HTTP_201_CREATED)
def create_service(center_id: str, data: ServiceInput, db: Session = Depends(get_db)):
    find_center(center_id, db)
    service = ServiceType(center_id=center_id, **data.model_dump())
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


@router.put("/{center_id}/services/{service_id}", response_model=ServiceRead)
def update_service(center_id: str, service_id: str, data: ServiceInput, db: Session = Depends(get_db)):
    service = db.get(ServiceType, service_id)
    if service is None or service.center_id != center_id:
        raise HTTPException(status_code=404, detail="Service not found")
    for key, value in data.model_dump().items():
        setattr(service, key, value)
    db.commit()
    db.refresh(service)
    return service