from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from database import get_db
from models import Task as TaskModel
from schemas import TaskBase, TaskUpdate, TaskResponse, TaskListResponse, Status

router = APIRouter(prefix="/tasks", tags=["tasks"])

@router.post("", response_model=TaskResponse, status_code=201)
def create_task(task: TaskBase, db: Session = Depends(get_db)):
    data = task.dict()
    
    if "status" in data and data["status"] is not None:
        data["status"] = data["status"].value
    db_task = TaskModel(**data)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@router.get("", response_model=TaskListResponse)
def get_all_tasks(
    skip: int = Query(0, ge=0, description="Number of tasks to skip"),
    limit: int = Query(10, ge=1, le=100, description="Number of tasks to return"),
    status: Status = Query(None, description="Filter by status"),
    db: Session = Depends(get_db)
):
   
    query = db.query(TaskModel).order_by(desc(TaskModel.created_at))
    
    if status is not None:
        # compare against the enum value (string)
        query = query.filter(TaskModel.status == status.value)
    
    total = query.count()
    tasks = query.offset(skip).limit(limit).all()
    
    return TaskListResponse(
        tasks=tasks,
        total=total,
        page=skip // limit + 1,
        page_size=limit
    )


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(TaskModel).filter(TaskModel.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return task


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task: TaskUpdate, db: Session = Depends(get_db)):
    db_task = db.query(TaskModel).filter(TaskModel.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    task_data = task.dict(exclude_unset=True)
  
    if "status" in task_data and task_data["status"] is not None:
        task_data["status"] = task_data["status"].value
    for field, value in task_data.items():
        setattr(db_task, field, value)
    
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@router.patch("/{task_id}", response_model=TaskResponse)
def partial_update_task(task_id: int, task: TaskUpdate, db: Session = Depends(get_db)):
    return update_task(task_id, task, db)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    db_task = db.query(TaskModel).filter(TaskModel.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    db.delete(db_task)
    db.commit()
    return None
