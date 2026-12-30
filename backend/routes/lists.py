from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/lists", tags=["lists"])


@router.put("/{list_id}", response_model=schemas.ListOut)
def update_list(list_id: int, data: schemas.ListInput, db: Session = Depends(get_db)):
    task_list = crud.get_or_404(db, models.TaskList, list_id)
    return crud.update_item(db, task_list, data)


@router.delete("/{list_id}", status_code=204)
def delete_list(list_id: int, db: Session = Depends(get_db)):
    crud.delete_list(db, crud.get_or_404(db, models.TaskList, list_id))


@router.post("/{list_id}/cards", response_model=schemas.CardOut, status_code=201)
def create_card(list_id: int, data: schemas.CardInput, db: Session = Depends(get_db)):
    task_list = crud.get_or_404(db, models.TaskList, list_id)
    return crud.create_card(db, task_list, data)
