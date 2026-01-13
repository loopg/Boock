#!/usr/bin/env python3
"""
AUDIOBOOK GENERATOR - Main Orchestrator
========================================
Single entry point for the complete audiobook generation pipeline:
1. Generate script from chapter text (if needed)
2. Render audio with TTS, emotions, SFX
3. Update manifest with results

Usage:
    python main.py                    # Full pipeline
    python main.py --regenerate       # Force regenerate script
    python main.py --dry-run          # Validate without audio
    python main.py --scene 1          # Render scene 1 only
    python main.py --skip-script      # Skip script generation
"""

import json
import sys
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

# Paths
OUTPUT_DIR = Path(__file__).parent
PROJECT_ROOT = OUTPUT_DIR.parent
SCRIPT_PATH = OUTPUT_DIR / "script" / "audio_script.json"
MANIFEST_PATH = OUTPUT_DIR / "manifest.json"
AUDIO_DIR = OUTPUT_DIR / "audio"


def run_script_generator(force: bool = False) -> bool:
    """Run the script generator."""
    
    if SCRIPT_PATH.exists() and not force:
        print("📄 Script already exists, skipping generation...")
        print(f"   (Use --regenerate to force new generation)")
        return True
    
    print("\n" + "=" * 60)
    print("📝 STEP 1: Generating Audio Script")
    print("=" * 60)
    
    result = subprocess.run(
        [sys.executable, str(OUTPUT_DIR / "generate_script.py")],
        cwd=str(OUTPUT_DIR)
    )
    
    if result.returncode != 0:
        print("❌ Script generation failed!")
        return False
    
    return True


def run_audio_renderer(dry_run: bool = False, scene: int = None) -> bool:
    """Run the audio renderer."""
    
    print("\n" + "=" * 60)
    print("🎧 STEP 2: Rendering Audio")
    print("=" * 60)
    
    cmd = [sys.executable, str(OUTPUT_DIR / "render_audio_final.py")]
    
    if dry_run:
        cmd.append("--dry-run")
    
    if scene:
        cmd.extend(["--scene", str(scene)])
    
    result = subprocess.run(cmd, cwd=str(OUTPUT_DIR))
    
    if result.returncode != 0:
        print("❌ Audio rendering failed!")
        return False
    
    return True


def update_manifest(dry_run: bool = False) -> bool:
    """Update manifest with generation results."""
    
    if dry_run:
        print("\n📋 Skipping manifest update (dry run)")
        return True
    
    print("\n" + "=" * 60)
    print("📋 STEP 3: Updating Manifest")
    print("=" * 60)
    
    # Load existing manifest or create new
    if MANIFEST_PATH.exists():
        with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
            manifest = json.load(f)
    else:
        manifest = {}
    
    # Update generation info
    manifest["last_generated"] = datetime.now().isoformat()
    manifest["generator_version"] = "2.0.0"
    
    # List generated audio files
    audio_files = []
    if AUDIO_DIR.exists():
        for f in AUDIO_DIR.glob("*_final.*"):
            audio_files.append({
                "name": f.name,
                "size_bytes": f.stat().st_size,
                "format": f.suffix[1:].upper()
            })
    
    manifest["generated_audio"] = audio_files
    
    # Provider info
    manifest["tts_provider"] = "edge-tts (Microsoft Azure Neural Voices)"
    manifest["features"] = [
        "Multi-speaker with distinct voices",
        "Emotion-based TTS modulation (16 emotions)",
        "Professional SFX asset loading",
        "Real-time audio ducking",
        "Loudness normalization"
    ]
    
    # Known limitations
    manifest["known_limitations"] = [
        "Emotions approximated via rate/pitch/volume (Edge-TTS limitation)",
        "SFX are mixed, not spatially positioned",
        "No BGM/music score (SFX only)"
    ]
    
    # Save
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    
    print(f"   ✅ Manifest updated: {MANIFEST_PATH}")
    print(f"   📊 {len(audio_files)} audio files recorded")
    
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Audiobook Generator - Complete Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py                    # Full pipeline
    python main.py --regenerate       # Force new script
    python main.py --dry-run          # Validate only
    python main.py --scene 1          # Single scene
        """
    )
    
    parser.add_argument("--regenerate", action="store_true",
                        help="Force regenerate the audio script")
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate script and config without generating audio")
    parser.add_argument("--scene", type=int,
                        help="Render only specific scene number")
    parser.add_argument("--skip-script", action="store_true",
                        help="Skip script generation step")
    
    args = parser.parse_args()
    
    print("\n" + "🎙️ " * 20)
    print("      AUDIOBOOK GENERATOR v2.0")
    print("🎙️ " * 20)
    print(f"\n📂 Working directory: {OUTPUT_DIR}")
    
    # Step 1: Generate script
    if not args.skip_script:
        if not run_script_generator(force=args.regenerate):
            sys.exit(1)
    
    # Step 2: Render audio
    if not run_audio_renderer(dry_run=args.dry_run, scene=args.scene):
        sys.exit(1)
    
    # Step 3: Update manifest
    if not update_manifest(dry_run=args.dry_run):
        sys.exit(1)
    
    # Done
    print("\n" + "=" * 60)
    if args.dry_run:
        print("✅ DRY RUN COMPLETE - All validation passed!")
    else:
        print("✅ AUDIOBOOK GENERATION COMPLETE!")
        print(f"\n   Audio files are in: {AUDIO_DIR}")
        print("   Listen to scene_*_final.mp3 files")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
