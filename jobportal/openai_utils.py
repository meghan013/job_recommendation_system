# jobportal/openai_utils.py
"""
OpenAI-powered resume parser helper.

Provides:
    parse_resume_with_openai(uploaded_file) -> dict

Returns shape (same as utils.parse_resume expects):
{
    "contact_info": {"name": str|None, "email": str|None, "phone": str|None},
    "skills": [str,...],
    "education": [str,...],
    "certifications": [str,...],
    "experience": int,
    "raw_text": str  # short excerpt for debugging
}

Requirements:
- pip install openai
- Set environment variable OPENAI_API_KEY (or OPENAI_KEY)
- Optional: set OPENAI_MODEL (e.g., "gpt-4o" or "gpt-4o-mini"). Default is "gpt-4o".
"""

import os
import io
import json
import re
import traceback

# Text extraction helpers (optional, same as utils)
try:
    import fitz  # PyMuPDF
except Exception:
    fitz = None

try:
    import docx
except Exception:
    docx = None

# Try to import new OpenAI client (Responses API)
try:
    from openai import OpenAI
except Exception:
    OpenAI = None

EMAIL_RE = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')
PHONE_RE = re.compile(r'(\+?\d{1,3}[\s-]?)?(\(?\d{2,4}\)?[\s-]?)?\d{3,4}[\s-]?\d{3,4}')

def _read_uploaded_bytes(uploaded_file):
    try:
        uploaded_file.seek(0)
    except Exception:
        pass
    data = uploaded_file.read()
    try:
        uploaded_file.seek(0)
    except Exception:
        pass
    return data

def _text_from_pdf_bytes(pdf_bytes):
    if not fitz:
        return ""
    text = ""
    with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf:
        for page in pdf:
            text += page.get_text()
    return text

def _text_from_docx_bytes(docx_bytes):
    if not docx:
        return ""
    bio = io.BytesIO(docx_bytes)
    doc = docx.Document(bio)
    return "\n".join([para.text for para in doc.paragraphs])

def _simple_contact_from_text(text):
    """Best-effort contact extraction used as a final fallback."""
    email = None
    phone = None
    name = None

    emails = EMAIL_RE.findall(text)
    if emails:
        email = emails[0]

    phones = PHONE_RE.findall(text)
    if phones:
        # phones is list of tuples from regex groups; flatten the first match
        phone = "".join([p for p in phones[0] if p]).strip()

    # name heuristic: first non-empty line not containing email/phone/link
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for ln in lines[:8]:
        low = ln.lower()
        if "email" in low or "phone" in low or "linkedin" in low or "github" in low:
            continue
        if re.search(r'\d', ln) and len(re.findall(r'\d', ln)) > 2:
            continue
        # reject lines that look like filenames/urls
        if re.search(r'\.(pdf|docx?|jpg|png)$', ln.lower()) or "http" in low or "@" in low:
            continue
        # choose this as name candidate
        name = ln
        break

    return {"name": name, "email": email, "phone": phone}

def _extract_text_from_file(uploaded_file):
    """Return extracted text from uploaded PDF/DOCX/plain. Non-blocking if libs missing."""
    name = getattr(uploaded_file, "name", "") or ""
    data = _read_uploaded_bytes(uploaded_file)
    text = ""
    if name.lower().endswith(".pdf") and fitz:
        try:
            text = _text_from_pdf_bytes(data)
        except Exception:
            text = ""
    elif name.lower().endswith(".docx") and docx:
        try:
            text = _text_from_docx_bytes(data)
        except Exception:
            text = ""
    else:
        try:
            text = data.decode("utf-8", errors="ignore")
        except Exception:
            # fallback try docx parser
            try:
                text = _text_from_docx_bytes(data)
            except Exception:
                text = ""
    return text

def _clean_model_json_string(s: str):
    """
    Clean model output string before json.loads:
    - remove markdown code fences
    - extract first {...} substring
    """
    if not s:
        return s
    s = s.strip()
    # remove triple backticks
    if s.startswith("```"):
        # take content between the first pair of fences
        parts = s.split("```")
        if len(parts) >= 3:
            s = parts[1].strip()
        else:
            s = s.replace("```", "").strip()

    # try to isolate JSON object
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end != -1 and end > start:
        s = s[start:end+1]
    return s

