bl_info = {
	"name": "GIF to PES",
	"category": "Import-Export",
	"author": "MFG",
	"version": (0, 0, 4),
	"blender": (2, 79, 0),
}

#from .PIL import Image

#from . import pyvips

#__import__('')
from typing import List

import bmesh
import bpy, bpy_extras, builtins, pickle, os.path, subprocess, subprocess

#from . import 

#GifImagePlugin.LOADING_STRATEGY = GifImagePlugin.LoadingStrategy.RGB_ALWAYS

'''
logfile = open('gif_debug.txt', 'w', encoding='utf-16')

def print(*args):
    builtins.print(args, file=logfile)
    logfile.flush()
'''

class GIF_Scene_Panel(bpy.types.Panel):
	bl_label = "GIF to PES"
	bl_space_type = "PROPERTIES"
	bl_region_type = "WINDOW"
	bl_context = "scene"
	
	@classmethod
	def poll(cls, context):
		return context.scene != None
	
	def draw(self, context):
		scene = context.scene
		
		mainColumn = self.layout.column()
		importRow = mainColumn.row()
		buttonColumn = importRow.column()
		buttonColumn.operator(GIF_Scene_Python_Path.bl_idname)
		buttonColumn.operator(GIF_Scene_Import.bl_idname)
		#buttonColumn.operator(FMDL_Scene_Panel_FMDL_Compose.bl_idname)

python_path = None
cfg_dir = __path__[0]+'\\_prefs\\'
cfg_path = cfg_dir+'GIFtoPES.cfg'

def VerifyPython(path=None):
	global python_path
	result = 0
	if path == None:
		if os.path.isfile(cfg_path):
			cfg = open(cfg_path, 'r', encoding='utf-16')
			path = cfg.readline().replace('\n', '').replace('\r', '')
			cfg.close()
		else:
			return -2
	if os.path.isfile(path):
		version = subprocess.check_output([path, '--version']).decode('utf-8').replace('\n', '').replace('\r', '') #type: List[str]
		print('[GIFtoPES]', version)
		version = version.split('.')
		
		if version[0].endswith('Python 3') and int(version[1]) >= 9:
			result = 1
			if python_path != path:
				python_path = path
				if not os.path.isdir(cfg_dir):
					os.makedirs(cfg_dir)
				cfg = open(cfg_path, 'w', encoding='utf-16')
				cfg.write(path)
				cfg.close()
			# install the pillow==10.0.0 and numpy dependencies
			subprocess.run([python_path, '-m', 'pip', 'install', 'pillow==10.0.0', 'numpy'], cwd=os.path.dirname(os.path.realpath(__file__)))
		elif version[0].find('Python') > -1:
			result = -1
	return result

class GIF_Scene_Python_Path(bpy.types.Operator, bpy_extras.io_utils.ImportHelper):
	"""Locate a Python 3.9+ executable file"""
	bl_idname = "import_scene.python"
	bl_label = "Locate Python 3.9+"

	import_label = "Python 3.9+ (.exe)"
	
	filename_ext = ".exe"
	filter_glob = bpy.props.StringProperty(default="python*.exe", options={'HIDDEN'})

	def invoke(self, context, event):
		return bpy_extras.io_utils.ImportHelper.invoke(self, context, event)
	
	def execute(self, context):
		verified = VerifyPython(self.filepath)
		if verified == 1:
			return {"FINISHED"}
		elif verified == -1:
			self.report({"WARNING"}, "Python version incorrect")
		elif verified == -2:
			self.report({"WARNING"}, "Please locate a Python 3.9+ executable")
		else:
			self.report({"WARNING"}, "Invalid executable")
		return {"CANCELLED"}

def GIF_Scene_Python_Path_MenuItem(self, context):
	self.layout.operator(GIF_Scene_Python_Path.bl_idname, text=GIF_Scene_Python_Path.import_label)

def Get_GIF_Props(filename):
	gif_props_file = open(filename+'.pkl', 'rb')
	gif_props = pickle.load(gif_props_file)
	gif_props_file.close()
	os.remove(filename+'.pkl')
	return gif_props

