from fastapi import FastAPI, HTTPException, status, Depends
from pydantic import BaseModel
from uuid import uuid4, UUID
from datetime import datetime
from .api import TaskCreate, TaskPatch, TaskUpdate, create_task, delete_task, list_tasks, patch_task, put_task, read_task
from .security import CurrentUser, get_current_user


app = FastAPI(dependencies=[Depends(get_current_user)])

@app.get("/tasks")
def list_tasks_endpoint(user: CurrentUser = Depends(get_current_user)):
    return list_tasks(user)

@app.get("/tasks/{task_id}")
def read_task_endpoint(task_id: UUID, user: CurrentUser = Depends(get_current_user)):
    return read_task(task_id, user)

@app.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task_endpoint(task_in: TaskCreate, user: CurrentUser = Depends(get_current_user)):
    return create_task(task_in, user)

@app.put("/tasks/{task_id}")
def put_task_endpoint(task_id: UUID, task_in: TaskUpdate, user: CurrentUser = Depends(get_current_user)):
    return put_task(task_id, task_in, user)


@app.patch("/tasks/{task_id}")
def patch_task_endpoint(task_id: UUID, task_in: TaskPatch, user: CurrentUser = Depends(get_current_user)):
    return patch_task(task_id, task_in, user) 


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task_endpoint(task_id: UUID, user: CurrentUser = Depends(get_current_user)):
    return delete_task(task_id, user)

