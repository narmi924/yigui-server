import bpy
import sys
import os

def paint_vertex_color_final(input_glb_path, object_name, hex_color, output_glb_path):
    """
    通过直接修改指定对象的顶点色来为其上色。
    这是针对Yigui项目模型的最终版上色脚本。
    """
    try:
        # --- 场景设置 ---
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete()

        # --- 导入GLB ---
        bpy.ops.import_scene.gltf(filepath=input_glb_path)
        print(f"成功导入 {os.path.basename(input_glb_path)}")

        # --- 1. 按名称精确查找目标对象 ---
        if object_name in bpy.data.objects:
            target_obj = bpy.data.objects[object_name]
            print(f"信息：已成功锁定目标对象 '{object_name}'")
        else:
            print(f"错误：在文件中找不到名为 '{object_name}' 的对象。")
            return False

        mesh = target_obj.data

        # --- 2. 获取活动的顶点色层 ---
        if not mesh.vertex_colors.active:
            print(f"错误：对象 '{object_name}' 没有活动的顶点色层可供绘制。")
            return False

        color_layer = mesh.vertex_colors.active.data

        # --- 3. 核心逻辑：遍历并设置颜色 ---
        # 将十六进制颜色转为Blender所需的RGBA格式 (0-1范围)
        hex_color = hex_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) / 255.0 for i in (0, 2, 4))
        new_color = (r, g, b, 1.0) # RGBA

        print(f"信息：开始将 {len(color_layer)} 个顶点的颜色设置为 {new_color}...")

        # 遍历所有顶点的颜色数据并直接赋值
        for vert_color in color_layer:
            vert_color.color = new_color

        print("信息：顶点颜色设置完成。")

        # --- 4. 导出最终的GLB ---
        # 确保只导出我们操作的这一个对象
        bpy.ops.object.select_all(action='DESELECT')
        target_obj.select_set(True)
        bpy.ops.export_scene.gltf(filepath=output_glb_path, use_selection=True, export_format='GLB')
        print(f"成功导出最终版GLB到 {output_glb_path}")
        return True

    except Exception as e:
        import traceback
        print(f"发生意外错误: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    argv = sys.argv
    # 注意：现在需要4个参数
    args = argv[argv.index("--") + 1:] if "--" in argv else []

    if len(args) != 4:
        print("\n使用方法: blender --background --python vertex_color_paint_final.py -- <输入_glb> <对象名> <十六进制颜色> <输出_glb>")
        sys.exit(1)

    input_path, obj_name, hex_val, output_path = args
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if not paint_vertex_color_final(input_path, obj_name, hex_val, output_path):
        sys.exit(1)
