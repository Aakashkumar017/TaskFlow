from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import ai_summary, crud, models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/boards", tags=["boards"])


@router.get("", response_model=list[schemas.BoardOut])
def list_boards(db: Session = Depends(get_db)):
    return crud.get_boards(db)


@router.post("", response_model=schemas.BoardDetail, status_code=201)
def create_board(data: schemas.BoardInput, db: Session = Depends(get_db)):
    return crud.create_board(db, data)


@router.get("/{board_id}", response_model=schemas.BoardDetail)
def read_board(board_id: int, db: Session = Depends(get_db)):
    return crud.get_or_404(db, models.Board, board_id)


@router.put("/{board_id}", response_model=schemas.BoardOut)
def update_board(board_id: int, data: schemas.BoardInput, db: Session = Depends(get_db)):
    board = crud.get_or_404(db, models.Board, board_id)
    return crud.update_item(db, board, data)


@router.delete("/{board_id}", status_code=204)
def delete_board(board_id: int, db: Session = Depends(get_db)):
    db.delete(crud.get_or_404(db, models.Board, board_id))
    db.commit()


@router.post("/{board_id}/lists", response_model=schemas.ListOut, status_code=201)
def create_list(board_id: int, data: schemas.ListInput, db: Session = Depends(get_db)):
    board = crud.get_or_404(db, models.Board, board_id)
    return crud.create_list(db, board, data)


@router.post("/{board_id}/summary", response_model=schemas.BoardSummary)
def summarise(board_id: int, db: Session = Depends(get_db)):
    board = crud.get_or_404(db, models.Board, board_id)
    return ai_summary.summarise_board(board)
