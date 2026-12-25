from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Dict, Any, Literal, List, Optional
from datetime import datetime
import os

from db import get_db, DesignProject
from auth_middleware import get_current_user
from task_processor import generate_design_actor

router = APIRouter()

# --- 工具函数：将服务器物理路径转换为可访问的URL ---
def convert_path_to_url(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    if path.startswith("/root/design-server/generated_designs/"):
        relative_path = path.replace("/root/design-server/generated_designs/", "", 1)
        return f"https://yiguiapp.xyz/designs/{relative_path}"
    return None

# --- Pydantic 模型定义 ---
class DesignRequest(BaseModel):
    project_name: str = Field(..., example="我的红色短裤")
    base_model_key: Literal["shorts_female", "shirt_male", "pant_male", "sweatshirt_female"]
    design_type: Literal["color", "texture"]
    value: str

class DesignResponse(BaseModel):
    project_id: int
    message: str
    status: str

class UserProjectListItemResponse(BaseModel):
    project_id: int
    project_name: str
    status: str
    result_url: Optional[str] = None
    created_at: datetime
    # 新增这两个字段，供前端分类使用
    base_model_key: Optional[str] = None
    design_type: Optional[str] = None


# --- API 路由 ---
@router.post("/generate", response_model=DesignResponse, status_code=status.HTTP_202_ACCEPTED)
def generate_new_design(
    request: DesignRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    new_project = DesignProject(
        project_name=request.project_name,
        user_id=current_user["user_id"],
        base_model_key=request.base_model_key,
        design_type=request.design_type,
        design_value=request.value if request.design_type == "color" else "base64_texture",
        status='queued',
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    generate_design_actor.send(
        new_project.id,
        current_user["nickname"],
        request.base_model_key,
        request.design_type,
        request.value
    )

    return {
        "project_id": new_project.id,
        "message": "设计任务已成功接收并进入后台处理队列。",
        "status": "queued"
    }

@router.get("/my-projects", response_model=List[UserProjectListItemResponse])
def get_my_design_projects(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user_id = current_user["user_id"]
    projects = db.query(DesignProject).filter(DesignProject.user_id == user_id).order_by(DesignProject.created_at.desc()).all()

    response_items = []
    for p in projects:
        item = UserProjectListItemResponse(
            project_id=p.id,
            project_name=p.project_name,
            status=p.status,
            result_url=convert_path_to_url(p.glb_url),
            created_at=p.created_at,
            base_model_key=p.base_model_key, # 包含此字段
            design_type=p.design_type      # 包含此字段
        )
        response_items.append(item)
    return response_items

@router.get("/projects/{project_id}")
def get_project_status(
    project_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(DesignProject).filter(DesignProject.id == project_id, DesignProject.user_id == current_user["user_id"]).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="找不到该项目或无权访问")
    return {
        "project_id": project.id,
        "project_name": project.project_name,
        "base_model_key": project.base_model_key,
        "design_type": project.design_type,
        "status": project.status,
        "result_url": convert_path_to_url(project.glb_url),
        "error": project.error_message,
        "last_updated": project.updated_at
    }

@router.delete("/projects/{project_id}")
def delete_design_project(
    project_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除设计项目"""
    project = db.query(DesignProject).filter(
        DesignProject.id == project_id,
        DesignProject.user_id == current_user["user_id"]
    ).first()

    if not project:
        raise HTTPException(status_code=404, detail="项目不存在或无权访问")

    if project.glb_url and os.path.exists(project.glb_url):
        try:
            os.remove(project.glb_url)
            print(f"成功删除文件: {project.glb_url}")
        except Exception as e:
            print(f"删除文件失败: {e}")

    db.delete(project)
    db.commit()

    return {"message": "项目删除成功"}
