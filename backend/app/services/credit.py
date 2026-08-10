from fastapi import HTTPException, status
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import CreditTransaction, Organization


def apply_credit_transaction(
    db: Session,
    *,
    organization_id: str,
    amount: int,
    action_type: str,
    idempotency_key: str,
) -> CreditTransaction:
    existing = (
        db.query(CreditTransaction)
        .filter_by(organization_id=organization_id, idempotency_key=idempotency_key)
        .one_or_none()
    )
    if existing:
        return existing

    changed = db.execute(
        update(Organization)
        .where(
            Organization.id == organization_id,
            Organization.credit_balance + amount >= 0,
        )
        .values(credit_balance=Organization.credit_balance + amount)
    ).rowcount
    if changed != 1:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Insufficient credits.",
        )

    transaction = CreditTransaction(
        organization_id=organization_id,
        amount=amount,
        action_type=action_type,
        idempotency_key=idempotency_key,
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction
