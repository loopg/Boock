# Voice Casting Guidelines

## Overview

This document outlines the voice casting decisions for "The Copper Key - Chapter 3: Rain on Platform Nine" audiobook production using Microsoft Edge-TTS (Azure Neural Voices).

## Cast

### 1. Narrator
**Character Profile:**
- Role: Omniscient third-person narrator
- Age: Adult (30-50)
- Gender Presentation: Male
- Tone: Atmospheric, slightly noir, authoritative yet engaging
- Emotional Range: Neutral to serious, with occasional tension

**Voice Selection: `en-US-GuyNeural`**

**Reasoning:**
- GuyNeural provides a mature, resonant voice ideal for atmospheric storytelling
- Clear articulation suitable for complex narrative passages
- Capable of conveying both calm narration and building tension
- Distinct from character voices to maintain narrative separation

**Alternative Options:**
- `en-US-DavisNeural` - Deeper, more authoritative
- `en-US-ChristopherNeural` - Warmer, more conversational

---

### 2. Mira
**Character Profile:**
- Role: Protagonist, young woman
- Age: Teen/Young Adult (17-22)
- Gender Presentation: Female
- Tone: Anxious but determined, curious, vulnerable yet brave
- Emotional Range: Fearful, surprised, determined, whispering

**Voice Selection: `en-US-JennyNeural`**

**Reasoning:**
- JennyNeural offers a clear, youthful female voice
- Excellent emotional range for conveying anxiety and determination
- Natural-sounding delivery that feels authentic for a young protagonist
- Can handle both quiet, fearful moments and assertive dialogue

**Alternative Options:**
- `en-US-AriaNeural` - Slightly more mature, professional tone
- `en-US-SaraNeural` - Softer, more vulnerable quality

---

### 3. Jonah
**Character Profile:**
- Role: Mysterious young man, guide/protector
- Age: Teen/Young Adult (18-23)
- Gender Presentation: Male
- Tone: Calm yet urgent, measured, slightly mysterious
- Emotional Range: Serious, urgent, fearful (controlled)

**Voice Selection: `en-US-AndrewNeural`**

**Reasoning:**
- AndrewNeural provides a balanced male voice with controlled energy
- Can convey both calm authority and underlying urgency
- Distinct from narrator (younger, less resonant)
- Natural delivery for quick, tense dialogue exchanges

**Alternative Options:**
- `en-US-EricNeural` - Slightly warmer, more approachable
- `en-US-BrianNeural` - More energetic, youthful

---

## Voice Distinctness Matrix

| Voice Pair | Differentiation | Notes |
|------------|----------------|-------|
| Narrator vs. Mira | Gender, Age, Tone | Clear separation between narration and character |
| Narrator vs. Jonah | Age, Tone | Narrator more resonant, Jonah more urgent |
| Mira vs. Jonah | Gender | Obvious distinction |

## Edge-TTS Voice Characteristics

### Available Neural Voices (en-US)
- **Male Adult**: GuyNeural, DavisNeural, ChristopherNeural, TonyNeural
- **Male Young**: AndrewNeural, EricNeural, BrianNeural
- **Female Adult**: AriaNeural, JennyNeural, MichelleNeural
- **Female Young**: SaraNeural, AshleyNeural, CoraNeural

### Voice Quality Notes
- All neural voices support SSML prosody controls (rate, pitch, volume)
- Emotion is approximated via parameter combinations, not native emotion models
- Voices maintain consistency across different emotional deliveries
- Best results with natural, conversational text (avoid overly complex sentences)

## Emotion Mapping

### Emotion Profiles Used
| Emotion | Rate | Pitch | Volume | Use Cases |
|---------|------|-------|--------|-----------|
| neutral | +0% | +0Hz | 100% | Standard narration |
| fearful | +10% | +5Hz | 85% | Mira sensing danger |
| surprised | +20% | +25Hz | 105% | Mira's reactions |
| whispering | -5% | -10Hz | 60% | Quiet, tense moments |
| serious | -5% | -5Hz | 95% | Jonah's warnings |
| determined | +5% | +5Hz | 100% | Mira's resolve |

## Implementation Notes

1. **Voice Consistency**: Each speaker_id maps to exactly one voice throughout the production
2. **Emotion Variation**: Emotions modify base voice parameters but maintain recognizable voice identity
3. **Volume Balancing**: All voices normalized to consistent loudness levels in post-processing
4. **Quality Settings**: Generate at highest available quality (48kHz, 320kbps for MP3)

## Testing Recommendations

1. Generate sample lines for each character with different emotions
2. Verify voice distinctness in mixed dialogue scenes
3. Check emotion variations don't break voice consistency
4. Validate volume levels across all speakers
5. Test whispering/soft delivery is audible but distinct

## External Asset Integration

If using external TTS providers or voice actors:
- Maintain similar age/gender/tone profiles
- Match emotional range capabilities
- Ensure consistent audio quality (sample rate, bit depth)
- Normalize loudness to -16 LUFS for audiobook standard
