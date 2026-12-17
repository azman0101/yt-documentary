"""Place the timed editorial infographics on a physical screen in a dark 3D studio."""
import json, math, os
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path.cwd();OUT=ROOT/'exports';SEQ=OUT/'frames-3d-sequence';SEQ.mkdir(parents=True,exist_ok=True)
rows=json.loads((OUT/'manifest.json').read_text());fps=25;credits=OUT/'frames'/'credits.png';seq_index=1
for idx,row in enumerate(rows):
 src=OUT/'frames'/f'{idx:02}.png';count=round(row['duration']*fps)
 for _ in range(count):
  dst=SEQ/f'screen_{seq_index:04}.png'
  if dst.exists():dst.unlink()
  os.link(src,dst);seq_index+=1
for _ in range(4*fps):
 dst=SEQ/f'screen_{seq_index:04}.png'
 if dst.exists():dst.unlink()
 os.link(credits,dst);seq_index+=1
frames=seq_index-1
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE_NEXT' if os.environ.get('PILOT_RENDER_ENGINE')=='eevee' else 'BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.cavity_type='BOTH';scene.display.shading.cavity_ridge_factor=1.25;scene.display.shading.cavity_valley_factor=1.0;scene.display.shading.studio_light='paint.sl'
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100;scene.render.fps=fps;scene.frame_start=1;scene.frame_end=frames;scene.view_settings.view_transform='AgX';scene.world.color=(.008,.012,.02)
def material(name,color,metal=0,rough=.35):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough;return m
black=material('Matte anthracite',(.018,.026,.038),.25,.25);blue=material('Cold titanium',(.055,.105,.17),.7,.23);amber=material('Evidence amber',(.8,.29,.035),.25,.3)
def cube(name,loc,scale,mat,bevel=.05):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
 if bevel:mod=o.modifiers.new('Machined soft edge','BEVEL');mod.width=bevel;mod.segments=4;o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
 return o
frame=cube('Physical evidence monitor',(0,0,1.15),(3.38,.22,2.0),blue,.12);frame.rotation_euler[0]=math.radians(4)
screen=cube('Infographic screen',(0,-.124,1.15),(3.13,.025,1.76),black,.035);screen.rotation_euler[0]=math.radians(4)
mesh=bpy.data.meshes.new('Screen surface');verts=[(-1.54,-.22,.29),(1.54,-.22,.29),(1.54,-.22,2.01),(-1.54,-.22,2.01)];mesh.from_pydata(verts,[],[(0,1,2,3)]);mesh.update();obj=bpy.data.objects.new('Animated source and infographic surface',mesh);scene.collection.objects.link(obj);obj.rotation_euler[0]=math.radians(4)
uv=mesh.uv_layers.new(name='Screen UV')
for poly in mesh.polygons:
 for li in poly.loop_indices:
  vi=mesh.loops[li].vertex_index;uv.data[li].uv=[(0,0),(1,0),(1,1),(0,1)][vi]
image=bpy.data.images.load(str(SEQ/'screen_0001.png'),check_existing=False);image.source='SEQUENCE';image.filepath=str(SEQ/'screen_0001.png');image.reload()
mat=bpy.data.materials.new('Timed editorial screen');mat.diffuse_color=(1,1,1,1);mat.use_nodes=True;nodes=mat.node_tree.nodes;nodes.clear();uvnode=nodes.new('ShaderNodeTexCoord');tex=nodes.new('ShaderNodeTexImage');tex.image=image;tex.image_user.frame_duration=frames;tex.image_user.frame_start=1;tex.image_user.use_auto_refresh=True;em=nodes.new('ShaderNodeEmission');out=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(uvnode.outputs['UV'],tex.inputs['Vector']);mat.node_tree.links.new(tex.outputs['Color'],em.inputs['Color']);mat.node_tree.links.new(em.outputs[0],out.inputs['Surface']);obj.data.materials.append(mat)
cube('Floating plinth',(0,.05,.04),(3.65,1.25,.18),black,.08)
for x in (-1.6,1.6):cube('Amber index light',(x,-.12,.16),(.055,.018,.12),amber,.01)
for j,x in enumerate((-2.18,2.18)):
 folio=cube(f'Evidence folio {j+1}',(x,.46,.55),(.78,.08,1.18),black,.035);folio.rotation_euler[1]=math.radians(-8 if x<0 else 8)
 for k in range(5):
  rule=cube(f'Folio line {j+1}-{k}',(x,.405,.88-k*.16),(.46,.012,.012),blue,.003);rule.rotation_euler[1]=folio.rotation_euler[1]
cube('Infinite charcoal stage',(0,0,-.22),(200,200,.25),black,0)
for loc,power,color,size in [((-3,-4,5),900,(.48,.67,1),4),((3,1,3),480,(1,.24,.055),2.5),((0,3,2),500,(.12,.3,.7),3)]:
 bpy.ops.object.light_add(type='AREA',location=loc);l=bpy.context.object;l.data.energy=power;l.data.color=color;l.data.shape='DISK';l.data.size=size;l.rotation_euler=(Vector((0,0,1))-l.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(-.22,-7.8,1.45));cam=bpy.context.object;scene.camera=cam;cam.data.lens=48
for f,loc in [(1,(-.22,-7.8,1.45)),(frames,(.22,-7.35,1.37))]:
 cam.location=loc;cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert(data_path='location',frame=f);cam.keyframe_insert(data_path='rotation_euler',frame=f)
for fc in cam.animation_data.action.fcurves:
 for kp in fc.keyframe_points:kp.interpolation='BEZIER'
scene.render.image_settings.file_format='FFMPEG';scene.render.ffmpeg.format='MPEG4';scene.render.ffmpeg.codec='H264';scene.render.ffmpeg.constant_rate_factor='HIGH';scene.render.ffmpeg.ffmpeg_preset='GOOD';scene.render.filepath=str(OUT/'pilot-3d-full.mp4');scene.render.image_settings.color_mode='RGB'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'pilot-3d-full.blend'))
if os.environ.get('PREVIEW'):
 scene.frame_set(min(int(os.environ.get('PREVIEW_FRAME','50')),frames));scene.render.image_settings.file_format='PNG';scene.render.filepath=str(OUT/'pilot-3d-preview.png');bpy.ops.render.render(write_still=True)
else:bpy.ops.render.render(animation=True)
