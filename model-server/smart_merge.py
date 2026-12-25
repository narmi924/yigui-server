import bpy
import sys
import os

def smart_merge(base_character_path, new_clothing_path, clothing_type_key, output_path):
    print("--- [Smart Merger] 智能合并脚本启动 ---")

    # 清空场景
    bpy.ops.wm.read_homefile(use_empty=True)

    # 定义服装槽位映射
    SLOT_MAP = {
        "shirt": ["shirt", "sweatshirt"],
        "pants": ["pants", "shorts"]
    }

    # 确定要替换的槽位
    slot_to_replace = None
    if any(key in clothing_type_key for key in SLOT_MAP["shirt"]):
        slot_to_replace = "shirt"
    elif any(key in clothing_type_key for key in SLOT_MAP["pants"]):
        slot_to_replace = "pants"

    # --- 1. 导入基础人物模型 ---
    if os.path.exists(base_character_path):
        print(f"正在导入基础人物模型: {base_character_path}")
        bpy.ops.import_scene.gltf(filepath=base_character_path)
    else:
        print(f"错误: 基础人物模型文件不存在: {base_character_path}")
        sys.exit(1)

    # --- 2. 如果需要替换，则删除旧衣物 ---
    if slot_to_replace:
        keywords_to_delete = SLOT_MAP[slot_to_replace]
        object_to_delete = None
        for obj in bpy.context.scene.objects:
            if obj.type == 'MESH':
                obj_name_lower = obj.name.lower()
                if any(keyword in obj_name_lower for keyword in keywords_to_delete):
                    object_to_delete = obj
                    break

        if object_to_delete:
            print(f"找到并删除旧衣物: {object_to_delete.name}")
            bpy.data.objects.remove(object_to_delete, do_unlink=True)
        else:
            print(f"警告：在基础人物模型中未找到需要替换的旧 {slot_to_replace}。")

    # --- 3. 导入新设计的衣物 ---
    if os.path.exists(new_clothing_path):
        print(f"正在导入新设计的衣物: {new_clothing_path}")
        bpy.ops.import_scene.gltf(filepath=new_clothing_path)
    else:
        print(f"错误: 新设计的衣物文件不存在: {new_clothing_path}")
        sys.exit(1)

    # --- 4. 核心修正：更稳健的合并逻辑 ---
    meshes_to_join = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    final_object = None

    if len(meshes_to_join) > 0:
        # 1. 取消所有选择
        bpy.ops.object.select_all(action='DESELECT')

        # 2. 将第一个网格设为活动对象
        bpy.context.view_layer.objects.active = meshes_to_join[0]

        # 3. 选中所有需要合并的网格
        for obj in meshes_to_join:
            obj.select_set(True)

        # 4. 如果确实有多个网格，执行合并
        if len(meshes_to_join) > 1:
            bpy.ops.object.join()
            print("所有部件网格已成功合并。")

        # 5. 合并后的对象就是当前的活动对象
        final_object = bpy.context.active_object

    else:
        print("错误: 场景中没有可以合并或导出的网格对象。")
        sys.exit(1)

    # --- 5. 核心修正：更稳健的导出逻辑 ---
    if final_object:
        print(f"准备导出最终合并后的对象: {final_object.name}")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # 再次确保只有最终的对象被选中
        bpy.ops.object.select_all(action='DESELECT')
        final_object.select_set(True)

        bpy.ops.export_scene.gltf(filepath=output_path, export_format='GLB', use_selection=True)
        print(f"--- 试穿模型合并成功，导出到: {output_path} ---")
    else:
        print("错误：未能确定最终要导出的对象。")
        sys.exit(1)

if __name__ == "__main__":
    argv = sys.argv
    argv = argv[argv.index("--") + 1:]
    if len(argv) != 4:
        print("用法: ... smart_merge.py -- <基础人物模型路径> <新衣物路径> <衣物类型key> <输出路径>")
        sys.exit(1)
    smart_merge(argv[0], argv[1], argv[2], argv[3])
