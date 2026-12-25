import os
import subprocess
import json
import uuid
from db import SessionLocal, UserCharacter, DesignProject

def run_blender_process(command, task_name):
    print(f"--- 开始子任务: {task_name} ---")
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=120)
        stdout = result.stdout
        stderr = result.stderr
        if result.returncode != 0 or "Error:" in stdout or "Traceback" in stdout or "Error:" in stderr or "Traceback" in stderr:
            error_message = f"failed with exit code {result.returncode}.\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}"
            raise RuntimeError(error_message)
        print(f"--- 子任务 {task_name} 成功, Blender输出: ---\n{stdout}\n---------------------------------")
        return "success"
    except Exception as e:
        print(f"--- 子任务 {task_name} 失败: {str(e)} ---")
        raise

def run_model_pipeline(task_id: str, user_id: int, gender: str, height: float, weight: float, nickname: str, chest_ratio: float, waist_ratio: float, thigh_ratio: float):
    # (这个函数的大部分逻辑不变，主要是最后保存到数据库时，增加了source_task_id)
    base_dir = "/root/model-server"
    timestamp = task_id # 使用task_id作为所有零件的唯一标识
    user_generated_dir = os.path.join(base_dir, "generated_models", f"{nickname}_models")
    task_status_dir = os.path.join(user_generated_dir, "tasks")
    os.makedirs(task_status_dir, exist_ok=True)
    status_file_path = os.path.join(task_status_dir, f"{task_id}.json")

    db = SessionLocal()
    try:
        # ... (阶段一：生成所有部件的代码保持完全不变) ...
        if gender == 'male':
            assets_dir = os.path.join(base_dir, "base_models", "male")
            parts_to_process = {"body": "base_male_model.glb", "shirt": "shirt_default.glb", "pants": "pant_default.glb"}
        else: # female
            assets_dir = os.path.join(base_dir, "base_models", "female")
            parts_to_process = {"body": "base_female_model.glb", "shirt": "sweatshirt_default.glb", "pants": "shorts_default.glb"}

        part_processor_script = os.path.join(base_dir, "process_single_part.py")
        part_output_paths = []
        for part_name, asset_filename in parts_to_process.items():
            input_path = os.path.join(assets_dir, asset_filename)
            output_filename = f"part_{part_name}_{timestamp}.glb"
            output_path = os.path.join(user_generated_dir, output_filename)
            part_output_paths.append(output_path)
            # intermediate_files.append(output_path) # 我们现在要保留它们
            command = ["blender", "--background", "--python", part_processor_script, "--", input_path, output_path, str(height), str(weight), str(chest_ratio), str(waist_ratio), str(thigh_ratio)]
            run_blender_process(command, f"scale_{part_name}")

        # ... (阶段二：合并所有部件的代码保持完全不变) ...
        final_output_filename = f"final_{timestamp}.glb"
        final_output_path = os.path.join(user_generated_dir, final_output_filename)
        merger_script_path = os.path.join(base_dir, "merge_parts.py")
        merge_command = ["blender", "--background", "--python", merger_script_path, "--", final_output_path] + part_output_paths
        run_blender_process(merge_command, "merge_all")

        # --- 变更：将新生成的模型信息，连同它的“零件来源ID”一起登记到数据库 ---
        print("--- [数据库] 开始登记新生成的人物模型 ---")
        relative_glb_url = f"/generated_models/{nickname}_models/{final_output_filename}"

        db.query(UserCharacter).filter(UserCharacter.user_id == user_id).update({"is_active": False})

        new_character = UserCharacter(
            user_id=user_id,
            character_name=f"我的模型-{height}cm-{weight}kg",
            glb_url=relative_glb_url,
            is_active=True,
            source_task_id=task_id # 记录零件来源
        )
        db.add(new_character)
        db.commit()
        print(f"--- [数据库] 新模型登记成功，ID: {new_character.id} ---")

        final_url = f"https://yiguiapp.xyz/models{relative_glb_url}"
        result_data = {"status": "completed", "url": final_url}

    except Exception as e:
        result_data = {"status": "failed", "error_message": str(e)}
        db.rollback()
    finally:
        db.close()

    with open(status_file_path, 'w') as f:
        json.dump(result_data, f)


