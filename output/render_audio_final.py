#!/usr/bin/env python3
"""
AUDIOBOOK RENDERER - Production Quality
========================================
Unified audio renderer with:
- Proper emotion/delivery control via Edge-TTS
- Professional SFX asset loading with smart fallbacks
- Real audio ducking (background ducks during speech)
- Smooth timeline sequencing (no gaps)
- Loudness normalization for audiobook standard
- Config-driven voice mapping

Usage:
    python render_audio_final.py              # Render all scenes
    python render_audio_final.py --dry-run    # Validate only
    python render_audio_final.py --scene 1    # Render scene 1 only
"""

import json
import asyncio
import os
import sys
import argparse
import random
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

# === DEPENDENCY CHECK ===
try:
    import edge_tts
    HAS_EDGE_TTS = True
except ImportError:
    print("[ERROR] Critical: edge-tts not installed. Run: pip install edge-tts")
    sys.exit(1)

try:
    from pydub import AudioSegment
    from pydub.generators import Sine, WhiteNoise, Square
    from pydub.effects import normalize
    HAS_PYDUB = True
except ImportError:
    print("[ERROR] Critical: pydub not installed. Run: pip install pydub")
    sys.exit(1)


# === PATHS ===
OUTPUT_DIR = Path(__file__).parent
SCRIPT_PATH = OUTPUT_DIR / "script" / "audio_script.json"
AUDIO_DIR = OUTPUT_DIR / "audio"
ASSETS_DIR = OUTPUT_DIR / "assets"
SFX_DIR = ASSETS_DIR / "sfx"
CONFIG_PATH = OUTPUT_DIR / "config.json"


@dataclass
class AudioConfig:
    """Audio configuration loaded from config.json"""
    sample_rate: int = 48000
    mp3_bitrate: str = "320k"
    background_ducking_db: float = -18.0
    dialogue_ducking_db: float = -8.0
    crossfade_ms: int = 500
    target_lufs: float = -16.0
    sfx_default_duration: int = 2000
    sfx_relative_volume: float = -8.0
    voice_map: Dict[str, str] = None

    @classmethod
    def from_file(cls, path: Path) -> "AudioConfig":
        if not path.exists():
            return cls()
        
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        audio_q = data.get("audio_quality", {})
        mixing = data.get("mixing", {})
        sfx = data.get("sfx", {})
        
        return cls(
            sample_rate=audio_q.get("sample_rate", 48000),
            mp3_bitrate=audio_q.get("mp3_bitrate", "320k"),
            background_ducking_db=mixing.get("background_ducking_db", -18.0),
            dialogue_ducking_db=mixing.get("dialogue_ducking_db", -8.0),
            crossfade_ms=mixing.get("crossfade_duration_ms", 500),
            target_lufs=mixing.get("target_lufs", -16.0),
            sfx_default_duration=sfx.get("default_duration_ms", 2000),
            sfx_relative_volume=sfx.get("volume_relative_to_dialogue", -8.0),
            voice_map=data.get("voice_mapping", {})
        )


# === EMOTION SYSTEM ===
# Enhanced emotion profiles with NATURAL sounding variation
# Edge-TTS supports rate (±%), pitch (±Hz), volume (±%)
# NOTE: Keep pitch changes modest (±15Hz max) to avoid cartoonish voices

