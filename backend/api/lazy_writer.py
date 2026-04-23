"""
Lazy Writer API - 懒人一键写文 API 端点
"""
import asyncio
from fastapi import APIRouter, HTTPException
from typing import Dict

from models.schemas import (
    LazyWriteRequest,
    LazyWriteStatusResponse,
    LazyWriteTask,
    LazyWriteStatus,
)
from core.lazy_writer_agent import get_lazy_writer_agent

router = APIRouter()

# 内存存储任务状态
_lazy_write_tasks: Dict[str, LazyWriteTask] = {}


@router.post("/start", response_model=LazyWriteStatusResponse)
async def start_lazy_write(request: LazyWriteRequest):
    """启动懒人写文流程"""
    task = LazyWriteTask()
    _lazy_write_tasks[task.id] = task

    agent = get_lazy_writer_agent()

    # 后台运行任务
    async def run_task():
        try:
            def update_status(status: LazyWriteStatus, msg: str, prog: int):
                if task.id in _lazy_write_tasks:
                    _lazy_write_tasks[task.id].status = status
                    _lazy_write_tasks[task.id].message = msg
                    _lazy_write_tasks[task.id].progress = prog

            project = await agent.run_full_flow(
                request.topic,
                task.id,
                update_status,
                request.template_id,
                request.custom_prompt
            )
            if task.id in _lazy_write_tasks:
                _lazy_write_tasks[task.id].project_id = project.id
        except Exception as e:
            if task.id in _lazy_write_tasks:
                _lazy_write_tasks[task.id].status = LazyWriteStatus.FAILED
                _lazy_write_tasks[task.id].error = str(e)
                _lazy_write_tasks[task.id].message = f"失败: {str(e)}"

    asyncio.create_task(run_task())
    return LazyWriteStatusResponse(
        task_id=task.id,
        status=task.status,
        message=task.message,
        progress=task.progress
    )


@router.get("/status/{task_id}", response_model=LazyWriteStatusResponse)
async def get_lazy_write_status(task_id: str):
    """获取任务状态"""
    task = _lazy_write_tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return LazyWriteStatusResponse(
        task_id=task.id,
        status=task.status,
        message=task.message,
        progress=task.progress,
        project_id=task.project_id,
        error=task.error
    )