def run_wear_item_pipeline(task_id: str, user_id: int, user_nickname: str, design_project_id: int):
    # --- 全新的“试穿”逻辑 ---
    base_dir = "/root/model-server"
    user_generated_dir = os.path.join(base_dir, "generated_models", f"{user_nickname}_models")
    task_status_dir = os.path.join(user_generated_dir, "tasks")
    os.makedirs(task_status_dir, exist_ok=True)
    status_file_path = os.path.join(task_status_dir, f"{task_id}.json")

    db = SessionLocal()
    try:
        # 1. 查找要试穿的新衣服
        design_project = db.query(DesignProject).filter(DesignProject.id == design_project_id).first()
        if not design_project or not design_project.glb_url:
            raise ValueError("找不到有效的设计项目或其模型文件。")
        new_clothing_path = design_project.glb_url
        clothing_type_key = design_project.base_model_key

        # 2. 查找用户当前激活的全身模型，并获取它的“零件来源ID”
        base_character = db.query(UserCharacter).filter(UserCharacter.user_id == user_id, UserCharacter.is_active == True).first()
        if not base_character or not base_character.source_task_id:
            raise ValueError("找不到带有效零件来源的基础人物模型。")
        source_task_id = base_character.source_task_id

        # 3. 根据零件来源ID和服装类型，智能决定要合并哪些旧零件
        parts_to_merge = []

        # 总是需要身体
        body_part_path = os.path.join(user_generated_dir, f"part_body_{source_task_id}.glb")
        parts_to_merge.append(body_part_path)

        # 判断是替换上衣还是下装
        if "shirt" in clothing_type_key or "sweatshirt" in clothing_type_key:
            # 穿上衣，保留旧裤子
            pants_part_path = os.path.join(user_generated_dir, f"part_pants_{source_task_id}.glb")
            parts_to_merge.append(pants_part_path)
            parts_to_merge.append(new_clothing_path) # 添加新上衣
        elif "pant" in clothing_type_key or "shorts" in clothing_type_key:
            # 穿裤子，保留旧上衣
            shirt_part_path = os.path.join(user_generated_dir, f"part_shirt_{source_task_id}.glb")
            parts_to_merge.append(shirt_part_path)
            parts_to_merge.append(new_clothing_path) # 添加新裤子
        else:
            raise ValueError("未知的服装类型，无法决定替换哪个部位。")

        # 4. 调用 merge_parts.py 进行“虚拟装配”
        final_output_filename = f"tryon_{uuid.uuid4()}.glb"
        final_output_path = os.path.join(user_generated_dir, final_output_filename)
        merger_script_path = os.path.join(base_dir, "merge_parts.py")
        merge_command = ["blender", "--background", "--python", merger_script_path, "--", final_output_path] + parts_to_merge
        run_blender_process(merge_command, f"wear_item_assembly_{design_project_id}")

        # 5. 将新生成的试穿模型作为新的活动模型存入数据库
        relative_glb_url = f"/generated_models/{user_nickname}_models/{final_output_filename}"
        db.query(UserCharacter).filter(UserCharacter.user_id == user_id).update({"is_active": False})
        new_character = UserCharacter(
            user_id=user_id,
            character_name=f"试穿-{design_project.project_name}",
            glb_url=relative_glb_url,
            is_active=True,
            source_task_id=task_id # 新的试穿模型，它的零件来源是这次试穿任务本身
        )
        db.add(new_character)
        db.commit()

        final_url = f"https://yiguiapp.xyz/models{new_character.glb_url}"
        result_data = {"status": "completed", "url": final_url}
        print(f"[{task_id}] 试穿流程成功完成。")

    except Exception as e:
        result_data = {"status": "failed", "error_message": str(e)}
        db.rollback()
    finally:
        db.close()

    with open(status_file_path, 'w') as f:
        json.dump(result_data, f)
