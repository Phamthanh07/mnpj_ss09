from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Any
from datetime import datetime, timezone

app = FastAPI(
    title="Team Task Manager API",
    version="1.0.0"
)

# ==========================
# In-memory Database
# ==========================

tasks_db = [
    {
        "id": 1,
        "title": "Thiet ke database Shop AI",
        "description": "Xay dung bang va toi uu index",
        "assignee": "QuyDev",
        "priority": 1,
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2,
        "title": "Code bo API Authen",
        "description": "Trien khai filter verify JWT token",
        "assignee": "FixerQ",
        "priority": 2,
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]

# ==========================
# Response Model
# ==========================

class APIResponse(BaseModel):
    statusCode: int
    message: str
    data: Optional[Any]
    error: Optional[Any]
    timestamp: str
    path: str


# ==========================
# Request Models
# ==========================

class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=1)
    assignee: str = Field(..., min_length=1)
    priority: int = Field(..., ge=1, le=5)

    @field_validator("assignee")
    @classmethod
    def strip_space(cls, value):
        return value.strip()


class TaskStatusUpdateSchema(BaseModel):
    status: str = Field(...)


# ==========================
# Helper Functions
# ==========================

def current_time():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def success_response(status_code, message, data, request: Request):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": None,
        "timestamp": current_time(),
        "path": request.url.path
    }


# ==========================
# Business Function
# ==========================

def calculate_team_metrics():

    total_tasks = len(tasks_db)

    completed_tasks = sum(
        1 for task in tasks_db if task["status"] == "done"
    )

    if total_tasks == 0:
        completion_rate = 0
    else:
        completion_rate = round(
            completed_tasks / total_tasks * 100,
            2
        )

    return (
        total_tasks,
        completed_tasks,
        completion_rate
    )


# ==========================
# GET ALL TASKS
# ==========================

@app.get("/tasks", response_model=APIResponse)
def get_all_tasks(request: Request, status: Optional[str] = None):

    if status:
        result = [
            task for task in tasks_db
            if task["status"] == status
        ]
    else:
        result = tasks_db

    return success_response(
        200,
        "Lấy danh sách công việc thành công!",
        result,
        request
    )


# ==========================
# CREATE TASK
# ==========================

@app.post("/tasks", response_model=APIResponse, status_code=201)
def create_task(
        task_in: TaskCreateSchema,
        request: Request
):

    for task in tasks_db:
        if task["title"] == task_in.title:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Lỗi: Tiêu đề công việc này đã tồn tại trong nhóm!",
                    "error": "ERR-TASK-01: Task conflict: Title field duplicates an existing record."
                }
            )

    new_id = max(
        [task["id"] for task in tasks_db],
        default=0
    ) + 1

    task = {
        "id": new_id,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": "todo",
        "created_at": current_time()
    }

    tasks_db.append(task)

    return success_response(
        201,
        "Khởi tạo công việc mới thành công!",
        task,
        request
    )


# ==========================
# UPDATE STATUS
# ==========================

@app.put("/tasks/{task_id}", response_model=APIResponse)
def update_task_status(
        task_id: int,
        status_in: TaskStatusUpdateSchema,
        request: Request
):

    for task in tasks_db:

        if task["id"] == task_id:

            if task["status"] == "done":
                raise HTTPException(
                    status_code=400,
                    detail={
                        "message": "Lỗi: Công việc đã hoàn thành, không thể cập nhật lại!",
                        "error": "ERR-TASK-04: Task already completed."
                    }
                )

            task["status"] = status_in.status

            return success_response(
                200,
                "Cập nhật tiến độ công việc thành công!",
                task,
                request
            )

    raise HTTPException(
        status_code=404,
        detail={
            "message": "Lỗi: Không tìm thấy công việc!",
            "error": "ERR-TASK-03: Task not found."
        }
    )


# ==========================
# DASHBOARD
# ==========================

@app.get("/tasks/analytics/dashboard", response_model=APIResponse)
def get_dashboard_analytics(request: Request):

    total, completed, rate = calculate_team_metrics()

    return success_response(
        200,
        "Lấy số liệu thống kê hiệu suất nhóm thành công!",
        {
            "total_tasks": total,
            "completed_tasks": completed,
            "completion_rate_percentage": rate
        },
        request
    )


# ==========================
# HTTPException Handler
# ==========================

@app.exception_handler(HTTPException)
async def http_exception_handler(
        request: Request,
        exc: HTTPException
):

    detail = exc.detail

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "statusCode": exc.status_code,
            "message": detail["message"],
            "data": None,
            "error": detail["error"],
            "timestamp": current_time(),
            "path": request.url.path
        }
    )


# ==========================
# Validation Handler
# ==========================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError
):

    return JSONResponse(
        status_code=422,
        content={
            "statusCode": 422,
            "message": "Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
            "data": None,
            "error": "ERR-VAL-422: Validation error at Request Body fields constraint layout.",
            "timestamp": current_time(),
            "path": request.url.path
        }
    )


# ==========================
# Global Exception Handler
# ==========================

@app.exception_handler(Exception)
async def global_exception_handler(
        request: Request,
        exc: Exception
):

    return JSONResponse(
        status_code=500,
        content={
            "statusCode": 500,
            "message": "Lỗi hệ thống!",
            "data": None,
            "error": "ERR-500: Internal Server Error",
            "timestamp": current_time(),
            "path": request.url.path
        }
    )