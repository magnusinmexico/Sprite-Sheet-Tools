# ##### BEGIN GPL LICENSE BLOCK #####
#
#  Sprite Sheet Tools - Blender addon for creating sprite sheets with individual light linking
#  Copyright (C) 2026 Magnus Pettersson
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# ##### END GPL LICENSE BLOCK #####

bl_info = {
    "name": "Sprite Sheet Tools",
    "author": "Magnus Pettersson",
    "version": (1, 0, 0),
    "blender": (5, 0, 0),
    "location": "View3D > Sidebar > Sprite Sheet Tools",
    "description": "Tools for creating sprite sheets with individual light linking",
    "category": "3D View",
}

import bpy
from bpy.types import Panel, Operator, PropertyGroup
from bpy.props import PointerProperty, StringProperty


class SPRITESHEET_OT_create_light_linking(Operator):
    """Create individual light groups for each object in the collection"""
    bl_idname = "spritesheet.create_light_linking"
    bl_label = "Create Light Linking"
    bl_options = {'REGISTER', 'UNDO'}
    
    @classmethod
    def poll(cls, context):
        props = context.scene.spritesheet_props
        return props.target_collection and props.target_light
    
    def execute(self, context):
        props = context.scene.spritesheet_props
        collection = props.target_collection
        light = props.target_light
        
        if not collection:
            self.report({'ERROR'}, "No collection selected")
            return {'CANCELLED'}
        
        if not light:
            self.report({'ERROR'}, "No light selected")
            return {'CANCELLED'}
        
        if light.type not in {'LIGHT', 'MESH'}:
            # Check if it's a light object
            if not (hasattr(light, 'data') and hasattr(light.data, 'type')):
                self.report({'ERROR'}, "Selected object is not a light")
                return {'CANCELLED'}
        
        created_lights = []  # List of (light, objects_list, collection_name)
        
        # First, process child collections (one light per child collection)
        child_collections = collection.children
        objects_in_child_collections = set()
        
        for child_coll in child_collections:
            # Get all mesh objects in this child collection
            child_objects = [obj for obj in child_coll.all_objects if obj != light and obj.type == 'MESH']
            
            if child_objects:
                # Track these objects so we don't process them again
                objects_in_child_collections.update(child_objects)
                
                # Create ONE light for this entire child collection
                light_name = f"Light_{child_coll.name}"
                
                new_light = light.copy()
                if light.data:
                    new_light.data = light.data.copy()
                new_light.name = light_name
                
                # Link to the target collection
                collection.objects.link(new_light)
                
                # Set the same location as the original light
                new_light.location = light.location.copy()
                new_light.rotation_euler = light.rotation_euler.copy()
                new_light.scale = light.scale.copy()
                
                # Store light with ALL objects in this child collection
                created_lights.append((new_light, child_objects, child_coll.name))
        
        # Then, process direct objects in the collection (one light per object)
        direct_objects = [obj for obj in collection.objects 
                         if obj != light and obj.type == 'MESH' 
                         and obj not in objects_in_child_collections]
        
        for obj in direct_objects:
            # Create a unique name for the light
            light_name = f"Light_{obj.name}"
            
            new_light = light.copy()
            if light.data:
                new_light.data = light.data.copy()
            new_light.name = light_name
            
            # Link to the target collection
            collection.objects.link(new_light)
            
            # Set the same location as the original light
            new_light.location = light.location.copy()
            new_light.rotation_euler = light.rotation_euler.copy()
            new_light.scale = light.scale.copy()
            
            # Store light with single object in a list
            created_lights.append((new_light, [obj], obj.name))
        
        if not created_lights:
            self.report({'WARNING'}, "No mesh objects found in the collection or child collections")
            return {'CANCELLED'}
        
        # Now set up individual light linking AND shadow linking
        linking_count = 0
        for new_light, target_objects, link_name in created_lights:
            try:
                # Create a UNIQUE collection for this light-object(s) group
                unique_coll_name = f"LL_{link_name}"
                unique_coll = bpy.data.collections.get(unique_coll_name)
                
                if not unique_coll:
                    unique_coll = bpy.data.collections.new(unique_coll_name)
                
                # Make sure ONLY the target objects are in the collection
                # First remove all objects
                for obj in list(unique_coll.objects):
                    unique_coll.objects.unlink(obj)
                
                # Then add all target objects
                for target_obj in target_objects:
                    unique_coll.objects.link(target_obj)
                
                # Try different approaches to set up light linking
                light_linked = False
                shadow_linked = False
                
                # Approach 1: Try on the light object (Blender 4.0+ style)
                if hasattr(new_light, 'light_linking'):
                    try:
                        ll = new_light.light_linking
                        ll.receiver_collection = unique_coll
                        light_linked = True
                        linking_count += 1
                        
                        # Try to set shadow/blocker collection on the same light_linking object
                        if hasattr(ll, 'blocker_collection'):
                            ll.blocker_collection = unique_coll
                            shadow_linked = True
                    except Exception as e:
                        self.report({'WARNING'}, f"Light linking (object) failed: {str(e)}")
                
                # Approach 2: Try shadow_linking as a separate attribute
                if not shadow_linked and hasattr(new_light, 'shadow_linking'):
                    try:
                        sl = new_light.shadow_linking
                        if hasattr(sl, 'blocker_collection'):
                            sl.blocker_collection = unique_coll
                            shadow_linked = True
                        elif hasattr(sl, 'receiver_collection'):
                            sl.receiver_collection = unique_coll
                            shadow_linked = True
                    except Exception as e:
                        self.report({'WARNING'}, f"Shadow linking (object) failed: {str(e)}")
                
                # Approach 3: If still no success, try via light data
                if not light_linked and new_light.type == 'LIGHT' and new_light.data:
                    if hasattr(new_light.data, 'light_linking'):
                        try:
                            ll = new_light.data.light_linking
                            ll.receiver_collection = unique_coll
                            light_linked = True
                            linking_count += 1
                        except Exception as e:
                            self.report({'WARNING'}, f"Light linking (data) failed: {str(e)}")
                
                # Build a list of object names for reporting
                obj_names = ", ".join([obj.name for obj in target_objects])
                
                if light_linked:
                    self.report({'INFO'}, f"✓ Light linking: {new_light.name} -> {obj_names}")
                else:
                    self.report({'WARNING'}, f"✗ Could not set light linking for {new_light.name}")
                
                if shadow_linked:
                    self.report({'INFO'}, f"✓ Shadow linking: {new_light.name} -> {obj_names}")
                else:
                    self.report({'WARNING'}, f"✗ Could not set shadow linking for {new_light.name}")
                
            except Exception as e:
                self.report({'ERROR'}, f"Could not set linking for {new_light.name}: {str(e)}")
        
        # Count total objects processed
        total_objects = sum(len(objects) for _, objects, _ in created_lights)
        
        # Hide the original light in viewport and disable in renders
        light.hide_viewport = True
        light.hide_render = True
        
        if linking_count == 0:
            self.report({'WARNING'}, 
                f"Created {len(created_lights)} lights for {total_objects} objects but could not set up light linking. Check console for details.")
        else:
            self.report({'INFO'}, 
                f"Created {len(created_lights)} lights for {total_objects} objects with {linking_count} light linking setups")
        
        return {'FINISHED'}


