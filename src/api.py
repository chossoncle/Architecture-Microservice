from datetime import datetime
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import BaseModel


class Task(BaseModel):
    id : UUID
    description : str
    is_done : bool = False
    creation_date : datetime
    owner_id : str

class TaskCreate(BaseModel):
    description : str
    is_done : bool = False

class TaskUpdate(BaseModel):
    description : str
    is_done : bool

class TaskPatch(BaseModel):
    description : str | None = None
    is_done : bool | None = None

tasks: list[Task] = []

def list_tasks(user_id):
    return [task for task in tasks if task.owner_id == user_id]

def read_task(task_id: UUID, user_id: str):
    for task in tasks:
        if task.id == task_id and task.owner_id == user_id:
            return task
    raise HTTPException(status_code=404, detail="Task not found");

def create_task(task_in: TaskCreate, user_id: str):
    task_id = uuid4()
    created = datetime.now().astimezone()
    new_task = Task(
        id = task_id,
        description = task_in.description,
        is_done = task_in.is_done,
        creation_date = created,
        owner_id = user_id
    )
    tasks.append(new_task)
    return new_task

def put_task(task_id: UUID, task_in: TaskUpdate, user_id: str):
    for i, task in enumerate(tasks):
        if task.id == task_id and task.owner_id == user_id:
            break       
    else:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.is_done == True and task_in.is_done == False:
        raise HTTPException(status_code=409, detail="Cannot undo a completed task")
    if task_in.description is not None:
        task.description = task_in.description
    if task_in.is_done is not None:
        task.is_done = task_in.is_done
    return task

def patch_task(task_id: UUID, task_in: TaskPatch, user_id: str):
    for task in tasks:
        if task.id == task_id and task.owner_id == user_id:
            break
    else:
        raise HTTPException(status_code=404, detail="Task not found")
    update_data = task_in.model_dump(exclude_unset=True)
    if task.is_done and update_data.get("is_done") is False:
        raise HTTPException(status_code=409, detail="Cannot undo a completed task")
    if "description" in update_data and update_data["description"] is not None:
        task.description = update_data["description"]
    if "is_done" in update_data and update_data["is_done"] is not None:
        task.is_done = update_data["is_done"]
    return task

def delete_task(task_id: UUID, user_id: str):
    for task in tasks:
        if task.id == task_id and task.owner_id == user_id:
            tasks.remove(task)
            return
    raise HTTPException(status_code=404, detail="Task not found")









































# from enum import Enum
# from pydantic import BaseModel, Field
# from datetime import datetime
# from typing import Optional
# import uuid


# class TaskStatus(str, Enum):
#     TODO = "TODO"
#     IN_PROGRESS = "IN_PROGRESS"
#     DONE = "DONE"


# class TaskBase(BaseModel):
#     description: str = Field(..., min_length=1, max_length=500)


# class TaskCreate(TaskBase):
#     pass


# class TaskUpdate(BaseModel):
#     description: Optional[str] = Field(None, min_length=1, max_length=500)
#     status: Optional[TaskStatus] = None


# class TaskRead(TaskBase):
#     id: uuid.UUID
#     status: TaskStatus
#     created_at: datetime
#     updated_at: datetime

#     class Config:
#         from_attributes = True  # Permet de lire depuis un modèle SQLAlchemy