def parse_resume_with_openai(uploaded_file):
    """
    Use OpenAI Responses API to parse resume to structured JSON.
    Returns dict with keys: contact_info, skills, education, certifications, experience, raw_text

    Raises useful exceptions on missing configuration so caller can fallback to local parsing.
    """
    if OpenAI is None:
        raise RuntimeError("OpenAI Python client not installed. Install with: pip install openai")

    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENAI_KEY")
    if not api_key:
        raise RuntimeError("OpenAI API key not found. Set environment variable OPENAI_API_KEY.")

    # instantiate client
    client = OpenAI(api_key=api_key)

    # Extract text locally first (reduces tokens; allows OCR prior to sending if you add it)
    text = _extract_text_from_file(uploaded_file)
    text_for_model = text if text else "(no text extracted; resume file may be binary or scanned)"

    # Build a clear instruction that asks for only JSON in a fixed schema
    schema = {
        "name": "string or null",
        "email": "string or null",
        "phone": "string or null",
        "skills": "array of strings",
        "education": "array of short strings (degrees, institutions, years)",
        "certifications": "array of strings",
        "experience_years": "integer (years)",
        "raw_text_excerpt": "string"
    }

    instruction = (
        "You are a highly precise extractor. Given the resume text below, return ONLY a single JSON "
        "object that matches this schema (no explanation, no extra text). Fields not present should be "
        "null (for name/email/phone), [] for arrays, or 0 for experience_years. Canonicalize obvious "
        "skills (e.g., 'python' -> 'Python'). Keep education and certifications as short strings."
        f"\n\nSchema example keys: {json.dumps(schema)}\n\nResume text:\n-----BEGIN RESUME-----\n{text_for_model[:30000]}\n-----END RESUME-----\n\nReturn only the JSON object."
    )

    model_name = os.environ.get("OPENAI_MODEL") or "gpt-4o"

    try:
        # Use Responses API via client.responses.create
        resp = client.responses.create(
            model=model_name,
            input=instruction,
            max_output_tokens=1500,
            temperature=0.0
        )
    except Exception as e:
        # surface a helpful message (include underlying trace for debugging)
        raise RuntimeError(f"OpenAI request failed: {e}\n{traceback.format_exc()}")

    # Parse the response text
    # New Responses API returns .output array. The quick-access human text is response.output_text
    raw_out_text = ""
    try:
        # .output_text is a convenience string (may exist)
        raw_out_text = getattr(resp, "output_text", None) or ""
        if not raw_out_text:
            # fallback — assemble textual parts
            parts = []
            for item in getattr(resp, "output", []) or []:
                # many item types; for 'content' find 'text' type(s)
                if isinstance(item, dict):
                    if item.get("type") == "output_text":
                        parts.append(item.get("text", ""))
                    elif item.get("type") == "message":
                        # older shape: message->content->text
                        cont = item.get("content") or {}
                        if isinstance(cont, dict):
                            txt = cont.get("text")
                            if txt:
                                parts.append(txt)
            raw_out_text = "\n".join(parts)
    except Exception:
        raw_out_text = ""

    if not raw_out_text:
        # final fallback: try to str(resp)
        raw_out_text = str(resp)

    # Clean and load JSON
    cleaned = _clean_model_json_string(raw_out_text)
    try:
        parsed = json.loads(cleaned)
    except Exception as e:
        # Provide helpful debugging info (but raise so caller falls back)
        raise RuntimeError(
            "Failed to parse JSON from OpenAI response. "
            f"Parse error: {e}\n---raw_output---\n{raw_out_text}\n---cleaned---\n{cleaned}\n"
            f"---trace---\n{traceback.format_exc()}"
        )

    # Normalize and return in expected shape
    contact = parsed.get("name") or parsed.get("contact") or None
    # If parsed has nested contact_info style, allow it
    if isinstance(contact, dict):
        contact_info = {
            "name": contact.get("name"),
            "email": contact.get("email"),
            "phone": contact.get("phone")
        }
    else:
        contact_info = {
            "name": parsed.get("name") or None,
            "email": parsed.get("email") or None,
            "phone": parsed.get("phone") or None
        }

    skills = parsed.get("skills") or []
    if isinstance(skills, str):
        # if model returned comma separated string, split
        skills = [s.strip() for s in re.split(r',|\n|;', skills) if s.strip()]

    education = parsed.get("education") or []
    if isinstance(education, str):
        education = [s.strip() for s in re.split(r'\n|;|,', education) if s.strip()]

    certifications = parsed.get("certifications") or []
    if isinstance(certifications, str):
        certifications = [s.strip() for s in re.split(r'\n|;|,', certifications) if s.strip()]

    experience = parsed.get("experience_years") or parsed.get("experience") or 0
    try:
        experience = int(float(experience))
    except Exception:
        experience = 0

    raw_excerpt = parsed.get("raw_text_excerpt") or (text[:2000] if text else "")

    return {
        "contact_info": contact_info,
        "skills": skills,
        "education": education,
        "certifications": certifications,
        "experience": experience,
        "raw_text": raw_excerpt[:4000]
    }
