import dramatiq
import subprocess
import os
import uuid
import base64
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from db import SessionLocal, DesignProject

# ... (日志和Broker配置保持不变) ...
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
from dramatiq.brokers.redis import RedisBroker
redis_broker = RedisBroker(host="localhost", port=6379)
dramatiq.set_broker(redis_broker)

# --- 服务器上的固定路径和配置 ---
BLENDER_EXECUTABLE = "/opt/blender-3.6.5-linux-x64/blender"
BASE_MODELS_DIR = "/root/design-server/base_models"
BLENDER_SCRIPTS_DIR = "/root/design-server/blender_scripts"
GENERATED_DESIGNS_DIR = "/root/design-server/generated_designs"
TEMP_TEXTURES_DIR = os.path.join(GENERATED_DESIGNS_DIR, "temp_textures")
os.makedirs(GENERATED_DESIGNS_DIR, exist_ok=True)
os.makedirs(TEMP_TEXTURES_DIR, exist_ok=True)

# ... (BASE_MODEL_FILES 和 OBJECT_NAMES 字典保持不变) ...
BASE_MODEL_FILES = {
    "shorts_female": "shorts_default.glb", "shirt_male": "shirt_default.glb",
    "pant_male": "pant_default.glb", "sweatshirt_female": "sweatshirt_default.glb",
}
OBJECT_NAMES = {
    "shorts_female": "F_MED_Tie_Dye_Fashion_LOD0.002", "shirt_male": "shirt",
    "pant_male": "pant", "sweatshirt_female": "F_MED_Tie_Dye_Fashion_LOD0.001",
}


@dramatiq.actor(time_limit=300000, max_retries=0)
# <--- 变更1：在函数签名中增加 user_nickname 参数
def generate_design_actor(project_id: int, user_nickname: str, base_model_key: str, design_type: str, value: str):
    db: Session = SessionLocal()
    project = db.query(DesignProject).filter(DesignProject.id == project_id).first()
    if not project:
        logger.error(f"任务错误：找不到项目ID {project_id}")
        return

    temp_texture_path = None
    try:
        project.status = 'processing'
        db.commit()

        # <--- 变更2：根据用户名创建专属文件夹
        user_specific_dir_name = f"{user_nickname}_designs"
        user_output_dir = os.path.join(GENERATED_DESIGNS_DIR, user_specific_dir_name)
        os.makedirs(user_output_dir, exist_ok=True)

        input_glb_path = os.path.join(BASE_MODELS_DIR, BASE_MODEL_FILES[base_model_key])
        object_name = OBJECT_NAMES[base_model_key]
        output_filename = f"{uuid.uuid4()}.glb"
        # <--- 变更3：将输出路径指向用户专属文件夹
        output_glb_path = os.path.join(user_output_dir, output_filename)

        cmd = [BLENDER_EXECUTABLE, "--background", "--python"]

        if design_type == "color":
            script_path = os.path.join(BLENDER_SCRIPTS_DIR, "vertex_color_paint_final.py")
            cmd.extend([script_path, "--", input_glb_path, object_name, value.lstrip('#'), output_glb_path])

        elif design_type == "texture":
            script_path = os.path.join(BLENDER_SCRIPTS_DIR, "apply_texture_final.py")
            img_data = base64.b64decode(value)
            temp_texture_filename = f"{uuid.uuid4()}.png"
            temp_texture_path = os.path.join(TEMP_TEXTURES_DIR, temp_texture_filename)
            with open(temp_texture_path, "wb") as f:
                f.write(img_data)
            cmd.extend([script_path, "--", input_glb_path, object_name, temp_texture_path, output_glb_path])

        logger.info(f"执行命令: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=240)
        logger.info(f"Blender脚本输出:\n{result.stdout}")

        project.status = 'completed'

        # 保存完整的、绝对的物理文件路径
        project.glb_url = output_glb_path
        project.updated_at = datetime.utcnow()
        db.commit()

    except Exception as e:
        project.status = 'failed'
        error_output = e.stderr if hasattr(e, 'stderr') else str(e)
        project.error_message = error_output
        logger.error(f"任务 {project_id} 执行失败: {error_output}")
        db.commit()
    finally:
        if temp_texture_path and os.path.exists(temp_texture_path):
            os.remove(temp_texture_path)
        db.close()
