#!/usr/bin/env python3
"""
Generate audiobook script from chapter text using LLM API.
Supports OpenAI, Anthropic, and Google Gemini.
"""

import json
import os
import sys
import re
from pathlib import Path
from typing import Dict, Any, Optional

# Try to load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    # Load .env from project root (parent of output directory)
    env_path = Path(__file__).parent.parent / ".env"
    env_path_output = Path(__file__).parent / ".env"
    
    loaded = False
    if env_path.exists():
        load_dotenv(env_path)
        loaded = True
        print(f"Loaded .env from: {env_path}")
    # Also try .env in output directory
    if env_path_output.exists():
        load_dotenv(env_path_output, override=True)
        loaded = True
        print(f"Loaded .env from: {env_path_output}")
    
    if not loaded:
        print(f"Warning: No .env file found. Checked:")
        print(f"  - {env_path}")
        print(f"  - {env_path_output}")
        print("  Make sure your .env file is in one of these locations.")
except ImportError:
    # python-dotenv not installed, skip .env loading
    print("Warning: python-dotenv not installed. Install with: pip install python-dotenv")
    print("  Or set environment variables directly in your shell.")

# Try to import LLM libraries
try:
    import openai
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

try:
    import anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False

# Try to import Google Gemini
try:
    # Try new package first
    try:
        import google.genai as genai
        HAS_GOOGLE = True
        GOOGLE_PACKAGE = "new"
    except ImportError:
        # Fallback to old package (deprecated but still works)
        import warnings
        warnings.filterwarnings("ignore", category=FutureWarning)
        import google.generativeai as genai
        HAS_GOOGLE = True
        GOOGLE_PACKAGE = "old"
except ImportError:
    HAS_GOOGLE = False
    GOOGLE_PACKAGE = None

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
CHAPTER_PATH = PROJECT_ROOT / "chapter.txt"
SCRIPT_DIR = Path(__file__).parent / "script"
PROMPT_PATH = Path(__file__).parent / "prompts" / "script_prompt.md"
CONFIG_PATH = Path(__file__).parent / "config.json"
OUTPUT_SCRIPT = SCRIPT_DIR / "audio_script.json"

def load_config() -> Dict[str, Any]:
    """Load configuration from config.json."""
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "llm_provider": "openai",
        "llm_model": "gpt-4o-mini",
        "api_key_env_var": "OPENAI_API_KEY"
    }

def load_prompt_template() -> str:
    """Load the script generation prompt template."""
    if PROMPT_PATH.exists():
        with open(PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    raise FileNotFoundError(f"Prompt template not found at {PROMPT_PATH}")

def load_chapter_text() -> str:
    """Load chapter text from chapter.txt."""
    if not CHAPTER_PATH.exists():
        raise FileNotFoundError(f"Chapter file not found at {CHAPTER_PATH}")
    with open(CHAPTER_PATH, "r", encoding="utf-8") as f:
        return f.read()

def extract_title_and_chapter(chapter_text: str) -> tuple[str, str]:
    """Extract title and chapter ID from chapter text."""
    lines = chapter_text.strip().split("\n", 2)
    title = "The Copper Key"
    chapter_id = "chapter_03"
    
    if lines[0].startswith("Title:"):
        title = lines[0].replace("Title:", "").strip()
    if len(lines) > 1 and "Chapter" in lines[1]:
        # Extract chapter number
        match = re.search(r"Chapter\s+(\d+)", lines[1])
        if match:
            chapter_id = f"chapter_{match.group(1).zfill(2)}"
    
    return title, chapter_id

def call_openai(prompt: str, model: str, api_key: str) -> str:
    """Call OpenAI API."""
    if not HAS_OPENAI:
        raise ImportError("openai package not installed. Run: pip install openai")
    
    client = openai.OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a JSON generator. Output VALID JSON only."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
        response_format={"type": "json_object"}
    )
    return response.choices[0].message.content

def call_anthropic(prompt: str, model: str, api_key: str) -> str:
    """Call Anthropic API."""
    if not HAS_ANTHROPIC:
        raise ImportError("anthropic package not installed. Run: pip install anthropic")
    
    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model=model,
        max_tokens=8000,
        system="You are a JSON generator. Output VALID JSON only. No markdown, no code fences, just raw JSON.",
        messages=[
            {"role": "user", "content": prompt}
        ]
    )
    content = response.content[0].text
    # Try to extract JSON if wrapped
    json_match = re.search(r'\{.*\}', content, re.DOTALL)
    if json_match:
        return json_match.group(0)
    return content

