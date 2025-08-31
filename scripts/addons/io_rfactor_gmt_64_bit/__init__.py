'''
rFactor GMT Initilization

This script initializes the import/export/GMTStuff script
and provides Blender menu items for accessing those scripts


# --------------------------------------------------------------------------
#
# Traveller
#
# --------------------------------------------------------------------------
'''

bl_info = {
    "name": "rFactor GMT's (Import/Export), GEN's and SCN's (Import only). For 64 bit Blender.",
    "description": "Import and Export rFactor objects into and from the existing scene.",
    "author": "Traveller",
    "version": (0, 7, 8, ''),
    "blender": (2, 7, 8, 'a'),
    "api": 60995,
    "location": "rFactor Menu",
    "warning": "Work In Progress", # used for warning icon and text in addons panel
    "wiki_url": "",
    "tracker_url": "",
    "category": "Import-Export",
    }

import bpy
from . import rF_GMT_Stuff
from . import rF_Menu_Stuff
from . import rF_Nodes_Stuff

VERSION = bl_info["version"]
        
def get_classes_to_register():
    classes = (
        rF_Menu_Stuff.rFactorMenu,
        rF_Menu_Stuff.ImportrFGMT,
        rF_Menu_Stuff.ExportrFGMTUseDirs,
        rF_Menu_Stuff.ExportrFGMTOverride,
        rF_Menu_Stuff.AddrFObject,
        rF_Menu_Stuff.AddrFMesh,
        rF_Menu_Stuff.AddrFMaterials,
        rF_Menu_Stuff.rFObjectFlagsPanel,
        rF_Menu_Stuff.rFObjectSettingsPanel,
        rF_Menu_Stuff.rFBoneSettingsPanel,
        rF_Menu_Stuff.rFMeshFlagsPanel,
        rF_Menu_Stuff.rFMeshSettingsPanel,
        rF_Menu_Stuff.rFMaterialFlagsPanel,
        rF_Menu_Stuff.rFMaterialSettingsPanel,
        rF_Menu_Stuff.rFTextureFlagsPanel,
        rF_Menu_Stuff.rFTextureSettingsPanel,
        rF_Menu_Stuff.ChangeTarget,
        rF_Menu_Stuff.ChangeObjects,
        rF_Menu_Stuff.ClearMaterial,
        rF_Menu_Stuff.CopyMaterial,
        rF_Menu_Stuff.ReplaceMaterial,
        rF_Menu_Stuff.TogglePath,
        rF_Menu_Stuff.ClearPath,
        rF_Menu_Stuff.AddPath,
        rF_Menu_Stuff.ShowPath,
        rF_Menu_Stuff.AutoFillFileNames,
        rF_Menu_Stuff.AutoFillMaterialStuff,
        rF_Menu_Stuff.CheckAllMaterials,
        rF_Menu_Stuff.CheckVsMaterial,
#        rF_Menu_Stuff.TranslateAlabama,
        rF_Menu_Stuff.CheckDupes,
        rF_Menu_Stuff.rFLampPanel
    )
    return classes

def register():
    for classToRegister in get_classes_to_register():
        bpy.utils.register_class(classToRegister)
    rF_GMT_Stuff.InitCustomProperties()
    rF_Menu_Stuff.Version = VERSION
    # lets add ourselves to the main headerAdd_rm_e_Prop
    bpy.types.INFO_HT_header.append(rF_Menu_Stuff.draw_item)
    
def unregister():
    for classToRegister in get_classes_to_register():
        bpy.utils.unregister_class(classToRegister)

    bpy.types.INFO_HT_header.remove(rF_Menu_Stuff.draw_item)

rF_Nodes_Stuff.register()
if __name__ == "__main__":
    register()

    # The menu can also be called from scripts
    bpy.ops.wm.call_menu(name=rFactorMenu.bl_idname)
