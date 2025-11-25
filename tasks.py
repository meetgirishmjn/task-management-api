from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from database import get_db
from models import Task as TaskModel
from schemas import TaskCreate, TaskUpdate, TaskResponse, TaskListResponse, Status

router = APIRouter(prefix="/tasks", tags=["tasks"])

# Create a new task
@router.post("", response_model=TaskResponse, status_code=201)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    """
    Create a new task
    
    - **title**: Task title (required, 1-255 characters)
    - **description**: Task description (optional, max 2000 characters)
    - **status**: Task status (one of 'submitted','in-progress','cancelled','completed')
    """
    data = task.dict()
    # convert enum to its value for DB storage
    if "status" in data and data["status"] is not None:
        data["status"] = data["status"].value
    db_task = TaskModel(**data)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


# Get all tasks with pagination
@router.get("", response_model=TaskListResponse)
def get_all_tasks(
    skip: int = Query(0, ge=0, description="Number of tasks to skip"),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of tasks to return"),
    status: Status = Query(None, description="Filter by status (submitted|in-progress|cancelled|completed)"),
    db: Session = Depends(get_db)
):
    """
    Get all tasks with optional filtering and pagination
    
    - **skip**: Number of tasks to skip (default: 0)
    - **limit**: Maximum number of tasks to return (default: 10, max: 100)
    - **completed**: Filter by completion status (optional)
    """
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


# Get a specific task by ID
@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    """Get a specific task by ID"""
    task = db.query(TaskModel).filter(TaskModel.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return task


# Update a task
@router.put("/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task: TaskUpdate, db: Session = Depends(get_db)):
    """
    Update a task
    
    - **title**: New task title (optional)
    - **description**: New task description (optional)
    - **status**: Update task status (optional)
    """
    db_task = db.query(TaskModel).filter(TaskModel.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    # Update only provided fields
    task_data = task.dict(exclude_unset=True)
    # convert Status enum to string value before updating DB
    if "status" in task_data and task_data["status"] is not None:
        task_data["status"] = task_data["status"].value
    for field, value in task_data.items():
        setattr(db_task, field, value)
    
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


# Partially update a task
@router.patch("/{task_id}", response_model=TaskResponse)
def partial_update_task(task_id: int, task: TaskUpdate, db: Session = Depends(get_db)):
    """Partially update a task (same as PUT)"""
    return update_task(task_id, task, db)


# Delete a task
@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """Delete a task by ID"""
    db_task = db.query(TaskModel).filter(TaskModel.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    db.delete(db_task)
    db.commit()
    return None


# Bulk delete tasks (delete all completed tasks)
@router.delete("/completed/all", status_code=200)
def delete_completed_tasks(db: Session = Depends(get_db)):
    """Delete all completed tasks"""
    deleted_count = db.query(TaskModel).filter(TaskModel.status == "completed").delete()
    db.commit()
    return {"message": f"Deleted {deleted_count} completed tasks"}


# Get task statistics
@router.get("/stats/summary", response_model=dict)
def get_task_stats(db: Session = Depends(get_db)):
    """Get task statistics"""
    total_tasks = db.query(TaskModel).count()
    completed_tasks = db.query(TaskModel).filter(TaskModel.status == "completed").count()
    pending_tasks = total_tasks - completed_tasks
    
    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
        "completion_percentage": round((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0, 2)
    }
