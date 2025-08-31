bl_info = {
    "name": "GIF to PES",
    "category": "Import-Export",
    "author": "MFG",
    "version": (0, 0, 4),
    "blender": (2, 79, 0),
}

from typing import List

import bmesh
import bpy, bpy_extras, builtins, pickle, os.path, subprocess, subprocess

from . import gif

from struct import *
import zlib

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
        ['UV0_Speed_V', 1/(gif_props[3][2]/1000), 0, 0, 0],
        ['Offset', 0, 0, 0, 0]
    ]

    for parameter in parameters:
        blenderParameter = material.fmdl_material_parameters.add()
        blenderParameter.name = parameter[0]
        blenderParameter.parameters = parameter[1:]

    return material

def createTexture(filename, gif_props):
    texturename = os.path.splitext(os.path.basename(filename))[0]+'.uvscroll.png'
    blenderImage = bpy.data.images.new(texturename, width = len(gif_props[2]), height = len(gif_props[1]))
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

#I separated this into its own function because of a perceived performance improvement. Not sure if real but it lives here now
#I guess it also makes makepng() a bit neater
def makepngdata(gct, idata, frame, dupes, details, lcts):
    pngdata = pack("B", 0) #Initialize the variable to store the PNG data
    if(lcts[frame] == 0):
        #Go through whole frame
        for j in range(len(idata[0])):
            #If pixel is in dupes it needs to be written to file
            if(dupes[idata[-1][j]] == j):
                pngdata += pack("B", gct[idata[frame][j]][0])
                pngdata += pack("B", gct[idata[frame][j]][1])
                pngdata += pack("B", gct[idata[frame][j]][2])
                #Handle transparency, a pixel is transparent if Transparency Flag is set and the pixel's index == Transparency Index
                if(details[3] == 1 and idata[frame][j] == details[4]):
                    pngdata += pack("B", 0)
                else:
                    pngdata += pack("B", 255)
    else:
        for j in range(len(idata[0])):
            #If pixel is in dupes it needs to be written to file
            if(dupes[idata[-1][j]] == j):
                pngdata += pack("B", lcts[frame][idata[frame][j]][0])
                pngdata += pack("B", lcts[frame][idata[frame][j]][1])
                pngdata += pack("B", lcts[frame][idata[frame][j]][2])
                #Handle transparency, a pixel is transparent if Transparency Flag is set and the pixel's index == Transparency Index
                if(details[3] == 1 and idata[frame][j] == details[4]):
                    pngdata += pack("B", 0)
                else:
                    pngdata += pack("B", 255)
    return pngdata
    

#Generate a UVScroll texture in PNG form from the image data, comparison list and filename we've figured out during parse()
def makepng(gct, idata, fn, dupes, details, lcts):
    png = open(fn + ".uvscroll.png", "wb") #Open file for writing
    png.write(pack(">I", 0x89504e47)) #Write the PNG header
    png.write(pack(">I", 0x0d0a1a0a)) #In two parts
    
    #IHDR
    png.write(pack(">I", 0x0000000d)) #Length, can use magic
    ihdr = pack("4s", b"IHDR") #Chunk type, can use magic
    ihdr += pack(">I", len(dupes)) #Image width
    ihdr += pack(">I", len(idata)-1) #Image height
    ihdr += pack("B", 8) #Bit depth
    ihdr += pack("B", 6) #Colour type
    ihdr += pack("B", 0) #Compression method
    ihdr += pack("B", 0) #Filter method
    ihdr += pack("B", 0) #Interlace method
    crc = zlib.crc32(ihdr) #Calculate CRC
    png.write(ihdr) #Write header to file
    png.write(pack(">I", crc)) #Write CRC to file
    
    
    compressor = zlib.compressobj(8) #Create compressor object, this might perform better than just plain adding to cdata?
    cdata = b"" #Initialize variable to store the compressed data
    #Go through the whole image
    for i in range(len(idata)-1):
        print("Scanline " + str(i) + " ...") #Keep track of which scanline we're on, mostly debugging/performance monitoring
        frame = makepngdata(gct, idata, i, dupes, details, lcts) #Generate PNG pixel data one frame at a time
        cdata += compressor.compress(frame) #Store compressed PNG data
    cdata += compressor.flush() #Flush the compressor, we're done
    
    #Write IDAT block
    png.write(pack(">I", len(cdata)))
    png.write(pack("4s", b"IDAT"))
    png.write(cdata)
    png.write(pack(">I", zlib.crc32(b"IDAT" + cdata)))
    
    #Write IEND block
    png.write(pack("<I", 0))
    png.write(pack("4s", b"IEND"))
    png.write(pack(">I", zlib.crc32(b"IEND")))
    
    #We're done
    png.close()
    
    return len(dupes), len(idata)-1

