"""Database operations. Routes call these so they stay small."""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models, schemas

DEFAULT_LISTS = [("To Do", "todo"), ("In Progress", "in_progress"), ("Done", "done")]


def get_or_404(db: Session, model, item_id: int):
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"{model.__name__} not found")
    return item


def next_position(items) -> int:
    return max((item.position for item in items), default=-1) + 1


def renumber(items) -> None:
    """Keep positions as 0, 1, 2... with no gaps."""
    for position, item in enumerate(items):
        item.position = position


def get_boards(db: Session):
    return db.scalars(select(models.Board).order_by(models.Board.id)).all()


def create_board(db: Session, data: schemas.BoardInput):
    board = models.Board(**data.model_dump())
    board.lists = [
        models.TaskList(name=name, status=status, position=position)
        for position, (name, status) in enumerate(DEFAULT_LISTS)
    ]
    db.add(board)
    db.commit()
    return board


def create_list(db: Session, board: models.Board, data: schemas.ListInput):
    task_list = models.TaskList(**data.model_dump(), position=next_position(board.lists))
    board.lists.append(task_list)
    db.commit()
    return task_list


def create_card(db: Session, task_list: models.TaskList, data: schemas.CardInput):
    card = models.Card(**data.model_dump(), position=next_position(task_list.cards))
    task_list.cards.append(card)
    db.commit()
    return card


def update_item(db: Session, item, data):
    for field, value in data.model_dump().items():
        setattr(item, field, value)
    db.commit()
    return item


def delete_list(db: Session, task_list: models.TaskList):
    board = task_list.board
    board.lists.remove(task_list)  # delete-orphan removes it and its cards
    renumber(board.lists)
    db.commit()


def delete_card(db: Session, card: models.Card):
    task_list = card.task_list
    task_list.cards.remove(card)
    renumber(task_list.cards)
    db.commit()


def move_card(db: Session, card: models.Card, move: schemas.CardMove):
    source = card.task_list
    target = get_or_404(db, models.TaskList, move.list_id)
    if target.board_id != source.board_id:
        raise HTTPException(status_code=400, detail="Cards cannot move between boards")

    source_cards = [item for item in source.cards if item.id != card.id]
    target_cards = source_cards if target is source else list(target.cards)
    target_cards.insert(min(move.position, len(target_cards)), card)

    card.task_list = target
    renumber(source_cards)
    renumber(target_cards)
    db.commit()
    return card
