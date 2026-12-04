from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ActivityLog, Household, HouseholdMember, SessionToken, User
from app.schemas import LoginRequest, PasswordChangeRequest, RegisterRequest, UserProfileUpdate
from app.security import (
    create_session,
    get_active_household_membership,
    get_current_user,
    hash_password,
    hash_token,
    verify_password,
)
from app.seed import seed_household_defaults


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _build_user_payload(user: User, db: Session, household_id: int | None = None) -> dict:
    memberships = db.query(HouseholdMember).filter(HouseholdMember.user_id == user.id).all()
    households_info = []
    for m in memberships:
        hh = db.query(Household).filter(Household.id == m.household_id).first()
        if hh:
            households_info.append({
                "id": hh.id,
                "name": hh.name,
                "role": m.role,
                "default_currency": hh.default_currency,
            })

    active_hh = None
    active_role = "member"
    if households_info:
        if household_id:
            for h in households_info:
                if h["id"] == household_id:
                    active_hh = h
                    active_role = h["role"]
                    break
        if not active_hh:
            active_hh = households_info[0]
            active_role = active_hh["role"]

    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "preferred_theme": user.preferred_theme,
        "currency": user.currency,
        "avatar_color": user.avatar_color,
        "active_household": active_hh,
        "active_role": active_role,
        "households": households_info,
    }


@router.get("/demo-accounts")
def get_demo_accounts():
    return {
        "accounts": [
            {"email": "maya@smartpantry.local", "role": "owner", "full_name": "Maya Nair", "hint": "Local Owner Demo"},
            {"email": "arjun@smartpantry.local", "role": "member", "full_name": "Arjun Rao", "hint": "Local Member Demo"},
        ],
        "note": "Demo accounts are seeded locally for evaluation. You may also register a brand-new household account.",
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user = User(
        email=payload.email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        preferred_theme="light",
        currency="USD",
        avatar_color="#183D32",
    )
    db.add(user)
    db.flush()

    hh_name = (payload.household_name or f"{user.full_name.split()[0]}'s Kitchen").strip()
    household = Household(
        name=hh_name,
        description="Personal household pantry workspace.",
        dietary_preferences=[],
        default_currency="USD",
        created_by=user.id,
    )
    db.add(household)
    db.flush()

    db.add(HouseholdMember(
        household_id=household.id,
        user_id=user.id,
        display_name=user.full_name,
        email=user.email,
        role="owner",
    ))
    db.commit()
    seed_household_defaults(db, household.id)

    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="household_created",
        entity_type="household",
        entity_id=household.id,
        summary=f"Registered account and created household '{hh_name}'",
    ))
    db.commit()

    token = create_session(db, user.id)
    return {"token": token, "user": _build_user_payload(user, db, household.id)}


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    token = create_session(db, user.id)
    return {"token": token, "user": _build_user_payload(user, db)}


@router.post("/logout")
def logout(
    authorization: str | None = Header(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if authorization and authorization.startswith("Bearer "):
        raw = authorization.removeprefix("Bearer ").strip()
        db.query(SessionToken).filter(SessionToken.token_hash == hash_token(raw)).delete()
        db.commit()
    return {"message": f"Signed out {user.full_name}."}


@router.get("/sessions")
def list_active_sessions(
    authorization: str | None = Header(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_hash = None
    if authorization and authorization.startswith("Bearer "):
        current_hash = hash_token(authorization.removeprefix("Bearer ").strip())

    now = datetime.now(timezone.utc)
    rows = (
        db.query(SessionToken)
        .filter(SessionToken.user_id == user.id)
        .order_by(SessionToken.created_at.desc())
        .all()
    )
    active = []
    for s in rows:
        exp = s.expires_at if s.expires_at.tzinfo else s.expires_at.replace(tzinfo=timezone.utc)
        if exp > now:
            active.append(
                {
                    "id": s.id,
                    "created_at": s.created_at.isoformat(),
                    "expires_at": exp.isoformat(),
                    "is_current": current_hash == s.token_hash,
                }
            )
    return {"active_sessions_count": len(active), "sessions": active}


@router.post("/logout-all")
def logout_all_sessions(
    keep_current: bool = False,
    authorization: str | None = Header(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(SessionToken).filter(SessionToken.user_id == user.id)
    if keep_current and authorization and authorization.startswith("Bearer "):
        current_hash = hash_token(authorization.removeprefix("Bearer ").strip())
        query = query.filter(SessionToken.token_hash != current_hash)

    revoked_count = query.delete(synchronize_session=False)
    db.commit()
    return {
        "revoked_count": int(revoked_count),
        "message": f"Signed out {revoked_count} active session(s).",
    }


@router.get("/me")
def get_me(
    household_id: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if household_id is not None:
        get_active_household_membership(user, db, household_id)
    return _build_user_payload(user, db, household_id)


@router.patch("/profile")
def update_profile(
    payload: UserProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
        db.query(HouseholdMember).filter(HouseholdMember.user_id == user.id).update(
            {"display_name": user.full_name}
        )
    if payload.preferred_theme is not None:
        user.preferred_theme = payload.preferred_theme
    if payload.currency is not None:
        user.currency = payload.currency.upper()
    if payload.avatar_color is not None:
        user.avatar_color = payload.avatar_color
    db.commit()
    db.refresh(user)
    return _build_user_payload(user, db)


@router.post("/password")
def change_password(
    payload: PasswordChangeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully."}