def createMesh(filename, gif_props):
    # make mesh
    vertices = []
    edges = []
    faces = []

    mesh_height = 1.8
    w = int(gif_props[3][0]) #Width, original GIF
    h = int(gif_props[3][1]) #Height, original GIF

    print(str(w) + "x" + str(h))
    mesh_width = mesh_height/h*w
    mesh_x_offset = mesh_width/2
    pixel_width = mesh_width/w
    for z in range(0, h + 1):
        for x in range(0, w + 1):
            px_x = -mesh_x_offset + x*pixel_width
            px_z = mesh_height - z*pixel_width
            vertices.append((px_x, 0, px_z))
    for z in range(0, h):
        for x in range(0, w):
            v0 = x + z*(w+1)
            v1 = v0+1
            v2 = x + (z+1)*(w+1)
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

    v = 1 - 1/h/2
    bm.faces.ensure_lookup_table()
    
    #Make the UVScroll texture, returns width and height of that texture which are going to be different than w and h which were the dimensions of the original GIF.
    #I already forgot what the f stands for, final?
    #The args translate to gct, image, fn, dupes, details, lcts
    fw, fh = makepng(gif_props[0], gif_props[1], gif_props[5], gif_props[2], gif_props[3], gif_props[6])
    
    realindex = 0
    wasreal = 0
    realindices = []
    #Trying to comment this block as I understand it because I will not understand it after about a day of not working on this
    #Face Index in faces
    for fi in range(len(bm.faces)):
        f = bm.faces[fi] #Grab the actual face
        for l in f.loops: #Have to iterate over loops for some reason, thanks blender
            luv = l[uv_layer] #UV layer of the loop which means the UV of the face I think?
            if(gif_props[2][gif_props[1][-1][fi]] == fi): #This is unholy. If dupes[idata[-1][face index]] == face index, so if face exists in dupes but references itself it should be treated
                                                          #as a real face and its UV needs its own dot
                u = (realindex + 0.5)/(fw) #Calculate the u, needs the +0.5 to not end up on the x-axis boundary at the start, needs realindex because there will be dupes
                wasreal = 1 #We can only increment realindex if there was a real face in this loop. This has to exist because if we were to increment realindex in this loop it'd increment several times for reason ???
            #Otherwise we have a face that exists in dupes and points to a different face's index, so a dupe
            else:
                #This is also unholy but a bit less, realindices[dupemap[face index]], so dupemap tells us which original face/pixel fi is a dupe of, then realindices will give its real index in the UV
                u = (realindices[gif_props[4][fi]] + 0.5)/(fw)
            luv.uv = (u,v) #Update the UV
        realindices.append(realindex) #Add index to index list
        #If we encountered a real face we need to increment realindex
        if(wasreal == 1):
            realindex += 1
            wasreal = 0
    
    print(str(fw) + "x" + str(fh))
    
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
        verified = VerifyPython()
        if(verified == 1):
            gif_props = gif.parse(filename)
            mesh = createMesh(filename, gif_props)
            return {'FINISHED'}
        elif verified == -1:
            self.report({"WARNING"}, "Python version incorrect")
        elif verified == -2:
            self.report({"WARNING"}, "Please locate a Python 3.9+ executable")
        else:
            self.report({"WARNING"}, "Invalid executable")
        return {"CANCELLED"}

def GIF_Scene_Import_MenuItem(self, context):
    self.layout.operator(GIF_Scene_Import.bl_idname, text=GIF_Scene_Import.import_label)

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