def call_google(prompt: str, model: str, api_key: str) -> str:
    """Call Google Gemini API."""
    if not HAS_GOOGLE:
        raise ImportError("google-genai or google-generativeai package not installed. Run: pip install google-genai")
    
    if GOOGLE_PACKAGE == "new":
        # New google.genai package API
        client = genai.Client(api_key=api_key)
        # The new API uses a different structure
        try:
            response = client.models.generate_content(
                model=model,
                contents=[{"role": "user", "parts": [{"text": prompt}]}],
                config={
                    "temperature": 0.7,
                    "response_mime_type": "application/json"
                }
            )
            # Extract text from response
            if hasattr(response, 'text'):
                return response.text
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                return response.candidates[0].content.parts[0].text
            else:
                return str(response)
        except Exception as e:
            # Fallback: try simpler API
            response = client.models.generate_content(
                model=model,
                contents=prompt
            )
            if hasattr(response, 'text'):
                return response.text
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                return response.candidates[0].content.parts[0].text
            else:
                raise e
    else:
        # Old google.generativeai package (deprecated)
        genai.configure(api_key=api_key)
        model_instance = genai.GenerativeModel(model)
        response = model_instance.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,
                response_mime_type="application/json"
            )
        )
        return response.text

def generate_script(config: Dict[str, Any]) -> Dict[str, Any]:
    """Generate audio script using LLM."""
    # Load inputs
    chapter_text = load_chapter_text()
    prompt_template = load_prompt_template()
    title, chapter_id = extract_title_and_chapter(chapter_text)
    
    # Get target duration
    target_duration = config.get("script_generation", {}).get("target_duration_seconds", 300)
    
    # Build prompt
    prompt = prompt_template.replace("{{TITLE}}", title)
    prompt = prompt.replace("{{CHAPTER_ID}}", chapter_id)
    prompt = prompt.replace("{{TARGET_DURATION_SECONDS}}", str(target_duration))
    prompt = prompt.replace("{{CHAPTER_TEXT}}", chapter_text)
    
    # Get provider and API key
    provider = config.get("llm_provider", "openai")
    api_key_env = config.get("api_key_env_var", "OPENAI_API_KEY")
    api_key = os.getenv(api_key_env)
    
    if not api_key:
        env_path = Path(__file__).parent.parent / ".env"
        env_path_output = Path(__file__).parent / ".env"
        error_msg = f"API key not found in environment variable: {api_key_env}\n"
        error_msg += f"\nTo fix this:\n"
        error_msg += f"1. Create a .env file in one of these locations:\n"
        error_msg += f"   - {env_path}\n"
        error_msg += f"   - {env_path_output}\n"
        error_msg += f"2. Add this line to the .env file:\n"
        error_msg += f"   {api_key_env}=your-api-key-here\n"
        error_msg += f"3. Make sure python-dotenv is installed: pip install python-dotenv"
        raise ValueError(error_msg)
    
    model = config.get("llm_model", "gpt-4o-mini")
    
    print(f"Generating script using {provider} ({model})...")
    print(f"Title: {title}, Chapter: {chapter_id}, Target duration: {target_duration}s")
    
    # Call appropriate LLM
    if provider == "openai":
        json_str = call_openai(prompt, model, api_key)
    elif provider == "anthropic":
        model = config.get("alternative_providers", {}).get("anthropic", {}).get("model", "claude-3-5-sonnet-20241022")
        json_str = call_anthropic(prompt, model, api_key)
    elif provider == "google":
        model = config.get("alternative_providers", {}).get("google", {}).get("model", "gemini-2.5-flash")
        # Ensure model name has "models/" prefix if not already present
        if not model.startswith("models/"):
            model = f"models/{model}"
        json_str = call_google(prompt, model, api_key)
    else:
        raise ValueError(f"Unknown provider: {provider}")
    
    # Parse JSON
    try:
        script_data = json.loads(json_str)
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON response: {e}")
        print(f"Response preview: {json_str[:500]}")
        raise
    
    # Basic validation
    validate_script(script_data)
    
    return script_data

def validate_script(script: Dict[str, Any]) -> None:
    """Basic validation of script structure."""
    required_keys = ["meta", "cast", "scenes", "rendering_notes"]
    for key in required_keys:
        if key not in script:
            raise ValueError(f"Missing required key: {key}")
    
    if not isinstance(script["scenes"], list) or len(script["scenes"]) == 0:
        raise ValueError("Script must have at least one scene")
    
    if not isinstance(script["cast"], list) or len(script["cast"]) < 2:
        raise ValueError("Script must have at least 2 speakers (narrator + character)")
    
    # Validate timestamps are non-decreasing
    for scene in script["scenes"]:
        timeline = scene.get("timeline", [])
        prev_t = -1
        for event in timeline:
            t = event.get("t", 0)
            if t < prev_t:
                raise ValueError(f"Timestamps must be non-decreasing. Found {t} after {prev_t} in scene {scene.get('scene_id')}")
            prev_t = t

def main():
    """Main entry point."""
    try:
        config = load_config()
        script_data = generate_script(config)
        
        # Ensure output directory exists
        SCRIPT_DIR.mkdir(parents=True, exist_ok=True)
        
        # Write script
        with open(OUTPUT_SCRIPT, "w", encoding="utf-8") as f:
            json.dump(script_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ Script generated successfully: {OUTPUT_SCRIPT}")
        print(f"  - {len(script_data['scenes'])} scene(s)")
        print(f"  - {len(script_data['cast'])} speaker(s)")
        total_events = sum(len(s.get("timeline", [])) for s in script_data["scenes"])
        print(f"  - {total_events} timeline event(s)")
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
