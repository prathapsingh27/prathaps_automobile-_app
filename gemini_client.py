"""Thin wrapper around the Google Gemini API (google-genai SDK)."""
import json
import os
import re

import streamlit as st

DEFAULT_MODEL = "gemini-2.5-flash"
ALLOWED_SHAPES = ["rover", "arm", "car", "balancer"]

MENTOR_SYSTEM = (
    "You are RoboMentor, a patient engineering teacher for school and college students "
    "who build robots and small automobile prototypes. Explain in simple language, use "
    "short numbered steps, give formulas or wiring hints when helpful, and always point "
    "out safety issues (batteries, soldering, motors, moving parts). Keep every project "
    "small-scale, educational and safe. If you are unsure, say so instead of guessing."
)


def get_api_key():
    key = st.session_state.get("user_api_key")
    if key:
        return key
    try:
        key = st.secrets.get("GEMINI_API_KEY")
    except Exception:
        key = None
    return key or os.environ.get("GEMINI_API_KEY")


def get_model_name():
    try:
        m = st.secrets.get("GEMINI_MODEL")
    except Exception:
        m = None
    return m or os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL


def _generate(api_key, model, contents, system=None, search=False, json_mode=False):
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    kwargs = {"temperature": 0.4}
    if system:
        kwargs["system_instruction"] = system
    if search:
        kwargs["tools"] = [types.Tool(google_search=types.GoogleSearch())]
    if json_mode:
        kwargs["response_mime_type"] = "application/json"
    return client.models.generate_content(
        model=model, contents=contents, config=types.GenerateContentConfig(**kwargs)
    )


def _sources(resp):
    out = []
    try:
        for ch in resp.candidates[0].grounding_metadata.grounding_chunks or []:
            if ch.web:
                out.append({"title": ch.web.title or ch.web.uri, "url": ch.web.uri})
    except Exception:
        pass
    return out


def parse_json(text):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    start = min([i for i in (text.find("{"), text.find("[")) if i != -1] or [0])
    return json.loads(text[start:])


def chat(api_key, model, history, user_msg, context=""):
    """history: list of {"role": "user"|"assistant", "content": str}"""
    from google.genai import types

    contents = []
    for m in history:
        role = "user" if m["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part(text=m["content"])]))
    prompt = user_msg
    if context:
        prompt = f"[Project the student is working on]\n{context}\n\n[Student question]\n{user_msg}"
    contents.append(types.Content(role="user", parts=[types.Part(text=prompt)]))
    return _generate(api_key, model, contents, system=MENTOR_SYSTEM).text


def explain_step(api_key, model, project, step):
    prompt = (
        f"Project: {project['name']} ({project['category']}, {project['level']}).\n"
        f"Step: {step['title']} - {step['detail']}\n\n"
        "Explain this step in more depth for a student: (1) why we do it, (2) exact "
        "actions in 4-6 sub-steps, (3) common mistakes, (4) how to test that it worked."
    )
    return _generate(api_key, model, prompt, system=MENTOR_SYSTEM).text


GUIDE_SCHEMA = """{
  "name": "string - student-friendly project name",
  "category": "Robot" or "Automobile",
  "level": "Beginner" | "Intermediate" | "Advanced",
  "time": "e.g. 6-8 hours",
  "cost": "e.g. $40-70",
  "shape": one of ["rover","arm","car","balancer"]  (closest 3D template),
  "color": "#RRGGBB accent colour",
  "summary": "2-3 sentences",
  "learn": ["3-5 learning outcomes"],
  "parts": [{"name": "", "qty": 1, "note": ""}],
  "tools": ["..."],
  "steps": [{"title": "", "detail": "3-5 sentences", "tip": ""}],
  "safety": ["..."]
}"""


def generate_guide(api_key, model, topic, category_hint=""):
    """Create a scaled-down, student-safe build guide inspired by a real model."""
    research = _generate(
        api_key,
        model,
        f"Briefly describe '{topic}' ({category_hint}): what it is, key mechanisms "
        "(drive, sensors, actuators, control), and what a student could replicate at small scale.",
        search=True,
    )
    prompt = (
        f"Using these notes about '{topic}':\n{research.text}\n\n"
        "Design a SMALL-SCALE, SAFE, low-cost educational prototype inspired by it "
        "(Arduino/ESP32/Raspberry Pi level, hobby motors, 3D-printed or acrylic parts). "
        "Return ONLY JSON matching this schema, with 7-10 detailed steps:\n" + GUIDE_SCHEMA
    )
    resp = _generate(api_key, model, prompt, system=MENTOR_SYSTEM, json_mode=True)
    data = parse_json(resp.text)
    if data.get("shape") not in ALLOWED_SHAPES:
        data["shape"] = "car" if data.get("category") == "Automobile" else "rover"
    data["sources"] = _sources(research)
    data["inspired_by"] = topic
    return data
