"""Create a restrained, original sound-design stem aligned to storyboard cues.

All sounds are generated from simple oscillators. They are illustrative design,
not field recordings, evidence, or reconstructions of a real device or event.
"""
from __future__ import annotations

import json
import math
import struct
import wave
from pathlib import Path

try:
    from .visual_cues import visual_kind
except ImportError:  # Running the renderer as a script places scripts/ on sys.path.
    from visual_cues import visual_kind

SAMPLE_RATE = 48_000
TITLE_SECONDS = 5.0
CREDITS_SECONDS = 8.0
BED_PEAK = 0.006
EFFECT_PEAK = 0.055


def _effect(kind: str, t: float, phase: float) -> float:
    """Low-level, short synthesized cue with a smooth attack and release."""
    if kind in {'phone', 'app'}:
        duration, freq = .16, 1050.0
        envelope = math.exp(-t * 27.0) * min(1.0, t * 90.0)
        return EFFECT_PEAK * envelope * (math.sin(math.tau * freq * t) + .18 * math.sin(math.tau * 230 * t))
    if kind in {'network', 'ai', 'recruitment'}:
        duration, freq = .32, 720.0
        envelope = min(1.0, t * 14.0) * math.exp(-t * 8.0)
        sweep = math.sin(math.tau * (freq * t - 220 * t * t))
        return EFFECT_PEAK * .65 * envelope * (sweep + .22 * math.sin(math.tau * (freq * 1.48) * t))
    if kind in {'timeline', 'registry'}:
        duration, freq = .28, 1320.0
        envelope = math.exp(-t * 18.0) * min(1.0, t * 100.0)
        return EFFECT_PEAK * .52 * envelope * math.sin(math.tau * freq * t)
    if kind in {'flows', 'funnel'}:
        duration, freq = .38, 410.0
        envelope = min(1.0, t * 12.0) * math.exp(-t * 7.0)
        return EFFECT_PEAK * .5 * envelope * math.sin(math.tau * (freq * t - 90 * t * t))
    return 0.0


def create_sound_design(export: Path) -> dict:
    """Write a mono 48 kHz PCM stem and a reproducible cue inventory."""
    export = Path(export)
    storyboard = json.loads((export / 'scenes.json').read_text(encoding='utf-8'))
    narration = json.loads((export / 'metrics.json').read_text(encoding='utf-8'))
    rows = storyboard['entries']
    target_seconds = TITLE_SECONDS + float(narration['audio_seconds']) + CREDITS_SECONDS
    cue_events: list[dict] = []
    elapsed = TITLE_SECONDS
    previous_kind = None
    for row in rows:
        chapter = int(row['chapter_number'])
        kind = visual_kind(chapter, row.get('visual_cue', ''))
        # A cue only marks a change of visual mechanism; avoid repetitive effects.
        if kind != previous_kind and kind in {
            'phone', 'app', 'network', 'ai', 'recruitment', 'timeline',
            'registry', 'flows', 'funnel',
        }:
            cue_events.append({
                'time_seconds': round(elapsed + min(0.35, float(row['duration']) * .08), 3),
                'kind': kind,
                'scene': int(row['index']) + 1,
                'description': 'son synthétique original, illustratif',
            })
        previous_kind = kind
        elapsed += float(row['duration'])

    stem = export / 'sound-design.wav'
    frame_count = math.ceil(target_seconds * SAMPLE_RATE)
    events_by_second: dict[int, list[tuple[int, str]]] = {}
    for event in cue_events:
        sample = round(event['time_seconds'] * SAMPLE_RATE)
        events_by_second.setdefault(sample // SAMPLE_RATE, []).append((sample, event['kind']))

    # A quiet, deterministic studio bed and sparse cue events. Stream one-second
    # chunks to keep memory bounded even for the full-length documentary.
    with wave.open(str(stem), 'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        noise_state = 0x4D595DF4
        filtered_air = 0.0
        block_seconds = 1
        for start in range(0, frame_count, SAMPLE_RATE * block_seconds):
            count = min(SAMPLE_RATE * block_seconds, frame_count - start)
            samples = bytearray(count * 2)
            block_number = start // SAMPLE_RATE
            local_events = events_by_second.get(block_number, [])
            for i in range(count):
                absolute = start + i
                t = absolute / SAMPLE_RATE
                # Deterministic, gently filtered air tone; no melody or pulse.
                noise_state = (1664525 * noise_state + 1013904223) & 0xFFFFFFFF
                white = (noise_state / 0xFFFFFFFF) * 2.0 - 1.0
                filtered_air += .18 * (white - filtered_air)
                bed = BED_PEAK * (.7 * white + .3 * filtered_air)
                effect = 0.0
                for event_sample, kind in local_events:
                    dt = (absolute - event_sample) / SAMPLE_RATE
                    effect += _effect(kind, dt, 0.0) if 0 <= dt <= .4 else 0.0
                value = max(-1.0, min(1.0, bed + effect))
                struct.pack_into('<h', samples, i * 2, round(value * 32767))
            output.writeframesraw(samples)

    report = {
        'file': stem.name,
        'sample_rate_hz': SAMPLE_RATE,
        'channels': 1,
        'duration_seconds': frame_count / SAMPLE_RATE,
        'bed_peak_full_scale': BED_PEAK,
        'effect_peak_full_scale': EFFECT_PEAK,
        'event_count': len(cue_events),
        'events': cue_events,
        'provenance': 'generated oscillators; original illustrative sound design; no field recordings',
        'human_audio_review': 'pending',
    }
    (export / 'sound-design.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report