class SPRITESHEET_PT_light_linking_panel(Panel):
    """Panel for Light Linking tools"""
    bl_label = "Light Linking"
    bl_idname = "SPRITESHEET_PT_light_linking"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Sprite Sheet Tools'
    
    def draw(self, context):
        layout = self.layout
        props = context.scene.spritesheet_props
        
        layout.label(text="Select Target Collection:")
        layout.prop_search(props, "target_collection_name", bpy.data, "collections", text="")
        
        layout.separator()
        
        layout.label(text="Select Light:")
        layout.prop_search(props, "target_light_name", context.scene, "objects", text="")
        
        layout.separator()
        
        # OK button
        row = layout.row()
        row.scale_y = 1.5
        row.operator("spritesheet.create_light_linking", text="OK", icon='CHECKMARK')
        
        # Info box
        box = layout.box()
        box.label(text="Info:", icon='INFO')
        
        # Use smaller scale_y for tighter line spacing
        col = box.column(align=True)
        col.scale_y = 0.8
        col.label(text="This will create a light for", icon='BLANK1')
        col.label(text="each object in the collection", icon='BLANK1')
        col.label(text="with individual light linking.", icon='BLANK1')


class SPRITESHEET_PG_Properties(PropertyGroup):
    """Properties for the Sprite Sheet Tools addon"""
    
    target_collection_name: StringProperty(
        name="Target Collection",
        description="Collection containing objects to create light linking for",
        default=""
    )
    
    target_light_name: StringProperty(
        name="Target Light",
        description="Light to duplicate for each object",
        default=""
    )
    
    @property
    def target_collection(self):
        """Get the collection object from the name"""
        if self.target_collection_name:
            return bpy.data.collections.get(self.target_collection_name)
        return None
    
    @property
    def target_light(self):
        """Get the light object from the name"""
        if self.target_light_name:
            return bpy.context.scene.objects.get(self.target_light_name)
        return None


# Registration
classes = (
    SPRITESHEET_PG_Properties,
    SPRITESHEET_OT_create_light_linking,
    SPRITESHEET_PT_light_linking_panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    
    bpy.types.Scene.spritesheet_props = PointerProperty(type=SPRITESHEET_PG_Properties)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    
    del bpy.types.Scene.spritesheet_props


if __name__ == "__main__":
    register()
