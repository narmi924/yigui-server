from fastapi import FastAPI, BackgroundTasks, Depends
from fastapi.staticfiles import StaticFiles # <--- 新增导入
from pydantic import BaseModel
import uuid
import os
import json
from urllib.parse import unquote
from typing import Dict, Any

from model_utils import run_model_pipeline, run_wear_item_pipeline
from auth_middleware import get_current_user

app = FastAPI(title="Yigui Model Server v2.2 - With Static Files")

# --- 新增：挂载静态文件目录 ---
# 这会让所有对 /models/... 的请求，都去服务器的 /root/model-server/generated_models 文件夹下查找文件
GENERATED_MODELS_DIR = "generated_models"
os.makedirs(GENERATED_MODELS_DIR, exist_ok=True)
app.mount("/models", StaticFiles(directory=GENERATED_MODELS_DIR), name="models")
# --- 新增代码结束 ---


class ModelInput(BaseModel):
    gender: str
    height: float
    weight: float
    nickname: str
    chest_ratio: float = 1.0
    waist_ratio: float = 1.0
    thigh_ratio: float = 1.0

class WearItemRequest(BaseModel):
    design_project_id: int

@app.post("/generate")
async def generate_model_async(input: ModelInput, background_tasks: BackgroundTasks, current_user: Dict[str, Any] = Depends(get_current_user)):
    task_id = str(uuid.uuid4())
    background_tasks.add_task(
        run_model_pipeline,
        task_id=task_id,
        user_id=current_user["user_id"],
        gender=input.gender,
        height=input.height,
        weight=input.weight,
        nickname=current_user["nickname"],
        chest_ratio=input.chest_ratio,
        waist_ratio=input.waist_ratio,
        thigh_ratio=input.thigh_ratio
    )
    return {"task_id": task_id, "status": "processing"}

@app.post("/wear-item")
async def wear_item_async(request: WearItemRequest, background_tasks: BackgroundTasks, current_user: Dict[str, Any] = Depends(get_current_user)):
    task_id = str(uuid.uuid4())
    background_tasks.add_task(
        run_wear_item_pipeline,
        task_id=task_id,
        user_id=current_user["user_id"],
        user_nickname=current_user["nickname"],
        design_project_id=request.design_project_id
    )
    return {"task_id": task_id, "status": "processing"}

@app.get("/task_status/{nickname}/{task_id}")
def get_task_status(nickname: str, task_id: str):
    decoded_nickname = unquote(nickname)
    base_dir = "/root/model-server/generated_models"
    user_task_dir = os.path.join(base_dir, f"{decoded_nickname}_models", "tasks")
    status_file_path = os.path.join(user_task_dir, f"{task_id}.json")

    if not os.path.exists(status_file_path):
        return {"task_id": task_id, "status": "processing"}

    try:
        with open(status_file_path, 'r') as f:
            data = json.load(f)
        return data
    except Exception as e:
        return {"task_id": task_id, "status": "error", "detail": str(e)}
