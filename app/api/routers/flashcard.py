from fastapi import APIRouter, Depends, status, Header, HTTPException, Response, status
from sqlalchemy.orm import Session
from fastapi.responses import JSONResponse
from app.api.deps import get_current_user, get_redis
from app.core.database import get_db
from app.models.user import User
from app.schemas.flashcard import FlashcardCreate, FlashcardResponse, FlashcardUpdate
from app.services.flashcard_service import (
    create_flashcard,
    list_flashcards,
    update_flashcard,
    delete_flashcard,
)
import hashlib
import json
import redis

router = APIRouter(prefix="/flashcards", tags=["flashcards"])

@router.post("", response_model=FlashcardResponse, status_code=status.HTTP_201_CREATED)
def create_flashcard_item(
    flashcard: FlashcardCreate,
    current_user: User = Depends(get_current_user),
    db: Session=Depends(get_db),
    redis_client: redis.Redis | None=Depends(get_redis),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")
):
    return create_flashcard(
        payload=flashcard, 
        current_user=current_user,
        db=db, 
        redis_client=redis_client,
        idempotency_key=idempotency_key
    )

@router.get("", response_model=list[FlashcardResponse])
def list_flashcard_items(
    skip: int=0,
    limit: int=10,
    subject: str | None=None,
    keyword: str | None=None, 
    current_user: User = Depends(get_current_user),
    db: Session=Depends(get_db)
):
    return list_flashcards(
        current_user=current_user,
        db=db, 
        skip=skip,
        limit=limit,
        subject=subject,
        keyword=keyword
    )

@router.put("/{flashcard_id}", response_model=FlashcardResponse)
def update_flashcard_item(
    flashcard_id: int,
    flashcard_update: FlashcardUpdate,
    current_user: User=Depends(get_current_user),
    db: Session=Depends(get_db)
):
    return update_flashcard(
        flashcard_id=flashcard_id,
        payload=flashcard_update,
        current_user=current_user,
        db=db
    )

@router.delete("/{flashcard_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_flashcard_item(
    flashcard_id: int, 
    current_user: User=Depends(get_current_user),
    db: Session=Depends(get_db)
):
    return delete_flashcard(
        flashcard_id=flashcard_id,
        current_user=current_user,
        db=db
    )