"""Render a five-second 3D opening concept with Blender in background mode."""
import math
import os
from pathlib import Path
import bpy
from mathutils import Vector

preview = os.environ.get('OPENING_PREVIEW', '1') == '1'
out=Path('exports/opening-3d').resolve(); out.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH'; scene.display.shading.light='STUDIO'; scene.display.shading.color_type='MATERIAL'; scene.display.shading.show_shadows=True; scene.display.shading.show_cavity=True; scene.display.shading.cavity_type='BOTH'; scene.display.shading.cavity_ridge_factor=1.2; scene.display.shading.cavity_valley_factor=1.0
scene.render.resolution_x=960 if preview else 1920; scene.render.resolution_y=540 if preview else 1080; scene.render.resolution_percentage=100
scene.render.fps=25; scene.frame_start=1; scene.frame_end=125
scene.world.color=(0.012,0.016,0.024)

def mat(name,color,metal=0,rough=.35,emission=0):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough
 if emission: bs.inputs['Emission Color'].default_value=(*color,1); bs.inputs['Emission Strength'].default_value=emission
 return m
black=mat('Anthracite | studio',(0.018,.025,.038),.12,.32); glass=mat('Obsidian glass',(.004,.008,.014),.4,.16); blue=mat('Cold interface',(.12,.32,.53),.3,.24); amber=mat('Evidence amber',(.95,.39,.08),.15,.28,1.4); white=mat('Typography',(.82,.88,.92),0,.38,1.0); gray=mat('Interface gray',(.16,.22,.29),.1,.4)
def cube(name,loc,scale,material,bevel=.08):
 bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material)
 if bevel: mod=o.modifiers.new('Soft machined edges','BEVEL'); mod.width=bevel; mod.segments=4; o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
 return o
def text(body,loc,size,material,align='LEFT'):
 bpy.ops.object.text_add(location=loc, rotation=(math.pi/2,0,0)); o=bpy.context.object; o.data.body=body; o.data.size=size; o.data.align_x=align; o.data.extrude=.0008; o.data.materials.append(material); return o
# floor and floating phone slab
cube('Infinite matte stage',(0,0,-.8),(200,200,.2),black,0)
phone=cube('Phone | reconstructed interface',(0,0,0),(2.15,.18,4.0),glass,.18)
cube('Screen',(0,-.101,.02),(1.92,.025,3.72),black,.12)
text('ONECLICKVISA',(-.76,-.123,1.42),.18,white)
text('SOLDE AFFICHÉ',(-.76,-.124,.98),.095,blue)
text('13 507 $',(-.76,-.126,.50),.37,white)
# lock icon, body and shackle
cube('Lock body',(.56,-.14,.42),(.38,.09,.32),amber,.05)
bpy.ops.mesh.primitive_torus_add(major_radius=.14, minor_radius=.035, major_segments=32, minor_segments=8, location=(.56,-.14,.61), rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(amber)
text('ARRIVÉE EN RUSSIE',(-.76,-.125,-.16),.12,amber)
for i in range(4): cube('Interface rule',(-.25,-.124,-.72-i*.22),(1.05-i*.13,.012,.018),gray,.005)
text('RECONSTITUTION',(-.76,-.124,-1.47),.09,amber)
# floating evidence annotation card
card=cube('Evidence annotation',(2.15,.2,.55),(2.2,.08,1.45),black,.045)
text('UNE PROMESSE', (1.25,.145,1.0),.12,blue)
text('Un solde affiché.',(1.25,.144,.67),.16,white)
text('Des fonds introuvables.',(1.25,.144,.35),.12,amber)
text('SOURCE : INPACT • 15.12.2026',(1.25,.144,-.02),.078,white)
# subtle connection line between phone and card
bpy.ops.curve.primitive_bezier_curve_add(location=(1.08,-.035,-.38)); line=bpy.context.object; line.data.bevel_depth=.006; line.data.bevel_resolution=3; line.data.materials.append(amber)
# floor ring accents
bpy.ops.mesh.primitive_torus_add(major_radius=2.7,minor_radius=.009,major_segments=128,location=(.5,0,-.69)); bpy.context.object.data.materials.append(blue)
# lighting
for loc,power,color,size in [((-3,-4,5),1100,(.56,.72,1),5),((4,1,3),900,(1,.25,.06),3),((0,3,1),700,(.15,.35,.7),4)]:
 bpy.ops.object.light_add(type='AREA',location=loc); l=bpy.context.object; l.data.energy=power; l.data.color=color; l.data.shape='DISK'; l.data.size=size; l.rotation_euler=(Vector((.4,0,0))-l.location).to_track_quat('-Z','Y').to_euler()
# camera smooth dolly/orbit
bpy.ops.object.camera_add(location=(0,-8,1.15)); cam=bpy.context.object; scene.camera=cam; cam.data.lens=36
for f,loc in [(1,(-.45,-8,1.1)),(125,(.25,-7.3,.95))]:
 cam.location=loc; cam.rotation_euler=(Vector((.45,0,0))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.keyframe_insert(data_path='location',frame=f); cam.keyframe_insert(data_path='rotation_euler',frame=f)
for fc in cam.animation_data.action.fcurves:
 for kp in fc.keyframe_points: kp.interpolation='BEZIER'
scene.view_settings.view_transform='AgX'; scene.render.image_settings.file_format='PNG'; scene.render.filepath=str(out/'frame-')
scene.render.image_settings.color_mode='RGB'
# Save scene and render one still for preview; full mode renders all frames.
bpy.ops.wm.save_as_mainfile(filepath=str(out/'opening.blend'))
if preview:
 scene.frame_set(70); scene.render.filepath=str(out/'preview.png'); bpy.ops.render.render(write_still=True)
else:
 scene.render.image_settings.file_format='FFMPEG'; scene.render.ffmpeg.format='MPEG4'; scene.render.ffmpeg.codec='H264'; scene.render.ffmpeg.constant_rate_factor='HIGH'; scene.render.ffmpeg.ffmpeg_preset='GOOD'; scene.render.filepath=str(out/'opening.mp4'); bpy.ops.render.render(animation=True)
