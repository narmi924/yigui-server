import bpy
import sys
import os

def apply_texture_final(input_glb_path, object_name, texture_image_path, output_glb_path):
    """
    为指定对象自动创建UV，并应用外部图像作为纹理。
    """
    try:
        # --- 场景设置 ---
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete()

        # --- 导入GLB ---
        bpy.ops.import_scene.gltf(filepath=input_glb_path)
        print(f"成功导入 {os.path.basename(input_glb_path)}")

        # --- 1. 按名称精确查找目标对象 ---
        if object_name not in bpy.data.objects:
            print(f"错误：在文件中找不到名为 '{object_name}' 的对象。")
            return False
        target_obj = bpy.data.objects[object_name]
        print(f"信息：已成功锁定目标对象 '{object_name}'")

        # --- 2. 核心逻辑：自动UV展开 ---
        # 确保对象被选中并处于活动状态
        bpy.context.view_layer.objects.active = target_obj
        target_obj.select_set(True)
        # 进入编辑模式执行UV展开
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        # 使用智能UV投射，这是一个强大且通用的自动展开算法
        bpy.ops.uv.smart_project(angle_limit=66.0, island_margin=0.02)
        bpy.ops.object.mode_set(mode='OBJECT')
        print(f"信息：已为对象 '{object_name}' 自动创建UV图。")

        # --- 3. 加载并应用新的图像纹理 ---
        # 检查图片文件是否存在
        if not os.path.exists(texture_image_path):
            print(f"错误：找不到指定的纹理图片文件：{texture_image_path}")
            return False

        # 加载外部图片
        new_image = bpy.data.images.load(texture_image_path)
        print(f"信息：成功加载纹理图片 '{os.path.basename(texture_image_path)}'")

        # 获取对象的第一个材质
        if not target_obj.material_slots or not target_obj.material_slots[0].material:
             print(f"错误：对象 '{object_name}' 没有有效的材质。")
             return False
        mat = target_obj.material_slots[0].material

        # 确保材质使用节点
        mat.use_nodes = True
        nodes = mat.node_tree.nodes

        # 找到或创建一个图像纹理节点
        tex_image_node = next((n for n in nodes if n.type == 'TEX_IMAGE'), None)
        if not tex_image_node:
            tex_image_node = nodes.new(type='ShaderNodeTexImage')
            tex_image_node.location = (-200, 300) # 放置在节点编辑器中的位置

        # 将节点指向我们新加载的图片
        tex_image_node.image = new_image

        # 找到原理化BSDF节点
        principled_node = next((n for n in nodes if n.type in ['BSDF_PRINCIPLED']), None)
        if not principled_node:
             print(f"错误：在材质 '{mat.name}' 中找不到 '原理化 BSDF' 节点。")
             return False

        # 将图像纹理连接到基础色
        links = mat.node_tree.links
        links.new(tex_image_node.outputs['Color'], principled_node.inputs['Base Color'])
        print("信息：已将新纹理连接到材质的基础色。")

        # --- 4. 导出最终的GLB ---
        bpy.ops.export_scene.gltf(filepath=output_glb_path, use_selection=True, export_format='GLB')
        print(f"成功导出应用了新纹理的GLB到 {output_glb_path}")
        return True

    except Exception as e:
        import traceback
        print(f"发生意外错误: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else []

    if len(args) != 4:
        print("\n使用方法: blender --background --python apply_texture_final.py -- <输入_glb> <对象名> <纹理图片路径> <输出_glb>")
        sys.exit(1)

    input_path, obj_name, texture_path, output_path = args
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if not apply_texture_final(input_path, obj_name, texture_path, output_path):
        sys.exit(1)
