import bpy
import io
from contextlib import redirect_stdout, redirect_stderr

bl_info = {
	"name": "Remove Unused Bones",
	"description": "Removes unused bones and merges their vertex groups with their parents.",
	"author": "TFA ( The Forgotten Architect )",
	"version": (1, 0),
	"blender": (2, 74, 0),
	"location": "3D View > Quick Search",
	"category": "Rigging",
	"support": "COMMUNITY"
}
	
class RemoveUnusedBonesOperator( bpy.types.Operator ):
	bl_idname = "armature.remove_unused"
	bl_label = "Remove Unused Bones"
	bl_options = {'REGISTER', 'UNDO'}
	
	textsearch = bpy.props.BoolProperty(name="Unused Search", description = "Search for unused bones using text?", default = True )
	case_sensitive = bpy.props.BoolProperty(name="Search Check Case", description = "Compare letter case when checking names?", default = False )
	searchstr = bpy.props.StringProperty(name="Search String", description="Anything containing this will be flagged as unused.", default="unused" )
	nonlayerzero = bpy.props.BoolProperty(name="Require Layer 0", description = "Flag non-layer-0 bones as unused?", default = True )

	@staticmethod
	
	def isUnused( self, bone ):
		try:
			if self.textsearch:
				if self.case_sensitive:
					if bone.name.find( self.searchstr ) != -1:
						return True
				else:
					if bone.name.lower().find( self.searchstr.lower() ) != -1:
						return True
		except:
			sowefailed = True
		return ( not self.nonlayerzero ) or ( bone.layers[0] == False )

	def getProperParent( self, bone ):
		if ( not bone.parent is None ):
			if not RemoveUnusedBonesOperator.isUnused( self, bone.parent ):
				return bone.parent
			else:
				return RemoveUnusedBonesOperator.getProperParent( self, bone.parent)
		else:
			return bone
	
	badnamecounter = 1
	
	def reweightBone( self, bone ):
		par = RemoveUnusedBonesOperator.getProperParent( self, bone )
		for ob in bpy.context.scene.objects:
			if ( bone.name in ob.vertex_groups ):
				if not par.name in ob.vertex_groups:
					ob.vertex_groups.new( par.name )

				vgroup = ob.vertex_groups[ par.name ]

				for id, vtx in enumerate(ob.data.vertices):
					available_groups = [vge.group for vge in vtx.groups]
					blend = 0
					if vgroup.index in available_groups:
						blend = vgroup.weight(id)
					vgroup.add( [id], blend ,'ADD')
		for ob in bpy.context.scene.objects:
			if ( bone.name in ob.vertex_groups ):
				
				vgroup = ob.vertex_groups[ bone.name ]

				for id, vtx in enumerate(ob.data.vertices):
					vgroup.add( [id], 0 ,'REPLACE')
		
	def getRecusiveChildrenOrdered( self, bone ):
		list = []
		for child in bone.children:
			list = list + RemoveUnusedBonesOperator.getRecusiveChildrenOrdered( self, child )
		if RemoveUnusedBonesOperator.isUnused( self, bone ):
			list.append( bone )
		return list

	def removeSelectMethod( self, ob, bone ):	
		bpy.ops.armature.select_all(action='DESELECT')
		ob.data.edit_bones.active = bone
		bone.select = True
		bone.select_head = True
		bone.select_tail = True
		bpy.ops.armature.delete()
		try:
			ob.data.edit_bones.remove( bone )
		except:
			test = 1
		bpy.context.scene.update()

	def fixBoneName( self, bone ):
		try:
			bone.name = bone.name.encode("ascii","ingored").decode("ascii","ignore")
		except:
			bone.name = "badname" + str(self.badnamecounter)
			self.badnamecounter+=1
		bpy.context.scene.update()

	def safeRemoveBone( self, ob, bone ):
		bpy.ops.object.mode_set(mode='EDIT')
		list = RemoveUnusedBonesOperator.getRecusiveChildrenOrdered( self, bone )
		while len( list ) > 0:
			RemoveUnusedBonesOperator.reweightBone( self, list[0] )
			list.remove( list[0] )
		for bonev in ob.data.edit_bones:
			#RemoveUnusedBonesOperator.fixBoneName( self, bonev)
			if RemoveUnusedBonesOperator.isUnused( self, bonev ):
				#RemoveUnusedBonesOperator.removeSelectMethod( self, ob, bonev )
				ob.data.edit_bones.remove( bonev )
	
	@classmethod
	
	def poll(cls, context):
		return ( not context.object is None ) and context.object.type == 'ARMATURE'
	
	def execute(self,context):
		mymode = context.mode
		ao = context.active_object
		armatures = []
		
		for ob in bpy.context.selected_objects:
			if ob.type == 'ARMATURE':
				armatures.append( ob )
		if not bpy.context.active_object in armatures:
			ob = bpy.context.active_object
			if ob.type == 'ARMATURE':
				armatures.append( ob )
			
		for ob in bpy.context.selected_objects:
			ob.select = False
		bpy.ops.object.mode_set(mode='EDIT')
		for ob in armatures:
			ob.select = True
			bpy.context.scene.objects.active = ob
			bpy.ops.armature.armature_layers(layers=(True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True))
			bpy.ops.armature.reveal()
			for bonev in ob.data.edit_bones:
				RemoveUnusedBonesOperator.fixBoneName( self, bonev )
			context.scene.update()
			for bone in ob.data.edit_bones:
				if bone.parent is None:
					RemoveUnusedBonesOperator.safeRemoveBone( self, ob, bone )
			ob.select = False
		if not ao is None:
			ao.select = True
			context.scene.objects.active = ao
		if mymode.find( "EDIT" ) != -1:
			bpy.ops.object.mode_set(mode="EDIT")
		else:
			bpy.ops.object.mode_set(mode=mymode)
		return {'FINISHED'}

def add_object_button(self, context):  
	self.layout.operator(  
		RemoveUnusedBonesOperator.bl_idname)

def register():  
	bpy.utils.register_class(RemoveUnusedBonesOperator) 
	bpy.types.VIEW3D_MT_object.append(add_object_button)  

def unregister():
	bpy.utils.unregister_class(RemoveUnusedBonesOperator)

#register() 	

#obj =  bpy.context.active_object
#scene = bpy.context.scene

#bpy.ops.object.mode_set(mode='EDIT')

#Delete hidden bones

#bpy.ops.armature.armature_layers(layers=(True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True))
#bpy.ops.armature.reveal()

#abone = bpy.context.active_bone
#RemoveUnusedBonesOperator.safeRemoveBone( self, obj, abone ) 