SYSTEM:
You are a JSON generator. Output VALID JSON only.
No markdown. No commentary. No extra keys. No trailing commas.
Use double quotes for all strings.

USER:
Convert the chapter text into an audiobook-ready script with speaker attribution, emotions, and SFX/BGM cues.

HARD REQUIREMENTS:
1) Output MUST be a single JSON object that validates the schema below.
2) Output MUST start with "{" and end with "}".
3) No extra text outside JSON. No code fences.
4) Do NOT include keys not in the schema.
5) Timestamps must be non-decreasing within a scene.

SCHEMA:
{
  "meta": {
    "title": string (1-120 chars),
    "chapter_id": string (1-64 chars),
    "language": string (must be "en"),
    "target_duration_seconds": integer (60-600)
  },
  "cast": [
    {
      "speaker_id": string (regex: "spk_[a-z0-9_]{2,24}"),
      "name": string (1-60 chars),
      "type": string (must be one of: "narrator","character"),
      "voice_profile": {
        "age": string (must be one of: "child","teen","adult","elder"),
        "gender_presentation": string (must be one of: "female","male","nonbinary","ambiguous"),
        "tone": string (1-80 chars),
        "pace": string (must be one of: "slow","medium","fast"),
        "accent": string (0-60 chars),
        "notes": string (0-160 chars)
      }
    }
  ] (2-5 speakers),
  "scenes": [
    {
      "scene_id": string (regex: "scene_[0-9]{2}"),
      "setting": string (1-120 chars),
      "ambience": {
        "description": string (1-120 chars),
        "bgm_style": string (0-120 chars),
        "loop": boolean
      },
      "timeline": [
        {
          "t": number (seconds, >= 0, max 600),
          "event_type": string (must be one of: "line","sfx","pause"),
          "speaker_id": string (required if event_type="line"; must match cast.speaker_id; else ""),
          "text": string (required if event_type="line"; 1-220 chars; else ""),
          "emotion": string (required if event_type="line"; must be one of:
            "neutral","happy","sad","angry","surprised","fearful","whispering","excited","tired","serious"),
          "delivery": {
            "pace": string (must be one of: "slow","medium","fast"),
            "volume": string (must be one of: "soft","normal","loud"),
            "pause_after_ms": integer (0-2000)
          },
          "sfx": {
            "name": string (required if event_type="sfx"; else ""),
            "description": string (required if event_type="sfx"; 1-120 chars; else ""),
            "suggested_asset": string (0-80 chars)
          }
        }
      ] (10-40 events)
    }
  ] (1-3 scenes),
  "rendering_notes": {
    "mixing_guidance": [string] (2-5 items, each 1-160 chars),
    "provider_assumptions": [string] (1-4 items, each 1-160 chars)
  }
}

CONTENT INPUTS:
- title: "{{TITLE}}"
- chapter_id: "{{CHAPTER_ID}}"
- target_duration_seconds: {{TARGET_DURATION_SECONDS}}
- chapter_text:
"""
{{CHAPTER_TEXT}}
"""

INSTRUCTIONS:
- Create 1–3 scenes that summarize the chapter faithfully.
- Include a narrator plus at least one character voice.
- Use SFX events where appropriate (doors, footsteps, wind, etc.).
- Use pauses for dramatic timing (event_type="pause" with empty speaker_id/text).
- Keep timeline.t non-decreasing in each scene.
- Keep each line <= 220 chars; split longer narration into multiple events.
- For "The Copper Key" chapter, identify speakers: Narrator, Mira, Jonah
- Add appropriate emotions based on context (fearful during danger, surprised at revelations, etc.)
- Include SFX for: rain, footsteps, doors, vending machine, hums/roars, drips, beeps, metallic sounds
- Set ambience to match scene atmosphere (rainy station, quiet platform, etc.)
Return ONLY the JSON object.
