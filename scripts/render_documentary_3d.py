"""Render the 101 editorial cards as evidence screens in a 3D studio (Blender)."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from visual_cues import FALLBACK_KIND, visual_kind


def args():
    tail = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-dir', type=Path, required=True)
    parser.add_argument('--first', type=int, default=1)
    parser.add_argument('--last', type=int, default=None)
    parser.add_argument('--preview', action='store_true')
    return parser.parse_args(tail)


def material(name, color, metallic=0.0, roughness=.35, emission=None):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    if emission is not None:
        shader = nodes.new('ShaderNodeEmission')
        shader.inputs['Color'].default_value = (*color, 1)
        shader.inputs['Strength'].default_value = emission
    else:
        shader = nodes.new('ShaderNodeBsdfPrincipled')
        shader.inputs['Base Color'].default_value = (*color, 1)
        shader.inputs['Metallic'].default_value = metallic
        shader.inputs['Roughness'].default_value = roughness
    mat.node_tree.links.new(shader.outputs[0], output.inputs['Surface'])
    return mat


def cube(name, location, scale, mat, bevel=.05):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new('Machined soft edge', 'BEVEL')
        mod.width = bevel
        mod.segments = 4
        obj.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    return obj


def cylinder_between(name, a, b, radius, mat):
    middle = (Vector(a) + Vector(b)) / 2
    direction = Vector(b) - Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=direction.length, location=middle)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = direction.to_track_quat('Z', 'Y').to_euler()
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new('Soft connector edge', 'BEVEL')
    bevel.width = radius * .4
    bevel.segments = 3
    obj.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    return obj


def chapter_props(chapter, kind, mats):
    blue, metal, amber, red, black = mats
    x, y, z = (4.7, -.2, -.1)
    if kind in ('phone', 'app'):
        cube('Physical smartphone reconstruction', (x, y, z), (.92, .16, 1.9), metal, .12)
        cube('Phone glass (illustrative)', (x, y - .095, z), (.79, .025, 1.68), black, .07)
        cube('Amber status light', (x, y - .12, z + .44), (.5, .012, .035), amber, .01)
        return
    if kind in ('records', 'documents', 'response'):
        count = 1 if kind == 'response' else 3
        for i in range(count):
            offset = i - (count - 1) / 2
            card = cube(f'Illustrative source document {i + 1}',
                        (x + offset * .32, y + abs(offset) * .12, z + offset * .12),
                        (1.3, .11, 1.75), blue if i != 1 else amber, .025)
            card.rotation_euler[1] = math.radians(offset * 7)
        return
    if kind == 'regional':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.82, location=(x, y, z))
        globe = bpy.context.object
        globe.name = 'Unlabelled regional context globe (no route or location)'
        globe.data.materials.append(blue)
        for offset in (-.42, 0, .42):
            bpy.ops.mesh.primitive_torus_add(major_radius=.82, minor_radius=.012, major_segments=48,
                                             minor_segments=8, location=(x, y, z))
            ring = bpy.context.object
            ring.name = 'Unlabelled globe latitude guide'
            ring.rotation_euler[0] = math.pi / 2
            ring.rotation_euler[1] = offset
            ring.data.materials.append(metal)
        return
    if kind == 'funnel':
        for i in range(5):
            card = cube(f'Equal-sized distinct measurement {i + 1}',
                        (x + (i - 2) * .34, y, z), (.26, .13, .72), amber if i == 0 else blue, .035)
        return
    if kind == 'sources':
        for i, mat in enumerate((blue, amber, red)):
            cube(f'Separate attribution card {i + 1}',
                 (x + (i - 1) * .48, y, z), (.42, .12, 1.12), mat, .04)
        return
    if kind == 'flows':
        for i, mat in enumerate((blue, amber, red)):
            cube(f'Separate financial evidence column {i + 1}',
                 (x + (i - 1) * .58, y, z), (.42, .2, .82), mat, .06)
        return
    if kind == 'timeline':
        cylinder_between('Unlabelled timeline axis', (x - .72, y, z), (x + .72, y, z), .025, metal)
        for i in range(4):
            point = (x - .62 + i * .41, y, z)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=.12, location=point)
            marker = bpy.context.object
            marker.name = f'Attributed timeline marker {i + 1}'
            marker.data.materials.append(amber if i == 2 else blue)
        return
    if kind == 'media':
        for i in range(3):
            card = cube(f'Schematic unbranded media panel {i + 1}',
                        (x + (i - 1) * .30, y + i * .10, z + (i - 1) * .15),
                        (.72, .11, 1.30), blue if i != 1 else amber, .025)
            card.rotation_euler[1] = math.radians((i - 1) * 7)
        return
    if kind in ('recruitment', 'network'):
        nodes = [(x, y, z), (x - .68, y, z + .85), (x + .72, y, z + .7),
                 (x - .55, y, z - .82), (x + .67, y, z - .65)]
        for i, point in enumerate(nodes):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12,
                                                 radius=.23 if i else .32, location=point)
            obj = bpy.context.object
            obj.name = f'Abstract evidence network node {i + 1}'
            obj.data.materials.append(amber if i == 0 else blue)
            for other in nodes[:i]:
                cylinder_between(f'Abstract relationship connector {i}', point, other, .035, metal)
        return
    if kind == 'ai':
        for i, mat in enumerate((blue, metal, amber, blue)):
            cube(f'Attributed tool in workflow {i + 1}',
                 (x + (i - 1.5) * .36, y, z), (.29, .16, .58), mat, .05)
            if i < 3:
                cylinder_between('Documented tool connection',
                                 (x + (i - 1.5) * .36 + .16, y, z),
                                 (x + (i - .5) * .36 - .16, y, z), .018, metal)
        return
    if kind == 'limits':
        for i, mat in enumerate((blue, amber, red)):
            cube(('Established', 'Reported', 'Unknown')[i],
                 (x + (i - 1) * .55, y, z), (.42, .15, 1.12), mat, .04)


def setup(export: Path, count: int):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'
    scene.world.color = (.004, .007, .012)
    scene.world.use_nodes = True
    world_bg = scene.world.node_tree.nodes.get('Background')
    world_bg.inputs['Color'].default_value = (.004, .007, .012, 1)
    world_bg.inputs['Strength'].default_value = .18
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 8
    scene.render.use_file_extension = True

    black = material('Matte charcoal', (.014, .022, .033), .28, .26)
    blue = material('Cold titanium', (.055, .105, .17), .68, .25)
    amber = material('Evidence amber', (.78, .29, .045), .3, .3)
    red = material('Caution red', (.35, .075, .065), .35, .35)
    metal = material('Brushed dark metal', (.13, .18, .24), .82, .22)
    floor = cube('Infinite charcoal stage', (0, 0, -3.25), (200, 200, .3), black, 0)
    wall = cube('Infinite charcoal studio backdrop', (0, 12, 8), (200, .3, 24), black, 0)
    frame = cube('Physical evidence monitor frame', (0, .05, 0), (8.5, .3, 4.9), metal, .16)
    stand = cube('Monitor support', (0, .26, -2.75), (.35, .38, 1.05), black, .08)
    base = cube('Monitor plinth', (0, .1, -3.15), (3.4, 1.25, .18), black, .07)
    for x in (-3.95, 3.95):
        cube('Subtle amber monitor index', (x, -.12, -2.25), (.035, .018, .12), amber, .01)

    first = export / 'visuals' / 'scene-001.png'
    image = bpy.data.images.load(str(first), check_existing=False)
    mesh = bpy.data.meshes.new('Monitor image plane mesh')
    vertices = [(-4.12, -.112, -2.31), (4.12, -.112, -2.31),
                (4.12, -.112, 2.31), (-4.12, -.112, 2.31)]
    mesh.from_pydata(vertices, [], [(0, 1, 2, 3)])
    mesh.update()
    uv = mesh.uv_layers.new(name='Screen UV')
    for polygon in mesh.polygons:
        for loop_index in polygon.loop_indices:
            vi = mesh.loops[loop_index].vertex_index
            uv.data[loop_index].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][vi]
    screen = bpy.data.objects.new('Full-frame editorial evidence screen', mesh)
    scene.collection.objects.link(screen)
    texmat = bpy.data.materials.new('Editorial image sequence on physical screen')
    texmat.use_nodes = True
    nodes = texmat.node_tree.nodes
    nodes.clear()
    coord = nodes.new('ShaderNodeTexCoord')
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = image
    emissive = nodes.new('ShaderNodeEmission')
    output = nodes.new('ShaderNodeOutputMaterial')
    texmat.node_tree.links.new(coord.outputs['UV'], tex.inputs['Vector'])
    texmat.node_tree.links.new(tex.outputs['Color'], emissive.inputs['Color'])
    texmat.node_tree.links.new(emissive.outputs['Emission'], output.inputs['Surface'])
    screen.data.materials.append(texmat)

    bpy.ops.object.camera_add(location=(0, -14.2, 1.05))
    camera = bpy.context.object
    camera.name = 'Slow documentary studio camera'
    target = Vector((0, 0, -.1))
    camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = 43
    scene.camera = camera
    for loc, power, color, size in [((-6, -6, 6), 1150, (.52, .68, 1), 5),
                                     ((6, 1, 3), 650, (1, .28, .07), 3),
                                     ((0, 3, 5), 720, (.12, .32, .75), 4)]:
        bpy.ops.object.light_add(type='AREA', location=loc)
        light = bpy.context.object
        light.data.energy = power
        light.data.color = color
        light.data.shape = 'DISK'
        light.data.size = size
        light.rotation_euler = (Vector((0, 0, 0)) - light.location).to_track_quat('-Z', 'Y').to_euler()

    return scene, camera, image, tex, (blue, metal, amber, red, black)


def render_card(export, source, destination, chapter, phase, kind=None):
    scene, camera, image, tex, mats = setup(export, 1)
    if source.name != 'scene-001.png':
        tex.image = bpy.data.images.load(str(source), check_existing=False)
    chapter_props(chapter, kind or FALLBACK_KIND.get(chapter, 'documents'), mats)
    camera.location.x = .18 * math.sin(phase * math.tau)
    camera.location.z = 1.05 + .1 * math.sin(phase * math.tau)
    camera.rotation_euler = (Vector((0, 0, -.1)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = str(destination)
    bpy.ops.render.render(write_still=True)


def main():
    a = args()
    export = a.export_dir.resolve()
    rows = json.loads((export / 'manifest.json').read_text())
    storyboard = json.loads((export / 'scenes.json').read_text())
    if len(rows) != len(storyboard.get('entries', [])):
        raise SystemExit('Le manifeste et le storyboard ne contiennent pas le même nombre de scènes.')
    start = max(1, a.first)
    end = min(len(rows), a.last or len(rows))
    out = export / 'visuals-3d'
    out.mkdir(parents=True, exist_ok=True)
    # Render the title, chapter cards, and end credits in the same dark 3D studio.
    out.mkdir(parents=True, exist_ok=True)
    if start == 1:
        render_card(export, export / 'visuel-titre.png', out / 'title.png', 0, 0, 'phone')
    for index in range(start, end + 1):
        entry = storyboard['entries'][index - 1]
        chapter = int(entry['chapter_number'])
        kind = visual_kind(chapter, entry.get('visual_cue', ''))
        render_card(export, export / 'visuals' / f'scene-{index:03}.png',
                    out / f'scene-{index:03}.png', chapter, index / len(rows), kind)
        if a.preview:
            break
    if end == len(rows):
        render_card(export, export / 'visuel-generique.png', out / 'credits.png', 11, 1, 'sources')
    print(f'3D scènes rendues : {start}–{index} / {len(rows)}')


if __name__ == '__main__':
    main()
