from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ActivityLog, GroceryItem, GroceryList, Ingredient, InventoryTransaction, User
from app.schemas import GroceryItemCreate, GroceryItemUpdate, GroceryListCreate
from app.security import get_active_household_membership, get_current_user
from app.services.intelligence import compute_smart_grocery_suggestions, estimate_item_value, normalize_ingredient_name


router = APIRouter(prefix="/api/grocery", tags=["Grocery Management"])


def _serialize_item(item: GroceryItem) -> dict:
    return {
        "id": item.id,
        "grocery_list_id": item.grocery_list_id,
        "name": item.name,
        "category": item.category,
        "quantity": item.quantity,
        "unit": item.unit,
        "estimated_price": item.estimated_price,
        "purchased": item.purchased,
        "purchased_at": item.purchased_at.isoformat() if item.purchased_at else None,
        "purchase_count": item.purchase_count,
        "source_type": item.source_type,
        "source_ref": item.source_ref,
        "notes": item.notes,
        "created_at": item.created_at.isoformat(),
    }


@router.get("/lists")
def list_grocery_lists(
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    lists = db.query(GroceryList).filter(GroceryList.household_id == household.id).order_by(GroceryList.id.asc()).all()
    if not lists:
        default_list = GroceryList(household_id=household.id, name="Weekly Household Groceries", is_active=True)
        db.add(default_list)
        db.commit()
        db.refresh(default_list)
        lists = [default_list]
    return {
        "lists": [
            {
                "id": lst.id,
                "name": lst.name,
                "is_active": lst.is_active,
                "item_count": len([i for i in lst.items if not i.purchased]),
                "purchased_count": len([i for i in lst.items if i.purchased]),
            }
            for lst in lists
        ]
    }


@router.post("/lists", status_code=status.HTTP_201_CREATED)
def create_grocery_list(
    payload: GroceryListCreate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    glist = GroceryList(household_id=household.id, name=payload.name.strip(), is_active=True)
    db.add(glist)
    db.flush()
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="grocery_list_created",
        entity_type="grocery_list",
        entity_id=glist.id,
        summary=f"Created grocery list '{glist.name}'",
    ))
    db.commit()
    db.refresh(glist)
    return {"id": glist.id, "name": glist.name, "is_active": glist.is_active}


