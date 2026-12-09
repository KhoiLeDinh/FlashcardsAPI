from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from app.core.security import encode_text, decode_text
from app.core.idempotency import hash_payload, IdempotencyGuard
from app.models.flashcards import Flashcard
from app.models.user import User
from app.schemas.flashcard import FlashcardCreate, FlashcardResponse, FlashcardUpdate
import json
import redis
from app.core.redis import redis_client

CACHE_TTL_SECONDS = 30

def _build_flashcard_cache_key(
        user_id: int,
        skip: int, 
        limit: int,
        subject: str | None = None,
        keyword: str | None=None
):
    sj = subject.strip().lower() if subject else ""
    kw = keyword.strip().lower() if keyword else ""
    return f"flashcard:user:{user_id}:skip:{skip}:limit:{limit}:subject:{sj}:keyword:{kw}"

def _get_cached_flashcard(cache_key: str):
    try:
        raw = redis_client.get(cache_key)
        if not raw:
            return None
        data = json.loads(raw)
        return [FlashcardResponse.model_validate(item) for item in data]
    except redis.RedisError:
        return None

def _set_cache_flashcard(cache_key: str, flashcards: list[FlashcardResponse]):
    try:
        payload = json.dumps([item.model_dump(mode="json") for item in flashcards])
        redis_client.setex(cache_key, CACHE_TTL_SECONDS, payload)
    except redis.RedisError:
        return None

def _invalidate_flashcard_cache(user_id: int, client: redis.Redis):
    try:
        pattern = f"flashcard:user:{user_id}*"
        keys = list(redis_client.scan_iter(match=pattern))
        if keys:
            redis_client.delete(keys)
    except redis.RedisError:
        pass

def _to_flashcard_response(flashcard: Flashcard):
    return FlashcardResponse(
        id = flashcard.id,
        user_id = flashcard.user_id,
        subject = flashcard.subject,
        title = decode_text(flashcard.title),
        content = decode_text(flashcard.content)
    )

def _get_owned_flashcard(flashcard_id: int, current_user: User, db: Session):
    flashcard = db.query(Flashcard).filter(Flashcard.id == flashcard_id, Flashcard.user_id == current_user.id).first()
    if flashcard is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return flashcard

def _persist_flashcard_in_db(payload: FlashcardCreate, current_user: User, db: Session):
    flashcard = Flashcard(
        subject=payload.subject,
        title=encode_text(payload.title),
        content=encode_text(payload.content),
        user_id=current_user.id
    )
    db.add(flashcard)
    db.commit()
    db.refresh(flashcard)
    return flashcard

def create_flashcard(payload: FlashcardCreate, 
                     current_user: User, 
                     db: Session, 
                     redis_client: redis.Redis,
                     idempotency_key: str | None = None):
    if not idempotency_key:
        created = _persist_flashcard_in_db(payload=payload, current_user=current_user, db=db)
        _invalidate_flashcard_cache(current_user.id, client=redis_client)
        return _to_flashcard_response(created)

    payload_hash = hash_payload(payload.model_dump(mode="json"))
    redis_key=f"idem:post_flashcard:{current_user.id}:{idempotency_key}"

    guard = IdempotencyGuard(
        redis_client=redis_client,
        redis_key=redis_key,
        payload_hash=payload_hash
    )

    replayed = guard.begin()
    if replayed is not None:
        return replayed

    try:
        created = _persist_flashcard_in_db(payload=payload, current_user=current_user, db=db)
    except Exception:
        db.rollback()
        guard.release()
        raise

    _invalidate_flashcard_cache(current_user.id, client=redis_client)
    body = _to_flashcard_response(created).model_dump(mode="json")
    guard.save_result(status_code=status.HTTP_201_CREATED, body=body)
    return JSONResponse(status_code=status.HTTP_201_CREATED, content=body)

def list_flashcards(
        current_user: User,
        db: Session, 
        skip: int = 0, 
        limit: int = 20,
        subject: str | None = None,
        keyword: str | None = None
        ):
    cache_key = _build_flashcard_cache_key(
        user_id=current_user.id,
        skip=skip,
        limit=limit,
        subject=subject,
        keyword=keyword
    )
    cached = _get_cached_flashcard(cache_key)
    if cached is not None:
        return cached

    query = db.query(Flashcard).filter(Flashcard.user_id==current_user.id)
    flashcards = query.offset(skip).limit(limit).all()
    result: list[FlashcardResponse] = []

    for flashcard in flashcards:
        sj = flashcard.subject.lower() if flashcard.subject else ""
        decoded_title = decode_text(flashcard.title) 
        decoded_content = decode_text(flashcard.content)

        if subject is not None and sj != subject.strip().lower():
            continue

        if keyword is not None:
            kw = keyword.strip().lower()
            if kw not in decoded_title.lower() and kw not in decoded_content.lower():
                continue

        result.append(FlashcardResponse(
            id=flashcard.id,
            user_id=flashcard.user_id,
            subject=flashcard.subject, 
            title=decoded_title,
            content = decoded_content
        ))

    _set_cache_flashcard(cache_key, result)
    return result

def update_flashcard(
        flashcard_id: int, 
        payload: FlashcardUpdate, 
        current_user: User, 
        db: Session
):
    flashcard = _get_owned_flashcard(flashcard_id=flashcard_id, current_user=current_user, db=db)

    if payload.subject is not None:
        flashcard.subject = payload.subject 
    if payload.title is not None:
        flashcard.title = encode_text(payload.title)
    if payload.content is not None:
        flashcard.content = encode_text(payload.content)

    db.commit()
    db.refresh(flashcard)
    _invalidate_flashcard_cache(current_user.id, client=redis_client)
    return _to_flashcard_response(flashcard)

def delete_flashcard(
        flashcard_id: int, 
        current_user: User, 
        db: Session
):
    flashcard = _get_owned_flashcard(flashcard_id=flashcard_id, current_user=current_user, db=db)
    db.delete(flashcard)
    db.commit()

    _invalidate_flashcard_cache(current_user.id, client=redis_client)