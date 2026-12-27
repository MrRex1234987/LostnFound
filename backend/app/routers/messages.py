"""Report message board and owner claim-confirmation.

Any signed-in user can message the person who posted an item (to say "this is mine"), the owner
can reply, and the owner can then CONFIRM a claim. Confirming hands the item over and removes the
report automatically, together with its photos, messages, claims and history.
"""
from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.orm import joinedload

from ..deps import CurrentUser, DbSession
from ..models import (
    AuditLog, Claim, Feedback, Notification, ReportMessage, ReportStatus, ReportStatusHistory, User,
)
from ..notifications import notify
from ..schemas import ConfirmClaim, MessageCreate, MessageOut
from ..uploads import delete_file
from .reports import get_visible_report

router = APIRouter(tags=["messages"])


def msg_out(m: ReportMessage, user: User) -> MessageOut:
    return MessageOut(
        id=m.id, report_id=m.report_id, sender_id=m.sender_id, sender_name=m.sender.full_name,
        body=m.body, created_at=m.created_at, is_mine=(m.sender_id == user.id),
    )


@router.get("/reports/{report_id}/messages", response_model=list[MessageOut])
def list_messages(report_id: int, user: CurrentUser, db: DbSession):
    """The public board for one report. Visible to anyone who can see the report itself."""
    report = get_visible_report(db, report_id, user)
    rows = db.scalars(
        select(ReportMessage).where(ReportMessage.report_id == report.id)
        .options(joinedload(ReportMessage.sender))
        .order_by(ReportMessage.created_at.asc(), ReportMessage.id.asc())
    ).all()
    return [msg_out(m, user) for m in rows]


@router.post("/reports/{report_id}/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def post_message(report_id: int, data: MessageCreate, user: CurrentUser, db: DbSession):
    report = get_visible_report(db, report_id, user)
    if report.status != ReportStatus.open:
        raise HTTPException(status.HTTP_409_CONFLICT, "This report is no longer open for messages")

    msg = ReportMessage(report_id=report.id, sender_id=user.id, body=data.body)
    db.add(msg)
    if user.id != report.owner_id:
        notify(db, report.owner_id, f'New message on your report "{report.title}".', report.id)
    else:  # the owner replied: tell everyone who has written on this board
        others = db.scalars(select(ReportMessage.sender_id).where(
            ReportMessage.report_id == report.id, ReportMessage.sender_id != report.owner_id).distinct()).all()
        for sid in others:
            notify(db, sid, f'The owner replied on "{report.title}".', report.id)
    db.commit()
    db.refresh(msg)
    return msg_out(msg, user)


@router.post("/reports/{report_id}/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm_and_remove(report_id: int, data: ConfirmClaim, user: CurrentUser, db: DbSession):
    """The owner confirms a claim. The item is considered handed over, so the report and all of
    its data are deleted. Everyone who wrote on the board is notified (those notices have no
    report id, so they survive the deletion)."""
    report = get_visible_report(db, report_id, user)
    if report.owner_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the person who posted this item can confirm a claim")
    if report.status != ReportStatus.open:
        raise HTTPException(status.HTTP_409_CONFLICT, "Only an active report can be confirmed")

    title = report.title
    senders = set(db.scalars(select(ReportMessage.sender_id).where(
        ReportMessage.report_id == report.id, ReportMessage.sender_id != report.owner_id).distinct()).all())

    if data.claimant_id is not None:
        claimant = db.get(User, data.claimant_id)
        if claimant is not None:
            notify(db, claimant.id,
                   f'The owner confirmed your claim for "{title}". The item has been handed over '
                   "and the listing removed.", None)
            senders.discard(claimant.id)
    for sid in senders:
        notify(db, sid, f'"{title}" has been marked as returned by the owner and removed.', None)

    db.add(AuditLog(actor_id=user.id, action="report_confirmed_removed", detail=f"report {report.id}: {title}"))

    # SQLite does not enforce ON DELETE CASCADE, so remove dependent rows explicitly and in order.
    files = [img.file_path for img in report.images]
    claim_ids = db.scalars(select(Claim.id).where(Claim.report_id == report.id)).all()
    if claim_ids:
        db.execute(delete(Feedback).where(Feedback.claim_id.in_(claim_ids)))
        db.execute(delete(Claim).where(Claim.report_id == report.id))
    db.execute(delete(ReportStatusHistory).where(ReportStatusHistory.report_id == report.id))
    db.execute(delete(Notification).where(Notification.report_id == report.id))
    db.delete(report)  # messages, images and image blobs go with it (ORM cascade)
    db.commit()

    for name in files:  # remove any legacy on-disk photos after the database change succeeded
        delete_file(name)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
