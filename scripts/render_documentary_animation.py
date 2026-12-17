"""Render a motion-interpolated 3D studio master from Blender camera samples.

Run inside Blender: blender --background --python this_file.py -- --export-dir ...
The camera and foreground props move in 3D. A 2 fps Blender proxy is then
motion-interpolated to the 25 fps delivery rate, with scene-change detection.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_documentary_3d import chapter_props, render_card, setup
from visual_cues import visual_kind

FPS = 25
INTERPOLATED_FPS = 5
TITLE_SECONDS = 5.0
CREDITS_SECONDS = 8.0


def run(command: list[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or error.stdout or str(error))[-4000:]
        raise SystemExit(f"Commande échouée ({error.returncode}) : {' '.join(command[:2])}\n{detail}") from error


def camera_move(camera, pivot, elapsed: float) -> None:
    """Continuous low-amplitude camera rail and prop parallax path."""
    camera.location = Vector((
        .36 * math.sin(elapsed / 22.0),
        -14.2 + .12 * math.sin(elapsed / 31.0),
        1.05 + .17 * math.sin(elapsed / 24.0),
    ))
    look_at = Vector((.12 * math.sin(elapsed / 22.0), 0,
                      -.1 + .05 * math.sin(elapsed / 24.0)))
    camera.rotation_euler = (look_at - camera.location).to_track_quat('-Z', 'Y').to_euler()
    if pivot:
        pivot.location.x = 4.7 + .075 * math.sin(elapsed / 17.0)
        pivot.rotation_euler.z = .045 * math.sin(elapsed / 14.0)


def attach_prop_pivot(objects):
    if not objects:
        return None
    pivot = bpy.data.objects.new('Slowly moving 3D evidence prop pivot', None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = (4.7, -.2, -.1)
    for obj in objects:
        matrix = obj.matrix_world.copy()
        obj.parent = pivot
        obj.matrix_parent_inverse = pivot.matrix_world.inverted()
        obj.matrix_world = matrix
    return pivot


def build_motion_scene(export: Path, entry: dict, index: int, resolution_percentage: int):
    chapter = int(entry['chapter_number'])
    kind = visual_kind(chapter, entry.get('visual_cue', ''))
    scene, camera, image, tex, mats = setup(export, 1)
    image_path = export / 'visuals' / f'scene-{index:03}.png'
    if index != 1:
        tex.image = bpy.data.images.load(str(image_path), check_existing=False)
    before = set(bpy.data.objects)
    chapter_props(chapter, kind, mats)
    props = [obj for obj in bpy.data.objects if obj not in before]
    pivot = attach_prop_pivot(props)
    scene.render.resolution_percentage = resolution_percentage
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 92
    return scene, camera, pivot


def make_sample(scene, camera, pivot, elapsed: float, output: Path) -> None:
    camera_move(camera, pivot, elapsed)
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)
    result = bpy.data.images.get('Render Result')
    if result:
        result.buffers_free()


def assemble_proxy(export: Path, proxy: Path, resolution: int, target: float,
                   sample_frames: int, sample_fps: int, keep_samples: bool) -> dict:
    output = export / 'documentaire-motion.mp4'
    frame_count = round(target * FPS)
    proxy_probe = json.loads(run(['ffprobe', '-v', 'error', '-show_format', '-show_streams',
                                  '-of', 'json', str(proxy)]).stdout)
    proxy_stream = next((stream for stream in proxy_probe['streams']
                         if stream['codec_type'] == 'video'), None)
    expected_size = (1920 * resolution // 100, 1080 * resolution // 100)
    if (not proxy_stream
            or (proxy_stream['width'], proxy_stream['height']) != expected_size
            or abs(float(proxy_probe['format']['duration']) - target) > .1):
        raise SystemExit('Le proxy doit être complet, à la résolution de livraison et aligné sur la durée du récit.')
    run(['ffmpeg', '-y', '-v', 'error', '-i', str(proxy), '-vf',
         f'setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=2,minterpolate=fps={INTERPOLATED_FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bilat:scd=fdiff:scd_threshold=7,fps={FPS}',
         '-fps_mode', 'cfr', '-r', str(FPS), '-frames:v', str(frame_count),
         '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-pix_fmt', 'yuv420p', '-an', str(output)])
    output_probe = json.loads(run(['ffprobe', '-v', 'error', '-show_format', '-show_streams',
                                   '-of', 'json', str(output)]).stdout)
    output_stream = next((stream for stream in output_probe['streams']
                          if stream['codec_type'] == 'video'), None)
    if (not output_stream
            or (output_stream['width'], output_stream['height']) != expected_size
            or output_stream['r_frame_rate'] != f'{FPS}/1'
            or int(output_stream.get('nb_frames', 0)) != frame_count
            or abs(float(output_probe['format']['duration']) - frame_count / FPS) > .04):
        raise SystemExit('Le master animé doit passer les contrôles de taille, 25 i/s, nombre d’images et durée.')
    receipt = {
        'file': output.name,
        'proxy_file': proxy.name,
        'sample_frames': sample_frames,
        'sample_fps': sample_fps,
        'motion_interpolation_fps': INTERPOLATED_FPS,
        'delivery_fps': FPS,
        'motion': 'Blender camera rail and foreground prop pivot; 3D parallax',
        'interpolation': 'FFmpeg minterpolate with motion compensation and scene-change detection at 5 fps, then constant-cadence 25 fps delivery',
        'resolution': [1920 * resolution // 100, 1080 * resolution // 100],
        'duration_seconds': target,
        'frame_count': frame_count,
        'human_visual_review': 'pending',
    }
    (export / 'documentaire-motion-report.json').write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if not keep_samples:
        shutil.rmtree(export / 'motion-samples', ignore_errors=True)
    return receipt


def assemble_existing_samples(export: Path, entries: list[dict], durations: list[float],
                              resolution: int, sample_fps: int, keep_samples: bool) -> dict:
    """Rebuild the proxy and motion master from a complete, verified sample set."""
    studio = export / 'visuals-3d'
    title = studio / 'motion-title.jpg'
    credits = studio / 'motion-credits.jpg'
    if not title.is_file() or not credits.is_file():
        raise SystemExit('Rendus titre et générique absents; reprendre le rendu Blender complet.')
    sequence: list[tuple[Path, float]] = [(title, TITLE_SECONDS)]
    sample_frames = 0
    samples_dir = export / 'motion-samples'
    for index, (entry, duration) in enumerate(zip(entries, durations), start=1):
        count = max(1, math.ceil(duration * sample_fps - 1e-9))
        frame_dir = samples_dir / f'scene-{index:03}'
        for sample in range(count):
            frame = frame_dir / f'frame-{sample + 1:04}.jpg'
            if not frame.is_file():
                raise SystemExit(f'Échantillon animé manquant : {frame.name}; rendre au moins la scène {index}.')
            local = min(sample / sample_fps, max(0.0, duration - .001))
            interval = min(1.0 / sample_fps, duration - local)
            sequence.append((frame, interval))
            sample_frames += 1
    sequence.append((credits, CREDITS_SECONDS))
    concat = export / 'documentaire-motion-frames.txt'
    concat.write_text(''.join(f"file '{path}'\nduration {duration:.9f}\n" for path, duration in sequence)
                      + f"file '{sequence[-1][0]}'\n", encoding='utf-8')
    proxy = export / 'documentaire-motion-proxy.mp4'
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat),
         '-fps_mode', 'vfr', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19',
         '-bf', '0', '-pix_fmt', 'yuv420p', '-an', str(proxy)])
    target = TITLE_SECONDS + sum(durations) + CREDITS_SECONDS
    return assemble_proxy(export, proxy, resolution, target, sample_frames, sample_fps, keep_samples)


def main() -> None:
    tail = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-dir', type=Path, required=True)
    parser.add_argument('--sample-fps', type=int, default=2)
    parser.add_argument('--resolution', type=int, default=100)
    parser.add_argument('--first', type=int, default=1)
    parser.add_argument('--last', type=int)
    parser.add_argument('--keep-samples', action='store_true')
    parser.add_argument('--preview', action='store_true')
    parser.add_argument('--assemble-existing-proxy', action='store_true',
                        help='Assemble an existing complete proxy without repeating Blender samples.')
    parser.add_argument('--assemble-existing-samples', action='store_true',
                        help='Rebuild from complete scene samples; rerender any scenes changed by the current storyboard first.')
    args = parser.parse_args(tail)
    if args.sample_fps < 1 or args.sample_fps > FPS:
        raise SystemExit('sample-fps doit être compris entre 1 et 25.')
    export = args.export_dir.resolve()
    rows = json.loads((export / 'manifest.json').read_text())
    storyboard = json.loads((export / 'scenes.json').read_text())
    metrics = json.loads((export / 'metrics.json').read_text())
    entries = storyboard['entries']
    if len(rows) != len(entries) or not entries:
        raise SystemExit('Le manifeste et le storyboard doivent couvrir les mêmes scènes.')
    durations = [float(row['duration']) for row in rows]
    if any(abs(float(entry['duration']) - duration) > .01
           for entry, duration in zip(entries, durations)):
        raise SystemExit('Les durées du storyboard et du manifeste diffèrent.')
    target = TITLE_SECONDS + float(metrics['audio_seconds']) + CREDITS_SECONDS
    proxy = export / 'documentaire-motion-proxy.mp4'
    if args.assemble_existing_proxy and args.assemble_existing_samples:
        raise SystemExit('Choisir soit un proxy existant, soit les échantillons de scènes.')
    if args.assemble_existing_proxy:
        if not proxy.is_file():
            raise SystemExit(f'Proxy de mouvement introuvable : {proxy}')
        samples_dir = export / 'motion-samples'
        sample_frames = sum(1 for _ in samples_dir.glob('scene-*/frame-*.jpg'))
        receipt = assemble_proxy(export, proxy, args.resolution, target, sample_frames,
                                 args.sample_fps, args.keep_samples)
        print(json.dumps(receipt, ensure_ascii=False, indent=2))
        return
    if args.assemble_existing_samples:
        if args.preview or args.first != 1 or args.last is not None:
            raise SystemExit('--assemble-existing-samples ne s’utilise pas avec preview/first/last.')
        receipt = assemble_existing_samples(export, entries, durations, args.resolution,
                                            args.sample_fps, args.keep_samples)
        print(json.dumps(receipt, ensure_ascii=False, indent=2))
        return

    out = export / 'motion-samples'
    out.mkdir(parents=True, exist_ok=True)
    sequence: list[tuple[Path, float]] = []
    if args.first == 1:
        studio = export / 'visuals-3d'
        studio.mkdir(parents=True, exist_ok=True)
        render_card(export, export / 'visuel-titre.png', studio / 'title.png', 0, 0, 'phone')
        title_jpeg = studio / 'motion-title.jpg'
        run(['ffmpeg', '-y', '-v', 'error', '-i', str(studio / 'title.png'), '-vf',
             f'scale={1920 * args.resolution // 100}:{1080 * args.resolution // 100}',
             '-q:v', '2', '-frames:v', '1', str(title_jpeg)])
        sequence.append((title_jpeg, TITLE_SECONDS))

    scene_start = sum(durations[:args.first - 1])
    rendered_frames = 0
    last_scene = min(len(entries), args.last or len(entries))
    for index in range(args.first, last_scene + 1):
        duration = durations[index - 1]
        sample_count = max(1, math.ceil(duration * args.sample_fps - 1e-9))
        frame_dir = out / f'scene-{index:03}'
        frame_dir.mkdir(parents=True, exist_ok=True)
        entry = entries[index - 1]
        bpy.data.orphans_purge(do_recursive=True)
        motion_scene, camera, pivot = build_motion_scene(export, entry, index, args.resolution)
        for sample in range(sample_count):
            local = min(sample / args.sample_fps, max(0.0, duration - .001))
            elapsed = TITLE_SECONDS + scene_start + local
            frame = frame_dir / f'frame-{sample + 1:04}.jpg'
            make_sample(motion_scene, camera, pivot, elapsed, frame)
            interval = min(1.0 / args.sample_fps, duration - local)
            sequence.append((frame, interval))
            rendered_frames += 1
        scene_start += duration
        if args.preview:
            break

    if args.preview or args.last is not None or args.first != 1:
        print(json.dumps({'scenes': [args.first, last_scene], 'sample_frames': rendered_frames,
                          'sample_fps': args.sample_fps, 'duration_seconds': scene_start}, indent=2))
        return

    credits_png = export / 'visuals-3d' / 'credits.png'
    render_card(export, export / 'visuel-generique.png', credits_png, 11, 1, 'sources')
    credits_jpeg = export / 'visuals-3d' / 'motion-credits.jpg'
    run(['ffmpeg', '-y', '-v', 'error', '-i', str(credits_png), '-vf',
         f'scale={1920 * args.resolution // 100}:{1080 * args.resolution // 100}',
         '-q:v', '2', '-frames:v', '1', str(credits_jpeg)])
    sequence.append((credits_jpeg, CREDITS_SECONDS))
    concat = export / 'documentaire-motion-frames.txt'
    concat.write_text(''.join(f"file '{path}'\nduration {duration:.9f}\n" for path, duration in sequence)
                      + f"file '{sequence[-1][0]}'\n", encoding='utf-8')
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat),
         '-fps_mode', 'vfr', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19',
         '-pix_fmt', 'yuv420p', '-an', str(proxy)])
    receipt = assemble_proxy(export, proxy, args.resolution, target, rendered_frames,
                             args.sample_fps, args.keep_samples)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
