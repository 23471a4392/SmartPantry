from collections import Counter
import csv
from datetime import date, datetime, time, timezone
import io
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ActivityLog, User
from app.security import get_active_household_membership, get_current_user


router = APIRouter(prefix="/api/activity", tags=["Activity History"])


def _filtered_activity_query(
    db: Session,
    household_id: int,
    search: str,
    event_type: str,
    date_from: date | None,
    date_to: date | None,
):
    query = db.query(ActivityLog).filter(ActivityLog.household_id == household_id)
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
    return query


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
    query = _filtered_activity_query(db, household.id, search, event_type, date_from, date_to)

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


@router.get("/stats")
def get_activity_stats(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Aggregate activity counts by event type and actor."""
    household, _ = get_active_household_membership(user, db, household_id)
    logs = db.query(ActivityLog).filter(ActivityLog.household_id == household.id).all()
    by_event = Counter(log.event_type for log in logs)
    by_actor = Counter(log.actor_name for log in logs)
    return {
        "total_events": len(logs),
        "by_event_type": [{"event_type": k, "count": v} for k, v in by_event.most_common()],
        "by_actor": [{"actor_name": k, "count": v} for k, v in by_actor.most_common()],
    }


@router.get("/export/csv")
def export_activity_csv(
    search: str = Query(default=""),
    event_type: str = Query(default="All"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export filtered activity history as CSV."""
    household, _ = get_active_household_membership(user, db, household_id)
    query = _filtered_activity_query(db, household.id, search, event_type, date_from, date_to)
    logs = query.order_by(ActivityLog.created_at.desc()).limit(500).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["timestamp", "actor", "event_type", "entity_type", "summary"])
    for log in logs:
        writer.writerow([log.created_at.isoformat(), log.actor_name, log.event_type, log.entity_type, log.summary])

    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="smartpantry_activity_history.csv"'},
    )