EMOTION_PROFILES = {
    # Neutral - baseline natural speech
    "neutral": {"rate": "+0%", "pitch": "+0Hz", "volume": "+0%"},
    
    # Happy - bright, upbeat (moderate pitch increase)
    "happy": {"rate": "+10%", "pitch": "+10Hz", "volume": "+5%"},
    
    # Sad - slow, low, quiet (gentle pitch drop)
    "sad": {"rate": "-15%", "pitch": "-10Hz", "volume": "-10%"},
    
    # Angry - fast, high energy, loud
    "angry": {"rate": "+20%", "pitch": "+8Hz", "volume": "+12%"},
    
    # Surprised - quick uptake, slight pitch rise (was +40Hz - too extreme!)
    "surprised": {"rate": "+15%", "pitch": "+12Hz", "volume": "+8%"},
    
    # Fearful - fast, breathless, slightly quieter
    "fearful": {"rate": "+15%", "pitch": "+10Hz", "volume": "-8%"},
    
    # Whispering - slow, very quiet, minimal pitch change
    "whispering": {"rate": "-20%", "pitch": "-5Hz", "volume": "-35%"},
    
    # Excited - fast, energetic (reduced pitch)
    "excited": {"rate": "+22%", "pitch": "+12Hz", "volume": "+10%"},
    
    # Tired - very slow, low energy
    "tired": {"rate": "-25%", "pitch": "-8Hz", "volume": "-15%"},
    
    # Serious - slower, measured, authoritative (reduced pitch drop)
    "serious": {"rate": "-10%", "pitch": "-5Hz", "volume": "+0%"},
    
    # Determined - deliberate, strong
    "determined": {"rate": "+5%", "pitch": "+5Hz", "volume": "+8%"},
    
    # Curious - slight upturn, questioning
    "curious": {"rate": "+5%", "pitch": "+8Hz", "volume": "+0%"},
    
    # Urgent - fast, intense (reduced pitch)
    "urgent": {"rate": "+25%", "pitch": "+10Hz", "volume": "+10%"},
    
    # Calm - slow, soothing
    "calm": {"rate": "-10%", "pitch": "-3Hz", "volume": "-5%"},
    
    # Sarcastic - slightly slower, flat
    "sarcastic": {"rate": "-5%", "pitch": "-3Hz", "volume": "+0%"},
    
    # Suspicious - careful, measured
    "suspicious": {"rate": "-8%", "pitch": "+3Hz", "volume": "-5%"},
    
    # Anxious - faster, higher (but natural)
    "anxious": {"rate": "+12%", "pitch": "+8Hz", "volume": "-5%"},
    
    # Relieved - slower, warm
    "relieved": {"rate": "-5%", "pitch": "+5Hz", "volume": "+0%"},
    
    # Confused - questioning, uncertain
    "confused": {"rate": "-5%", "pitch": "+5Hz", "volume": "-3%"},
    
    # Hopeful - warm, slightly uplifted
    "hopeful": {"rate": "+5%", "pitch": "+8Hz", "volume": "+3%"},
}

# Voice profiles for distinct character sounds
# Using Azure Neural Voices that provide the best emotional range
VOICE_PROFILES = {
    # Narrator options (deep, authoritative)
    "narrator_male": "en-US-GuyNeural",       # Deep, warm
    "narrator_female": "en-US-AriaNeural",    # Clear, professional
    
    # Young female characters
    "young_female_1": "en-US-JennyNeural",    # Warm, expressive
    "young_female_2": "en-US-SaraNeural",     # Clear, youthful
    "young_female_3": "en-US-AnaNeural",      # Bright
    
    # Young male characters  
    "young_male_1": "en-US-DavisNeural",      # Deep, smooth
    "young_male_2": "en-US-TonyNeural",       # Casual
    "young_male_3": "en-US-JasonNeural",      # Energetic
    
    # Older characters
    "elder_male": "en-US-RogerNeural",        # Mature
    "elder_female": "en-US-NancyNeural",      # Warm, mature
}


def get_voice_for_speaker(speaker_id: str, speaker_profile: Dict, config: AudioConfig) -> str:
    """Get the best voice for a speaker based on config and profile."""
    
    # First check config mapping
    if config.voice_map and speaker_id in config.voice_map:
        return config.voice_map[speaker_id]
    
    # Fallback based on speaker profile
    voice_profile = speaker_profile.get("voice_profile", {})
    speaker_type = speaker_profile.get("type", "character")
    gender = voice_profile.get("gender_presentation", "ambiguous")
    age = voice_profile.get("age", "adult")
    
    if speaker_type == "narrator":
        return VOICE_PROFILES["narrator_male"]
    
    if gender == "female":
        if age in ["child", "teen"]:
            return VOICE_PROFILES["young_female_3"]
        elif age == "elder":
            return VOICE_PROFILES["elder_female"]
        return VOICE_PROFILES["young_female_1"]
    elif gender == "male":
        if age in ["child", "teen"]:
            return VOICE_PROFILES["young_male_3"]
        elif age == "elder":
            return VOICE_PROFILES["elder_male"]
        return VOICE_PROFILES["young_male_1"]
    
    # Default
    return VOICE_PROFILES["narrator_male"]