def createMaterial(filename, gif_props, mesh, obj):
	#mat = bpy.data.materials.new(filename)

	material = bpy.data.materials.new(os.path.basename(filename))
	obj.data.materials.append(material)

	material.use_transparency = True

	material.fmdl_material_shader = "fox3dfw_constant_srgb_ndr_uvscroll"
	material.fmdl_material_technique = "fox3DFW_ConstantSRGB_NDR_UVScroll"
	
	material.fmdl_alpha_flags = 48
	material.fmdl_shadow_flags = 5
	material.fmdl_material_antiblur = True
	
	parameters = [
		['MatParamIndex_0', 0, 0, 0, 0],
		['UV0_Speed_U', 0, 0, 0, 0],
		['UV0_Speed_V', 1/gif_props['total_duration'], 0, 0, 0],
		['Offset', 0, 0, 0, 0]
	]

	for parameter in parameters:
		blenderParameter = material.fmdl_material_parameters.add()
		blenderParameter.name = parameter[0]
		blenderParameter.parameters = parameter[1:]

	return material

def createTexture(filename, gif_props):
	texturename = os.path.splitext(os.path.basename(filename))[0]+'.uvscroll.png'
	blenderImage = bpy.data.images.new(texturename, width = gif_props['texture_width'], height = gif_props['texture_height'])
	blenderImage.source = 'FILE'
	blenderImage.colorspace_settings.name = 'sRGB'
	role = 'Base_Tex_SRGB'
	textureName = "[%s] %s" % (role, texturename)

	blenderTexture = bpy.data.textures.new(textureName, type = 'IMAGE')
	blenderTexture.image = blenderImage
	blenderTexture.use_alpha = True
	
	blenderTexture.fmdl_texture_filename = texturename
	blenderTexture.fmdl_texture_directory = '/Assets/pes16/model/character/boots/k0000/'
	blenderTexture.fmdl_texture_role = role

	blenderTexture.image.filepath = filename+'.uvscroll.png'
	blenderTexture.image.reload()

	return blenderTexture

def createTextureSlot(blenderMaterial, blenderTexture):
	blenderTextureSlot = blenderMaterial.texture_slots.add()
	blenderTextureSlot.texture = blenderTexture
	blenderTextureSlot.texture_coords = 'UV'
	blenderTextureSlot.uv_layer = 'UVMap'
	
	if blenderTexture.fmdl_texture_role == 'Base_Tex_SRGB' or blenderTexture.fmdl_texture_role == 'Base_Tex_LIN':
		blenderTextureSlot.use_map_diffuse = True
		blenderTextureSlot.use_map_color_diffuse = True
		blenderTextureSlot.use_map_alpha = True
		blenderTextureSlot.use = True
	else:
		blenderTextureSlot.use = False
	
	return blenderTextureSlot

def createMesh(filename, gif_props):
	# make mesh
	vertices = []
	edges = []
	faces = []

	mesh_height = 1.8
	mesh_width = mesh_height/gif_props['height']*gif_props['width']
	mesh_x_offset = mesh_width/2
	pixel_width = mesh_width/gif_props['width']
	for z in range(0, gif_props['height'] + 1):
		for x in range(0, gif_props['width'] + 1):
			px_x = -mesh_x_offset + x*pixel_width
			px_z = mesh_height - z*pixel_width
			vertices.append((px_x, 0, px_z))
	for z in range(0, gif_props['height']):
		for x in range(0, gif_props['width']):
			v0 = x + z*(gif_props['width']+1)
			v1 = v0+1
			v2 = x + (z+1)*(gif_props['width']+1)
			v3 = v2+1
			faces.append([v0, v2, v3, v1])
	
	gif_name = os.path.basename(filename)
	mesh = bpy.data.meshes.new(gif_name)
	mesh.from_pydata(vertices, edges, faces)
	mesh.update()

	# make object from mesh
	obj = bpy.data.objects.new(gif_name, mesh)
	obj.data.fmdl_high_precision_uvs = True
	bpy.context.scene.objects.link(obj)
	
	#mesh.uv_texture_add(name='uv_map')
	bpy.context.scene.objects.active = obj
	uv_map = mesh.uv_textures.new(name='UVMap')
	mesh.uv_textures.active = uv_map

	bm = bmesh.new()
	bm.from_mesh(mesh)
	uv_layer = bm.loops.layers.uv.verify()
	bm.faces.layers.tex.verify()

	v = 1 - 1/gif_props['height']/2
	bm.faces.ensure_lookup_table()
	for fi in range(len(bm.faces)):
		f = bm.faces[fi]
		for l in f.loops:
			luv = l[uv_layer]
			u = (fi + 0.5)/(gif_props['width']*gif_props['height'])
			'''for j in range(0,4):
				f.uv.append((u, v))'''
			luv.uv = (u,v)
	
	bm.to_mesh(mesh)

	material = createMaterial(filename, gif_props, mesh, obj)
	texture = createTexture(filename, gif_props)
	createTextureSlot(material, texture)

	for uv_face in obj.data.uv_textures.active.data:
		uv_face.image = texture.image

	#mesh.data.materials[0] = mat

	'''# make collection
	/*new_collection = bpy.data.collections.new(gif_name)
	bpy.context.scene.collection.children.link(new_collection)
	# add object to scene collection
	new_collection.objects.link(new_object)'''

