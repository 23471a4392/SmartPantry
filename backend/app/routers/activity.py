from datetime import date, datetime, time, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ActivityLog, User
from app.security import get_active_household_membership, get_current_user


router = APIRouter(prefix="/api/activity", tags=["Activity History"])


@router.get("")
def list_activity_logs(
    search: str = Query(default=""),
    event_type: str = Query(default="All"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    query = db.query(ActivityLog).filter(ActivityLog.household_id == household.id)

    if event_type and event_type != "All":
        query = query.filter(ActivityLog.event_type == event_type)
    if date_from:
        start_dt = datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        query = query.filter(ActivityLog.created_at >= start_dt)
    if date_to:
        end_dt = datetime.combine(date_to, time.max, tzinfo=timezone.utc)
        query = query.filter(ActivityLog.created_at <= end_dt)
    if search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(ActivityLog.summary.ilike(term) | ActivityLog.actor_name.ilike(term))

    logs = query.order_by(ActivityLog.created_at.desc()).limit(limit).all()
    all_types = sorted({
        r[0]
        for r in db.query(ActivityLog.event_type).filter(ActivityLog.household_id == household.id).distinct().all()
    })

    return {
        "logs": [
            {
                "id": log.id,
                "actor_name": log.actor_name,
                "event_type": log.event_type,
                "entity_type": log.entity_type,
                "entity_id": log.entity_id,
                "summary": log.summary,
                "metadata": log.metadata_json,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
        "event_types": all_types,
    }