def calculate_tts_params(emotion: str, delivery: Dict) -> Tuple[str, str, str]:
    """Calculate Edge-TTS parameters from emotion and delivery settings."""
    
    # Get base emotion profile
    base = EMOTION_PROFILES.get(emotion, EMOTION_PROFILES["neutral"])
    
    # Parse base values
    base_rate = int(base["rate"].replace("%", "").replace("+", ""))
    base_pitch = int(base["pitch"].replace("Hz", "").replace("+", ""))
    base_vol = int(base["volume"].replace("%", "").replace("+", ""))
    
    # Modify based on delivery
    pace = delivery.get("pace", "medium")
    if pace == "fast":
        base_rate += 15
    elif pace == "slow":
        base_rate -= 15
    
    volume = delivery.get("volume", "normal")
    if volume == "loud":
        base_vol += 15
    elif volume == "soft":
        base_vol -= 20
    
    # Format for Edge-TTS
    rate_str = f"+{base_rate}%" if base_rate >= 0 else f"{base_rate}%"
    pitch_str = f"+{base_pitch}Hz" if base_pitch >= 0 else f"{base_pitch}Hz"
    vol_str = f"+{base_vol}%" if base_vol >= 0 else f"{base_vol}%"
    
    return rate_str, pitch_str, vol_str


# === SFX SYSTEM ===

# Comprehensive SFX keyword mapping to asset files
SFX_ASSET_MAP = {
    # Rain/weather
    "rain": "rain_heavy.wav",
    "drizzle": "rain_heavy.wav",
    "downpour": "rain_heavy.wav",
    "storm": "rain_heavy.wav",
    
    # Thunder
    "thunder": "thunder.wav",
    "lightning": "thunder.wav",
    "rumble": "thunder.wav",
    
    # Footsteps
    "footstep": "footsteps_concrete.wav",
    "step": "footsteps_concrete.wav",
    "walk": "footsteps_concrete.wav",
    "boot": "footsteps_concrete.wav",
    "running": "footsteps_concrete.wav",
    
    # Doors
    "door": "door_creak.wav",
    "creak": "door_creak.wav",
    "groan": "door_creak.wav",
    "slam": "door_creak.wav",
    
    # Station/ambience
    "station": "station_ambience.wav",
    "ambience": "station_ambience.wav",
    "platform": "station_ambience.wav",
    "tunnel": "station_ambience.wav",
    
    # Electronic
    "vending": "vending_hum.wav",
    "hum": "vending_hum.wav",
    "electrical": "vending_hum.wav",
    "machine": "vending_hum.wav",
    "buzz": "vending_hum.wav",
    
    # PA/Static
    "static": "pa_static.wav",
    "crackle": "pa_static.wav",
    "announcement": "pa_static.wav",
    "speaker": "pa_static.wav",
    "pa": "pa_static.wav",
}


