import bpy
op = bpy.context.active_operator

op.filepath = 'C:\\Data\\Documents\\'
op.types = {'MESH', 'DISPLAY', 'MORPHS', 'ARMATURE'}
op.scale = 1.0
op.clean_model = True
op.remove_doubles = False
op.fix_IK_links = False
op.apply_bone_fixed_axis = False
op.rename_bones = True
op.use_underscore = False
op.dictionary = 'DISABLED'
op.use_mipmap = True
op.sph_blend_factor = 1.0
op.spa_blend_factor = 1.0
op.log_level = 'DEBUG'
op.save_log = False
