# Audiobook Generator

Generate production-quality audiobooks with multi-speaker dialogue, emotions, and sound effects.

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

Also install **FFmpeg** (required for audio processing):
- **Windows**: Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add to PATH
- **macOS**: `brew install ffmpeg`
- **Linux**: `sudo apt-get install ffmpeg`

### 2. Set API Key

Create a `.env` file or set environment variable:

```bash
# For Google Gemini (default)
export GOOGLE_API_KEY="your-api-key"

# Or for OpenAI
export OPENAI_API_KEY="your-api-key"
```

### 3. Add Your Chapter

Place your chapter text in `../chapter.txt` (one directory up from this folder).

### 4. Run the Pipeline

**Option A: Full Pipeline (Recommended)**
```bash
python main.py
```

This runs everything: script generation → audio rendering for all scenes.

**Option B: Step by Step**

```bash
# Generate script from chapter text
python generate_script.py

# Render all scenes
python render_audio_final.py

# Or render a specific scene
python render_audio_final.py --scene 1
python render_audio_final.py --scene 2
```

**Option C: Dry Run (validate without generating audio)**
```bash
python render_audio_final.py --dry-run
```

## Output

After running, find your audiobook in:
- `audio/scene_01_final.mp3` - Scene 1 audio
- `audio/scene_02_final.mp3` - Scene 2 audio
- `audio/scene_03_final.mp3` - Scene 3 audio

## Configuration

Edit `config.json` to customize:

```json
{
  "llm_provider": "google",           // or "openai", "anthropic"
  "voice_mapping": {
    "spk_narrator": "en-US-GuyNeural",
    "spk_mira": "en-US-JennyNeural",
    "spk_jonah": "en-US-DavisNeural"
  },
  "mixing": {
    "background_ducking_db": -12,     // Lower = quieter background
    "target_lufs": -16                // Loudness standard
  }
}
```

## Project Structure

```
output/
├── main.py                 # Full pipeline orchestrator
├── generate_script.py      # Script generation (LLM)
├── render_audio_final.py   # Audio rendering
├── config.json             # Configuration
├── script/
│   └── audio_script.json   # Generated script
├── audio/
│   └── scene_*_final.mp3   # Output audio files
└── prompts/                # LLM prompts
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `edge-tts not installed` | `pip install edge-tts` |
| `pydub not installed` | `pip install pydub` |
| `FFmpeg not found` | Install FFmpeg and add to PATH |
| `API key not found` | Set environment variable (see step 2) |
| TTS fails for a voice | Script auto-tries fallback voices |

## Credits

- **TTS**: Microsoft Edge-TTS (Azure Neural Voices)
- **Audio**: pydub + FFmpeg
- **LLM**: Google Gemini / OpenAI / Anthropic
