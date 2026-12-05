from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.entity import Entity
from app.models.material import Material
from app.models.user import User
from app.models.vehicle import Vehicle
from app.models.weighbridge_ticket import WeighbridgeTicket
from app.schemas.ticket import TicketCreate, TicketOut

router = APIRouter()


@router.get("/", response_model=list[TicketOut])
def list_tickets(
    limit: int = 50,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    limit = max(1, min(limit, 500))
    return (
        db.query(WeighbridgeTicket)
        .order_by(WeighbridgeTicket.created_at.desc(), WeighbridgeTicket.id.desc())
        .limit(limit)
        .all()
    )


@router.post("/", response_model=TicketOut, status_code=201)
def create_ticket(
    body: TicketCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if body.loaded_weight < body.empty_weight:
        raise HTTPException(status_code=422, detail="Loaded weight cannot be less than empty weight")
    if not db.get(Vehicle, body.vehicle_id):
        raise HTTPException(status_code=422, detail="Unknown vehicle_id")
    if not db.get(Material, body.material_id):
        raise HTTPException(status_code=422, detail="Unknown material_id")
    if not db.get(Entity, body.entity_id):
        raise HTTPException(status_code=422, detail="Unknown entity_id")
    if db.query(WeighbridgeTicket).filter(WeighbridgeTicket.ticket_number == body.ticket_number).first():
        raise HTTPException(status_code=409, detail="Ticket number already exists")

    data = body.model_dump()
    # Reports bucket tickets by load time; stamp it now if the weighbridge time wasn't entered.
    if data["load_weight_time"] is None:
        data["load_weight_time"] = datetime.now(timezone.utc)
    ticket = WeighbridgeTicket(**data, created_by=user.id, synced=False)
    db.add(ticket)
    try:
        db.flush()  # assigns ticket.id so the audit row can reference it
        db.add(
            AuditLog(
                table_name="weighbridge_tickets",
                record_id=ticket.id,
                action="insert",
                changed_by=user.id,
                new_value=body.model_dump(mode="json"),
            )
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Ticket number already exists")
    db.refresh(ticket)  # reloads the computed net_weight
    return ticket