class GIF_Scene_Import(bpy.types.Operator, bpy_extras.io_utils.ImportHelper):
	"""Load a GIF file"""
	bl_idname = "import_scene.gif"
	bl_label = "Import GIF"
	bl_options = {'REGISTER', 'UNDO'}

	import_label = "GIF (.gif)"
	
	filename_ext = ".gif"
	filter_glob = bpy.props.StringProperty(default="*.gif", options={'HIDDEN'})
	
	def invoke(self, context, event):
		return bpy_extras.io_utils.ImportHelper.invoke(self, context, event)
	
	def execute(self, context):
		filename = self.filepath
		#PIL method
		#gif = Image.open(filename)
		#hasAlpha = "transparency" in gif.info
		#out = Image.new('RGBA', (gif.width*gif.height, gif.n_frames))

		'''#pyvips method
		gif = pyvips.Image.new_from_file(filename)
		gif.

		out.save(filename+'.uvscroll.png')'''
		
		verified = VerifyPython()
		if(verified == 1):
			status = subprocess.run([python_path, '-m', 'PIL10_wrapper', filename], cwd=os.path.dirname(os.path.realpath(__file__)) )
			if status.returncode == 0:
				gif_props = Get_GIF_Props(filename)
				mesh = createMesh(filename, gif_props)
				return {'FINISHED'}
			else:
				raise RuntimeError(status.stderr)
		elif verified == -1:
			self.report({"WARNING"}, "Python version incorrect")
		elif verified == -2:
			self.report({"WARNING"}, "Please locate a Python 3.9+ executable")
		else:
			self.report({"WARNING"}, "Invalid executable")
		return {"CANCELLED"}

def GIF_Scene_Import_MenuItem(self, context):
	self.layout.operator(GIF_Scene_Import.bl_idname, text=GIF_Scene_Import.import_label)

'''class GIFtoPES(bpy.types.Operator):
	"""Convert a GIF into a UV scroll animated mesh for PES"""
	bl_idname = "object.gif_to_pes"
	bl_label = "PESify a GIF"
	bl_options = {'REGISTER', 'UNDO'}

	def execute(self, context):
		doTheThing(context)

		return {'FINISHED'}'''

classes = [
	GIF_Scene_Panel,
	GIF_Scene_Import,
	GIF_Scene_Python_Path
]

def register():
	for c in classes:
		bpy.utils.register_class(c)
	bpy.types.INFO_MT_file_import.append(GIF_Scene_Import_MenuItem)
	bpy.types.INFO_MT_file_import.append(GIF_Scene_Python_Path_MenuItem)

def unregister():
	for c in classes:
		bpy.utils.unregister_class(c)
	bpy.types.INFO_MT_file_import.remove(GIF_Scene_Import_MenuItem)
	bpy.types.INFO_MT_file_import.remove(GIF_Scene_Python_Path_MenuItem)

if __name__ == "__main__":
	register()