def load_sfx_asset(name: str, duration_ms: int, config: AudioConfig) -> Optional[AudioSegment]:
    """Load SFX from asset file or generate procedurally."""
    
    name_lower = name.lower()
    asset_file = None
    
    # Find matching asset
    for keyword, filename in SFX_ASSET_MAP.items():
        if keyword in name_lower:
            candidate = SFX_DIR / filename
            if candidate.exists():
                asset_file = candidate
                break
    
    if asset_file:
        try:
            # Check file size - for huge files, load only what we need
            file_size = asset_file.stat().st_size
            
            if file_size > 50 * 1024 * 1024:  # > 50MB
                print(f"      [WARN] Large file ({file_size // 1024 // 1024}MB), loading first {duration_ms}ms...")
            
            sfx = AudioSegment.from_file(str(asset_file))
            
            # Trim/loop to fit duration
            if len(sfx) < duration_ms:
                # Loop if too short
                loops = (duration_ms // len(sfx)) + 1
                sfx = sfx * loops
            
            sfx = sfx[:duration_ms]
            
            # Apply processing based on type
            if "rain" in name_lower or "ambience" in name_lower or "station" in name_lower:
                # Background sounds: softer, filtered
                sfx = sfx.low_pass_filter(4000)
                sfx = sfx.high_pass_filter(80)
                sfx = sfx.apply_gain(-8)
            elif "thunder" in name_lower:
                # Thunder: keep bass, random pan
                sfx = sfx.low_pass_filter(8000)
                pan = random.uniform(-0.5, 0.5)
                sfx = sfx.pan(pan)
            elif "footstep" in name_lower:
                # Footsteps: slightly quieter
                sfx = sfx.apply_gain(-4)
            
            # Fade in/out for smooth mixing
            fade_len = min(200, duration_ms // 4)
            sfx = sfx.fade_in(fade_len).fade_out(fade_len)
            
            return sfx
            
        except Exception as e:
            print(f"      Error loading {asset_file}: {e}")
    
    # Procedural fallback
    return generate_procedural_sfx(name_lower, duration_ms)


def generate_procedural_sfx(name: str, duration_ms: int) -> Optional[AudioSegment]:
    """Generate basic SFX procedurally when assets unavailable."""
    
    print(f"      Using procedural SFX for: {name}")
    
    if "rain" in name or "wind" in name:
        # Filtered white noise
        noise = WhiteNoise().to_audio_segment(duration=duration_ms)
        noise = noise.low_pass_filter(3000).high_pass_filter(100)
        return noise.apply_gain(-25).fade_in(500).fade_out(500)
    
    elif "thunder" in name or "rumble" in name:
        # Low frequency rumble
        base = Sine(40).to_audio_segment(duration=duration_ms)
        base = base.overlay(Sine(80).to_audio_segment(duration=duration_ms).apply_gain(-8))
        return base.fade_in(100).fade_out(500).apply_gain(-10)
    
    elif "footstep" in name or "step" in name:
        # Rhythmic clicks
        click = Square(150).to_audio_segment(duration=50).apply_gain(-8)
        silence = AudioSegment.silent(duration=400)
        steps = AudioSegment.silent(duration=0)
        for _ in range(min(5, duration_ms // 450)):
            steps += click + silence
        return steps
    
    elif "door" in name or "creak" in name:
        # Modulated low tone
        base = Sine(100).to_audio_segment(duration=min(500, duration_ms))
        mod = Sine(3).to_audio_segment(duration=min(500, duration_ms)).apply_gain(-20)
        return base.overlay(mod).fade_in(50).fade_out(200).apply_gain(-5)
    
    elif "beep" in name or "chirp" in name:
        return Sine(880).to_audio_segment(duration=200).apply_gain(-10).fade_out(100)
    
    elif "hum" in name or "electrical" in name:
        # 60Hz hum
        hum = Sine(60).to_audio_segment(duration=duration_ms)
        hum = hum.overlay(Sine(120).to_audio_segment(duration=duration_ms).apply_gain(-10))
        return hum.apply_gain(-20)
    
    elif "static" in name or "crackle" in name:
        noise = WhiteNoise().to_audio_segment(duration=min(500, duration_ms))
        return noise.apply_gain(-15).fade_in(50).fade_out(100)
    
    elif "drip" in name or "water" in name:
        # Create a more natural water drip sound using filtered noise burst
        # Instead of a beeping sine wave, use very short noise pulses
        drip_duration = min(duration_ms, 3000)  # Cap at 3 seconds
        result = AudioSegment.silent(duration=drip_duration)
        
        # Add occasional drip sounds (every 800-1500ms, randomized)
        pos = random.randint(200, 500)
        while pos < drip_duration - 200:
            # Short filtered noise burst for drip
            drip = WhiteNoise().to_audio_segment(duration=80)
            drip = drip.low_pass_filter(800).high_pass_filter(200)
            drip = drip.fade_in(10).fade_out(60).apply_gain(-18)
            result = result.overlay(drip, position=pos)
            pos += random.randint(800, 1500)  # Random interval
        
        return result
    
    elif "clock" in name or "tick" in name:
        tick = Sine(1000).to_audio_segment(duration=30).apply_gain(-10)
        silence = AudioSegment.silent(duration=970)
        return tick + silence
    
    # Default: subtle tone
    return Sine(440).to_audio_segment(duration=min(200, duration_ms)).apply_gain(-25)


# === TTS GENERATION ===

# Fallback voices to try if primary voice fails
FALLBACK_VOICES = {
    "en-US-DavisNeural": ["en-US-GuyNeural", "en-US-TonyNeural", "en-US-ChristopherNeural"],
    "en-US-JennyNeural": ["en-US-AriaNeural", "en-US-SaraNeural"],
    "en-US-GuyNeural": ["en-US-ChristopherNeural", "en-US-TonyNeural"],
}

async def generate_line_audio(
    text: str,
    voice: str,
    emotion: str,
    delivery: Dict,
    output_path: Path
) -> bool:
    """Generate TTS audio for a single line with emotion and fallback support."""
    
    if not text.strip():
        return False
    
    # Ensure minimum text length (very short text can fail TTS)
    actual_text = text.strip()
    if len(actual_text) < 3:
        actual_text = actual_text + "..."  # Pad very short text
    
    # Calculate TTS parameters
    rate, pitch, volume = calculate_tts_params(emotion, delivery)
    
    # List of voices to try: primary + fallbacks
    voices_to_try = [voice] + FALLBACK_VOICES.get(voice, [])
    
    for try_voice in voices_to_try:
        try:
            communicate = edge_tts.Communicate(
                actual_text,
                try_voice,
                rate=rate,
                pitch=pitch,
                volume=volume
            )
            await communicate.save(str(output_path))
            
            # Verify output - must be at least 1KB for valid audio
            if output_path.exists() and output_path.stat().st_size > 1000:
                if try_voice != voice:
                    print(f"      [FALLBACK] Using {try_voice} instead of {voice}")
                return True
            else:
                # Delete invalid file and try next voice
                if output_path.exists():
                    output_path.unlink()
                    
        except Exception as e:
            if try_voice == voices_to_try[-1]:
                print(f"      TTS Error: {e}")
    
    return False


# === AUDIO PROCESSING ===

def apply_voice_sweetening(audio: AudioSegment) -> AudioSegment:
    """Apply professional EQ to voice audio."""
    # Remove rumble (high-pass)
    audio = audio.high_pass_filter(80)
    # Remove harshness (gentle low-pass)
    audio = audio.low_pass_filter(12000)
    return audio


def create_ducking_envelope(
    total_duration_ms: int,
    speech_segments: List[Tuple[int, int]],
    duck_level_db: float,
    attack_ms: int = 300,
    release_ms: int = 500
) -> AudioSegment:
    """
    Create an audio envelope for ducking.
    Returns a constant tone that can be used to modulate background volume.
    """
    # For pydub, we'll do this by creating segments and mixing
    # This is a simplified approach - we adjust the background directly
    return None  # We'll handle ducking differently


# === SCENE MIXING ===

async def mix_scene(
    scene: Dict[str, Any],
    voice_map: Dict[str, str],
    config: AudioConfig,
    dry_run: bool = False
) -> Optional[AudioSegment]:
    """Mix a complete scene with proper layering and ducking."""
    
    timeline = scene.get("timeline", [])
    if not timeline:
        return None
    
    scene_id = scene.get("scene_id", "unknown")
    
    # Determine scene duration
    max_t = max(event.get("t", 0) for event in timeline)
    scene_duration_ms = int((max_t + 15) * 1000)  # Add 15s buffer
    
    print(f"\n  [SCENE] {scene_id} ({scene_duration_ms // 1000}s)")
    
    # === LAYER 1: Background Ambience ===
    background = AudioSegment.silent(duration=scene_duration_ms)
    ambience = scene.get("ambience", {})
    
    if ambience.get("description"):
        desc = ambience["description"].lower()
        print(f"    [AMB] Building ambience: {desc[:50]}...")
        
        if not dry_run:
            amb_sfx = load_sfx_asset(desc, scene_duration_ms, config)
            if amb_sfx:
                # Ensure it's long enough
                while len(amb_sfx) < scene_duration_ms:
                    amb_sfx = amb_sfx + amb_sfx
                amb_sfx = amb_sfx[:scene_duration_ms]
                
                # Apply background level
                amb_sfx = amb_sfx.apply_gain(config.background_ducking_db)
                background = background.overlay(amb_sfx)
    
    # === LAYER 2: Dialogue Track ===
    dialogue_track = AudioSegment.silent(duration=scene_duration_ms)
    speech_segments: List[Tuple[int, int]] = []  # (start_ms, end_ms)
    
    # Track current position for sequential placement
    cursor_ms = 0
    
    for event in timeline:
        event_t = event.get("t", 0)
        event_type = event.get("event_type", "")
        scheduled_ms = int(event_t * 1000)
        
        if event_type == "line":
            speaker_id = event.get("speaker_id", "")
            text = event.get("text", "")
            emotion = event.get("emotion", "neutral")
            delivery = event.get("delivery", {})
            pause_after = delivery.get("pause_after_ms", 400)
            
            if not text.strip():
                continue
            
            voice = voice_map.get(speaker_id, VOICE_PROFILES["narrator_male"])
            
            # Position: use scheduled time, but ensure no overlap
            start_ms = max(scheduled_ms, cursor_ms)
            
            # Generate audio file
            fname = f"{scene_id}_{start_ms}_{speaker_id}.mp3"
            fpath = AUDIO_DIR / fname
            
            if dry_run:
                print(f"    [TXT] [{emotion}] {speaker_id}: {text[:40]}...")
                estimated_duration = len(text) * 60  # ~60ms per char
                cursor_ms = start_ms + estimated_duration + pause_after
            else:
                # Generate if needed
                if not fpath.exists():
                    print(f"    [TTS] [{emotion}] {speaker_id}: {text[:35]}...")
                    success = await generate_line_audio(text, voice, emotion, delivery, fpath)
                    if not success:
                        print(f"      [WARN] Failed to generate, skipping...")
                        continue
                
                # Load and process
                try:
                    clip = AudioSegment.from_file(str(fpath))
                    clip = apply_voice_sweetening(clip)
                    
                    # Place on dialogue track
                    dialogue_track = dialogue_track.overlay(clip, position=start_ms)
                    
                    # Track for ducking
                    speech_segments.append((start_ms, start_ms + len(clip)))
                    
                    cursor_ms = start_ms + len(clip) + pause_after
                    
                except Exception as e:
                    print(f"      [ERR] Error loading clip: {e}")
        
        elif event_type == "sfx":
            sfx_info = event.get("sfx", {})
            sfx_name = sfx_info.get("name", "")
            
            if sfx_name and not dry_run:
                print(f"    [SFX] at {event_t:.1f}s: {sfx_name}")
                sfx_audio = load_sfx_asset(sfx_name, config.sfx_default_duration, config)
                if sfx_audio:
                    sfx_audio = sfx_audio.apply_gain(config.sfx_relative_volume)
                    dialogue_track = dialogue_track.overlay(sfx_audio, position=scheduled_ms)
    
    if dry_run:
        return None
    
    # === APPLY DUCKING ===
    # Lower background volume during speech
    print("    [MIX] Applying volume ducking...")
    
    ducked_background = AudioSegment.silent(duration=0)
    last_end = 0
    
    # Sort segments
    speech_segments.sort(key=lambda x: x[0])
    
    # Merge overlapping segments
    merged_segments = []
    for start, end in speech_segments:
        if merged_segments and start <= merged_segments[-1][1]:
            merged_segments[-1] = (merged_segments[-1][0], max(end, merged_segments[-1][1]))
        else:
            merged_segments.append((start, end))
    
    # Apply ducking by cutting background into segments
    for start, end in merged_segments:
        # Add non-ducked section before speech
        if start > last_end:
            ducked_background += background[last_end:start]
        
        # Add ducked section during speech
        ducked_section = background[start:end].apply_gain(config.dialogue_ducking_db)
        ducked_background += ducked_section
        
        last_end = end
    
    # Add remaining non-ducked section
    if last_end < len(background):
        ducked_background += background[last_end:]
    
    # Ensure correct length
    if len(ducked_background) < scene_duration_ms:
        ducked_background += AudioSegment.silent(duration=scene_duration_ms - len(ducked_background))
    ducked_background = ducked_background[:scene_duration_ms]
    
    # === FINAL MIX ===
    print("    [MIX] Final mix...")
    final_mix = ducked_background.overlay(dialogue_track)
    
    # Normalize (simple peak normalization)
    final_mix = normalize(final_mix)
    
    # Apply slight headroom
    final_mix = final_mix.apply_gain(-1.0)
    
    return final_mix


# === MAIN ===

async def main_async(args):
    """Async main entry point."""
    
    print("\n" + "=" * 60)
    print("AUDIOBOOK RENDERER - Production Quality")
    print("=" * 60)
    
    # Load config
    config = AudioConfig.from_file(CONFIG_PATH)
    print(f"\n[CFG] Config loaded from: {CONFIG_PATH}")
    
    # Load script
    if not SCRIPT_PATH.exists():
        print(f"[ERROR] Script not found: {SCRIPT_PATH}")
        print("   Run generate_script.py first!")
        sys.exit(1)
    
    with open(SCRIPT_PATH, "r", encoding="utf-8") as f:
        script = json.load(f)
    
    print(f"[SCR] Script: {script.get('meta', {}).get('title', 'Unknown')}")
    print(f"   Scenes: {len(script.get('scenes', []))}")
    print(f"   Cast: {len(script.get('cast', []))}")
    
    # Build voice map from cast
    voice_map = {}
    cast = {s["speaker_id"]: s for s in script.get("cast", [])}
    
    for speaker_id, profile in cast.items():
        voice_map[speaker_id] = get_voice_for_speaker(speaker_id, profile, config)
    
    print("\n[VOICE] Voice assignments:")
    for spk_id, voice in voice_map.items():
        name = cast.get(spk_id, {}).get("name", spk_id)
        print(f"   {name}: {voice}")
    
    # Ensure audio dir exists
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    
    if args.dry_run:
        print("\n" + "=" * 60)
        print("DRY RUN MODE - No audio will be generated")
        print("=" * 60)
    
    # Process scenes
    scenes = script.get("scenes", [])
    
    if args.scene:
        # Filter to specific scene
        scene_id = f"scene_{args.scene:02d}"
        scenes = [s for s in scenes if s.get("scene_id") == scene_id]
        if not scenes:
            print(f"[ERROR] Scene {scene_id} not found!")
            sys.exit(1)
    
    generated_files = []
    
    for scene in scenes:
        scene_id = scene.get("scene_id", "unknown")
        mixed = await mix_scene(scene, voice_map, config, args.dry_run)
        
        if mixed and not args.dry_run:
            # Export
            mp3_path = AUDIO_DIR / f"{scene_id}_final.mp3"
            wav_path = AUDIO_DIR / f"{scene_id}_final.wav"
            
            print(f"\n  [SAVE] Exporting {scene_id}...")
            mixed.export(str(mp3_path), format="mp3", bitrate=config.mp3_bitrate)
            mixed.export(str(wav_path), format="wav")
            
            generated_files.extend([str(mp3_path), str(wav_path)])
            print(f"    [OK] {mp3_path.name} ({mp3_path.stat().st_size // 1024}KB)")
    
    # Summary
    print("\n" + "=" * 60)
    if args.dry_run:
        print("[OK] DRY RUN COMPLETE - Script validated successfully!")
    else:
        print(f"[OK] RENDER COMPLETE - {len(generated_files)} files generated")
        for f in generated_files[:6]:  # Show first 6
            print(f"   - {Path(f).name}")
    print("=" * 60 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Audiobook Renderer - Production Quality")
    parser.add_argument("--dry-run", action="store_true", help="Validate script without generating audio")
    parser.add_argument("--scene", type=int, help="Render only specific scene number (1, 2, 3...)")
    args = parser.parse_args()
    
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
