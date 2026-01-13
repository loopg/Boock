# The Copper Key - Audiobook Generation (Variant B)

## 🎯 Project Complete!

Successfully generated a production-ready audiobook from "The Copper Key - Chapter 3: Rain on Platform Nine" with multi-speaker TTS, emotions, and SFX/BGM integration.

## 📊 Quick Stats

- **Scenes Generated:** 3
- **Speakers:** 3 (Narrator, Mira, Jonah)
- **Timeline Events:** ~150
- **Audio Files:** 6 main scenes (MP3 + WAV) + individual line clips
- **SFX Types:** 11+ (rain, wind, thunder, footsteps, doors, etc.)
- **Emotions:** 12 (neutral, fearful, surprised, whispering, etc.)
- **Total Output Size:** ~10MB

## 🚀 Quick Start

### Generate Script
```bash
cd output
python generate_script.py
```

### Render Audio
```bash
python render_audio.py
```

### Dry-Run (Validation Only)
```bash
python render_audio.py --dry-run
```

## 📁 Output Structure

```
output/
├── script/
│   ├── audio_script.json    # Generated script (63KB)
│   └── audio_script.md       # Human-readable version
├── audio/
│   ├── scene_01.mp3          # Scene 1 mixed audio (368KB)
│   ├── scene_01.wav          # Scene 1 WAV (4MB)
│   ├── scene_02.mp3          # Scene 2 mixed audio (360KB)
│   ├── scene_02.wav          # Scene 2 WAV (3.9MB)
│   ├── scene_03.mp3          # Scene 3 mixed audio
│   ├── scene_03.wav          # Scene 3 WAV
│   └── scene_*_*.mp3         # Individual line clips
├── assets/
│   └── sfx_cue_sheet.json    # SFX timing reference (4.4KB)
├── prompts/
│   ├── script_prompt.md      # LLM prompt template
│   └── casting_prompt.md     # Voice casting guide
├── manifest.json             # Complete metadata
└── README.md                 # Full documentation
```

## 🎙️ Voice Cast

| Character | Voice | Description |
|-----------|-------|-------------|
| **Narrator** | en-US-GuyNeural | Mature, resonant male voice |
| **Mira** | en-US-JennyNeural | Youthful female, anxious/determined |
| **Jonah** | en-US-AndrewNeural | Balanced male, calm/urgent |

## ✨ Features Implemented

### ✅ Script Generation
- Strict JSON schema with validation
- 1-3 scenes with timeline events
- Speaker attribution and emotions
- SFX cues with timestamps
- Background ambience specifications

### ✅ Audio Rendering
- Multi-speaker TTS with distinct voices
- 12 emotion profiles via SSML
- Timeline-based mixing
- Volume ducking during dialogue
- High-quality export (320kbps MP3, 48kHz WAV)

### ✅ SFX/BGM
- Programmatic SFX generation
- 11+ SFX types (rain, thunder, footsteps, etc.)
- Background ambience loops
- Precise timestamp placement
- SFX cue sheet for reference

### ✅ Documentation
- Complete README with usage guide
- Manifest with generation metadata
- Voice casting guidelines
- Troubleshooting guide
- Human-readable script markdown

## 🎧 Listen to the Results

The generated audio files are in the `output/audio/` directory:
- `scene_01.mp3` - Opening scene (rain, station entrance)
- `scene_02.mp3` - Inside the library
- `scene_03.mp3` - The encounter and escape

## 📖 Full Documentation

See [output/README.md](output/README.md) for complete documentation including:
- Prerequisites and installation
- API key configuration
- Full pipeline usage
- Customization options
- Troubleshooting
- Architecture details

## 🔧 Configuration

Edit `output/config.json` to customize:
- LLM provider (OpenAI, Anthropic, Google)
- Audio quality settings
- Mixing parameters
- Voice mappings
- SFX durations

## 🎯 Requirements Met

All Variant B requirements successfully implemented:

- ✅ Audio script generation with structured JSON
- ✅ Multi-speaker support (narrator + 2 characters minimum)
- ✅ Emotion tags and delivery controls
- ✅ SFX/BGM cues with timestamps
- ✅ Distinct voices for each speaker
- ✅ Timeline-based mixing
- ✅ Complete output structure
- ✅ Manifest with metadata
- ✅ Clean, reproducible pipeline
- ✅ Comprehensive documentation

## 🚀 Next Steps for Production

1. **Replace Programmatic SFX** with professional assets
2. **Professional Mastering** using Audacity or Reaper
3. **Upgrade TTS** to ElevenLabs for native emotions (optional)
4. **Add Music Score** for BGM
5. **Normalize to -16 LUFS** for audiobook standard

## 📝 Known Limitations

- Emotions approximated via SSML (not native emotion models)
- Programmatic SFX are basic quality
- Simple mixing (no advanced spatial effects)
- Chapter condensed to ~5 minutes (not full text)

See `output/manifest.json` for complete limitations and recommendations.

## 🙏 Credits

- **TTS Provider:** Microsoft Edge-TTS (Azure Neural Voices)
- **Audio Processing:** pydub + FFmpeg
- **Script Generation:** Google Gemini 2.5 Flash
- **Story:** "The Copper Key" by [Author]

---

**Status:** ✅ Complete and ready for use!

For questions or issues, see [output/TROUBLESHOOTING.md](output/TROUBLESHOOTING.md)