@router.patch("/lists/{list_id}")
def rename_grocery_list(
    list_id: int,
    payload: GroceryListCreate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    glist = db.query(GroceryList).filter(
        GroceryList.id == list_id,
        GroceryList.household_id == household.id,
    ).first()
    if not glist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grocery list not found.")
    glist.name = payload.name.strip()
    db.commit()
    db.refresh(glist)
    return {"id": glist.id, "name": glist.name, "is_active": glist.is_active}


@router.post("/lists/{list_id}/duplicate", status_code=status.HTTP_201_CREATED)
def duplicate_grocery_list(
    list_id: int,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Clone an existing grocery list along with all unpurchased items."""
    household, _ = get_active_household_membership(user, db, household_id)
    src = db.query(GroceryList).filter(
        GroceryList.id == list_id,
        GroceryList.household_id == household.id,
    ).first()
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grocery list not found.")

    clone = GroceryList(household_id=household.id, name=f"{src.name} (Copy)", is_active=True)
    db.add(clone)
    db.flush()

    pending = db.query(GroceryItem).filter(
        GroceryItem.grocery_list_id == src.id,
        GroceryItem.purchased == False,  # noqa: E712
    ).all()
    for item in pending:
        db.add(GroceryItem(
            grocery_list_id=clone.id,
            household_id=household.id,
            name=item.name,
            normalized_name=item.normalized_name,
            category=item.category,
            quantity=item.quantity,
            unit=item.unit,
            estimated_price=item.estimated_price,
            source_type=item.source_type,
            source_ref=f"Copied from {src.name}",
            notes=item.notes,
        ))
    db.commit()
    db.refresh(clone)
    return {"id": clone.id, "name": clone.name, "copied_items": len(pending)}


@router.delete("/lists/{list_id}")
def delete_grocery_list(
    list_id: int,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    total_lists = db.query(GroceryList).filter(GroceryList.household_id == household.id).count()
    if total_lists <= 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete the only shopping list.")
    glist = db.query(GroceryList).filter(
        GroceryList.id == list_id,
        GroceryList.household_id == household.id,
    ).first()
    if not glist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grocery list not found.")
    name = glist.name
    db.delete(glist)
    db.commit()
    return {"message": f"Deleted grocery list '{name}'."}


@router.get("/items")
def list_grocery_items(
    grocery_list_id: int | None = Query(default=None),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    active_list = None
    if grocery_list_id:
        active_list = db.query(GroceryList).filter(
            GroceryList.id == grocery_list_id,
            GroceryList.household_id == household.id,
        ).first()
    if not active_list:
        active_list = db.query(GroceryList).filter(GroceryList.household_id == household.id).order_by(GroceryList.id.asc()).first()
    if not active_list:
        active_list = GroceryList(household_id=household.id, name="Weekly Household Groceries", is_active=True)
        db.add(active_list)
        db.commit()
        db.refresh(active_list)

    items = (
        db.query(GroceryItem)
        .filter(GroceryItem.grocery_list_id == active_list.id)
        .order_by(GroceryItem.purchased.asc(), GroceryItem.category.asc(), GroceryItem.created_at.desc())
        .all()
    )

    pending_total = round(sum(i.estimated_price for i in items if not i.purchased), 2)
    purchased_total = round(sum(i.estimated_price for i in items if i.purchased), 2)

    frequently_purchased = (
        db.query(GroceryItem)
        .filter(GroceryItem.household_id == household.id, GroceryItem.purchase_count >= 1)
        .order_by(GroceryItem.purchase_count.desc())
        .limit(10)
        .all()
    )
    purchase_history = (
        db.query(GroceryItem)
        .filter(GroceryItem.household_id == household.id, GroceryItem.purchased == True)  # noqa: E712
        .order_by(GroceryItem.purchased_at.desc().nullslast())
        .limit(20)
        .all()
    )

    suggestions = compute_smart_grocery_suggestions(db, household.id, active_list.id)

    return {
        "list": {"id": active_list.id, "name": active_list.name},
        "items": [_serialize_item(i) for i in items],
        "summary": {
            "pending_count": sum(1 for i in items if not i.purchased),
            "purchased_count": sum(1 for i in items if i.purchased),
            "estimated_pending_cost": pending_total,
            "estimated_purchased_cost": purchased_total,
        },
        "frequently_purchased": [_serialize_item(i) for i in frequently_purchased],
        "purchase_history": [_serialize_item(i) for i in purchase_history],
        "smart_suggestions": suggestions,
    }


@router.post("/items/add-frequent")
def add_frequent_items_to_list(
    limit: int = Query(default=3, ge=1, le=10),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Queue top frequently purchased items not already pending on the active list."""
    household, _ = get_active_household_membership(user, db, household_id)
    active_list = db.query(GroceryList).filter(GroceryList.household_id == household.id).order_by(GroceryList.id.asc()).first()
    if not active_list:
        active_list = GroceryList(household_id=household.id, name="Weekly Household Groceries", is_active=True)
        db.add(active_list)
        db.flush()

    pending_norms = {
        i.normalized_name
        for i in db.query(GroceryItem).filter(
            GroceryItem.grocery_list_id == active_list.id,
            GroceryItem.purchased == False,  # noqa: E712
        ).all()
    }
    freq_rows = (
        db.query(GroceryItem)
        .filter(GroceryItem.household_id == household.id, GroceryItem.purchase_count >= 1)
        .order_by(GroceryItem.purchase_count.desc())
        .all()
    )
    added = 0
    for row in freq_rows:
        if row.normalized_name in pending_norms:
            continue
        pending_norms.add(row.normalized_name)
        db.add(GroceryItem(
            grocery_list_id=active_list.id,
            household_id=household.id,
            name=row.name,
            normalized_name=row.normalized_name,
            category=row.category,
            quantity=row.quantity,
            unit=row.unit,
            estimated_price=row.estimated_price,
            source_type="frequent",
            source_ref=f"Purchased {row.purchase_count}x previously",
        ))
        added += 1
        if added >= limit:
            break
    db.commit()
    return {"added_count": added, "message": f"Added {added} frequent item(s) to {active_list.name}."}


@router.post("/items", status_code=status.HTTP_201_CREATED)
def add_grocery_item(
    payload: GroceryItemCreate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    glist = None
    if payload.grocery_list_id:
        glist = db.query(GroceryList).filter(
            GroceryList.id == payload.grocery_list_id,
            GroceryList.household_id == household.id,
        ).first()
    if not glist:
        glist = db.query(GroceryList).filter(GroceryList.household_id == household.id).order_by(GroceryList.id.asc()).first()
    if not glist:
        glist = GroceryList(household_id=household.id, name="Weekly Household Groceries", is_active=True)
        db.add(glist)
        db.flush()

    norm = normalize_ingredient_name(payload.name)
    # Prevent duplicate unpurchased entries by merging cleanly
    existing = db.query(GroceryItem).filter(
        GroceryItem.grocery_list_id == glist.id,
        GroceryItem.normalized_name == norm,
        GroceryItem.purchased == False,  # noqa: E712
    ).first()
    if existing and existing.unit.lower() == payload.unit.strip().lower():
        existing.quantity = round(existing.quantity + payload.quantity, 2)
        if payload.estimated_price > 0:
            existing.estimated_price = round(existing.estimated_price + payload.estimated_price, 2)
        else:
            existing.estimated_price = estimate_item_value(existing.quantity, existing.unit, existing.category, 0.0)
        existing.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(existing)
        return {"item": _serialize_item(existing), "merged": True}

    est_price = payload.estimated_price if payload.estimated_price > 0 else estimate_item_value(
        payload.quantity, payload.unit, payload.category, 0.0
    )
    item = GroceryItem(
        grocery_list_id=glist.id,
        household_id=household.id,
        name=payload.name.strip(),
        normalized_name=norm,
        category=payload.category.strip() or "Other",
        quantity=payload.quantity,
        unit=payload.unit.strip(),
        estimated_price=est_price,
        purchased=False,
        source_type=payload.source_type,
        source_ref=payload.source_ref,
        notes=payload.notes.strip(),
    )
    db.add(item)
    db.flush()
    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="grocery_item_added",
        entity_type="grocery_item",
        entity_id=item.id,
        summary=f"Added {item.quantity:g} {item.unit} {item.name} to grocery list",
    ))
    db.commit()
    db.refresh(item)
    return {"item": _serialize_item(item), "merged": False}


def _stock_item_to_pantry(
    db: Session,
    household_id: int,
    item: GroceryItem,
    user: User,
    now: datetime,
    expiry_date: date | None = None,
    storage_location: str = "Pantry shelf",
) -> int:
    """Add or merge a purchased grocery item into active household pantry stock."""
    pantry_match = db.query(Ingredient).filter(
        Ingredient.household_id == household_id,
        Ingredient.normalized_name == item.normalized_name,
        Ingredient.status == "available",
    ).first()
    if pantry_match and pantry_match.unit.lower() == item.unit.lower():
        pantry_match.quantity = round(pantry_match.quantity + item.quantity, 3)
        pantry_match.purchase_date = date.today()
        if expiry_date:
            pantry_match.expiry_date = expiry_date
        pantry_match.updated_at = now
        ing_id = pantry_match.id
    else:
        new_ing = Ingredient(
            household_id=household_id,
            name=item.name,
            normalized_name=item.normalized_name,
            category=item.category,
            quantity=item.quantity,
            unit=item.unit,
            min_quantity=1.0,
            purchase_date=date.today(),
            expiry_date=expiry_date,
            storage_location=storage_location,
            estimated_unit_price=round(item.estimated_price / max(item.quantity, 1), 2),
            status="available",
        )
        db.add(new_ing)
        db.flush()
        ing_id = new_ing.id

    db.add(InventoryTransaction(
        household_id=household_id,
        ingredient_id=ing_id,
        ingredient_name=item.name,
        category=item.category,
        action="restocked",
        quantity_delta=item.quantity,
        unit=item.unit,
        estimated_value=item.estimated_price,
        reason="Moved from purchased grocery list",
        performed_by=user.full_name,
    ))
    return ing_id


@router.patch("/items/{item_id}")
def update_grocery_item(
    item_id: int,
    payload: GroceryItemUpdate,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    item = db.query(GroceryItem).filter(
        GroceryItem.id == item_id,
        GroceryItem.household_id == household.id,
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grocery item not found.")

    was_purchased = item.purchased
    updates = payload.model_dump(exclude_unset=True, exclude={"add_to_pantry", "expiry_date", "storage_location"})
    for field, val in updates.items():
        if field == "name" and val is not None:
            item.name = val.strip()
            item.normalized_name = normalize_ingredient_name(item.name)
        elif isinstance(val, str):
            setattr(item, field, val.strip())
        else:
            setattr(item, field, val)

    now = datetime.now(timezone.utc)
    if payload.purchased is True and not was_purchased:
        item.purchased_at = now
        item.purchase_count = item.purchase_count + 1
        db.add(ActivityLog(
            household_id=household.id,
            user_id=user.id,
            actor_name=user.full_name,
            event_type="grocery_purchased",
            entity_type="grocery_item",
            entity_id=item.id,
            summary=f"Purchased {item.quantity:g} {item.unit} of {item.name}",
            metadata_json={"estimated_price": item.estimated_price},
        ))

        if payload.add_to_pantry:
            _stock_item_to_pantry(
                db,
                household.id,
                item,
                user,
                now,
                expiry_date=payload.expiry_date,
                storage_location=payload.storage_location,
            )

    item.updated_at = now
    db.commit()
    db.refresh(item)
    return _serialize_item(item)


@router.post("/lists/{list_id}/stock-purchased")
def stock_all_purchased_to_pantry(
    list_id: int,
    clear_after_stock: bool = Query(default=True),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    glist = db.query(GroceryList).filter(
        GroceryList.id == list_id,
        GroceryList.household_id == household.id,
    ).first()
    if not glist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grocery list not found.")

    purchased_items = db.query(GroceryItem).filter(
        GroceryItem.grocery_list_id == glist.id,
        GroceryItem.purchased == True,  # noqa: E712
    ).all()
    if not purchased_items:
        return {"message": "No purchased items to move to pantry.", "stocked_count": 0}

    now = datetime.now(timezone.utc)
    for item in purchased_items:
        _stock_item_to_pantry(db, household.id, item, user, now)
        if clear_after_stock:
            db.delete(item)

    db.add(ActivityLog(
        household_id=household.id,
        user_id=user.id,
        actor_name=user.full_name,
        event_type="grocery_batch_stocked",
        entity_type="grocery_list",
        entity_id=glist.id,
        summary=f"Moved {len(purchased_items)} purchased items from '{glist.name}' into pantry",
    ))
    db.commit()
    return {
        "message": f"Stocked {len(purchased_items)} purchased item(s) into pantry.",
        "stocked_count": len(purchased_items),
    }


@router.delete("/lists/{list_id}/clear-purchased")
def clear_purchased_items(
    list_id: int,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    glist = db.query(GroceryList).filter(
        GroceryList.id == list_id,
        GroceryList.household_id == household.id,
    ).first()
    if not glist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grocery list not found.")

    deleted_count = (
        db.query(GroceryItem)
        .filter(
            GroceryItem.grocery_list_id == glist.id,
            GroceryItem.purchased == True,  # noqa: E712
        )
        .delete()
    )
    db.commit()
    return {"message": f"Cleared {deleted_count} purchased item(s) from checklist.", "cleared_count": deleted_count}


@router.delete("/items/{item_id}")
def delete_grocery_item(
    item_id: int,
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household, _ = get_active_household_membership(user, db, household_id)
    item = db.query(GroceryItem).filter(
        GroceryItem.id == item_id,
        GroceryItem.household_id == household.id,
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grocery item not found.")
    name = item.name
    db.delete(item)
    db.commit()
    return {"message": f"Removed {name} from grocery list."}


@router.get("/export/markdown")
def export_grocery_markdown(
    grocery_list_id: int | None = Query(default=None),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export active grocery checklist as grouped GitHub-flavored Markdown."""
    household, _ = get_active_household_membership(user, db, household_id)
    active_list = None
    if grocery_list_id:
        active_list = db.query(GroceryList).filter(
            GroceryList.id == grocery_list_id,
            GroceryList.household_id == household.id,
        ).first()
    if not active_list:
        active_list = db.query(GroceryList).filter(GroceryList.household_id == household.id).order_by(GroceryList.id.asc()).first()
    if not active_list:
        return Response(content="# Grocery List\n\nNo items yet.\n", media_type="text/markdown")

    items = db.query(GroceryItem).filter(GroceryItem.grocery_list_id == active_list.id).order_by(GroceryItem.category.asc()).all()
    lines = [f"# {active_list.name}", ""]
    by_cat: dict[str, list[GroceryItem]] = {}
    for it in items:
        by_cat.setdefault(it.category, []).append(it)
    for cat in sorted(by_cat.keys()):
        lines.append(f"## {cat}")
        for it in by_cat[cat]:
            mark = "x" if it.purchased else " "
            lines.append(f"- [{mark}] {it.name} ({it.quantity:g} {it.unit})")
        lines.append("")
    return Response(content="\n".join(lines), media_type="text/markdown")


@router.get("/estimate-breakdown")
def get_grocery_estimate_breakdown(
    grocery_list_id: int | None = Query(default=None),
    household_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return estimated pending and purchased grocery spend grouped by category."""
    household, _ = get_active_household_membership(user, db, household_id)
    query = db.query(GroceryItem).filter(GroceryItem.household_id == household.id)
    if grocery_list_id:
        query = query.filter(GroceryItem.grocery_list_id == grocery_list_id)
    items = query.all()

    by_cat: dict[str, dict] = {}
    for item in items:
        entry = by_cat.setdefault(
            item.category,
            {"category": item.category, "pending_count": 0, "pending_cost": 0.0, "purchased_cost": 0.0},
        )
        if item.purchased:
            entry["purchased_cost"] = round(entry["purchased_cost"] + item.estimated_price, 2)
        else:
            entry["pending_count"] += 1
            entry["pending_cost"] = round(entry["pending_cost"] + item.estimated_price, 2)

    categories = sorted(by_cat.values(), key=lambda x: x["pending_cost"] + x["purchased_cost"], reverse=True)
    return {"categories": categories}
