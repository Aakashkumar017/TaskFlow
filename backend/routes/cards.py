from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/cards", tags=["cards"])


@router.put("/{card_id}", response_model=schemas.CardOut)
def update_card(card_id: int, data: schemas.CardInput, db: Session = Depends(get_db)):
    card = crud.get_or_404(db, models.Card, card_id)
    return crud.update_item(db, card, data)


@router.put("/{card_id}/move", response_model=schemas.CardOut)
def move_card(card_id: int, move: schemas.CardMove, db: Session = Depends(get_db)):
    card = crud.get_or_404(db, models.Card, card_id)
    return crud.move_card(db, card, move)


@router.delete("/{card_id}", status_code=204)
def delete_card(card_id: int, db: Session = Depends(get_db)):
    crud.delete_card(db, crud.get_or_404(db, models.Card, card_id))
