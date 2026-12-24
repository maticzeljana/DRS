"""Poslovna logika komentara. Ne zna ništa o HTTP-u."""
from sqlalchemy import text as sql

from backend.bootstrap.extensions import db
from backend.infra.notifications.email import (
    EmailSubmissionError,
    send_email,
)
from backend.infra.persistence.models import User
from backend.infra.persistence.models.comment import Comment
from backend.services.ids import is_db_id

import logging

logger = logging.getLogger(__name__)

class CommentNotFound(Exception):
    pass


class NotCommentOwner(Exception):
    pass


class LocationNotFound(Exception):
    pass


def _location_with_author(location_id: int):
    """Naziv lokacije i podaci autora. Čita tabelu locations preko SQL-a,
    da ne bismo uvozile Jovanin model (dogovor tima)."""
    if not is_db_id(location_id):
        return None  # prevelik id: sigurno ne postoji, a u bazi bi izazvao 500
    return db.session.execute(
        sql(
            "SELECT l.name AS location_name, l.author_id, u.email AS author_email "
            "FROM locations l JOIN users u ON u.id = l.author_id WHERE l.id = :id"
        ),
        {"id": location_id},
    ).mappings().first()


def ensure_location_exists(location_id: int) -> None:
    """Baca LocationNotFound ako lokacija ne postoji. Ruta je zove PRE slanja slike,
    da neuspeo zahtev ne ostavi sliku u skladištu bez zapisa u bazi."""
    if _location_with_author(location_id) is None:
        raise LocationNotFound()


def _with_author_name(comment: Comment) -> Comment:
    user = db.session.get(User, comment.user_id)
    comment.author_name = f"{user.first_name} {user.last_name}" if user else "Nepoznat korisnik"
    return comment


def list_for_location(location_id: int) -> list[Comment]:
    # Jedan upit sa JOIN-om na users, umesto posebnog upita za svakog autora (N+1)
    rows = (
        db.session.query(Comment, User.first_name, User.last_name)
        .outerjoin(User, User.id == Comment.user_id)
        .filter(Comment.location_id == location_id)
        .order_by(Comment.created_at.desc(), Comment.id.desc())
        .all()
    )
    comments = []
    for comment, first_name, last_name in rows:
        comment.author_name = f"{first_name} {last_name}" if first_name else "Nepoznat korisnik"
        comments.append(comment)
    return comments


def create(user_id: int, location_id: int, data: dict, image_url: str | None = None) -> Comment:
    location = _location_with_author(location_id)
    if location is None:
        raise LocationNotFound()

    comment = Comment(user_id=user_id, location_id=location_id, image_url=image_url, **data)
    db.session.add(comment)
    db.session.commit()
    _with_author_name(comment)

    # Imejl autoru lokacije (ne šaljemo ako autor komentariše svoju lokaciju)
    if location["author_id"] != user_id:
        try:
            job_id = send_email(
                to=location["author_email"],
                subject=(
                    f"Novi komentar na lokaciji "
                    f"„{location['location_name']}“"
                ),
                body=(
                    f"Korisnik {comment.author_name} "
                    f"je ostavio komentar "
                    f"na vašoj lokaciji "
                    f"„{location['location_name']}“.\n\n"
                    f"{comment.title}\n{comment.text}"
                ),
            )

            logger.info(
                "Email posao %s za komentar %s",
                job_id,
                comment.id,
            )

        except EmailSubmissionError:
            logger.exception(
                "Slanje imejla nije pokrenuto "
                "za komentar %s",
                comment.id,
            )

    return comment


def delete(comment_id: int, user_id: int) -> None:
    comment = db.session.get(Comment, comment_id) if is_db_id(comment_id) else None
    if comment is None:
        raise CommentNotFound()
    if comment.user_id != user_id:
        raise NotCommentOwner()
    db.session.delete(comment)
    db.session.commit()
