import difflib
import json
import os
import re
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

load_dotenv()

DEFAULT_MODEL = "openai/gpt-oss-120b"
MAX_CHUNKS = 4  # a long document is processed in up to 4 pieces of `max_chars` each

# Appended to a row's notes when a check fails. medisync_ui looks for GROUNDING_MARKER to show a badge.
GROUNDING_MARKER = "not found in document"
QUOTE_FLAG = f"Source quote {GROUNDING_MARKER}. Verify manually."
VALUE_FLAG = f"Value/dose {GROUNDING_MARKER}. Verify manually."

SYSTEM_PROMPT = """You are a clinical document extraction engine for MediSync AI.
Extract ONLY facts explicitly stated in the provided patient document. Do not invent diagnoses, doses, or advice.

Return a single valid JSON object matching this exact structure:
{
  "patient_summary": "1-2 crisp sentences summarizing the document.",
  "actions": [
    {
      "category": "medication | lab | appointment | lifestyle",
      "item": "Short name (e.g., Metformin, HbA1c, Cardiology follow-up, Low-sodium diet)",
      "value_or_dose": "Dose, lab result, or target (empty string if not stated)",
      "timing_or_frequency": "Schedule, date, or timeframe (empty string if not stated)",
      "confidence": "high | medium | low",
      "source_snippet": "Exact short quote from the document (max 15 words)",
      "notes": "Brief clinical/clarification flag if ambiguous, otherwise empty string",
      "verified": false
    }
  ]
}

Rules:
- Use "low" confidence whenever handwriting/OCR looks unclear, dates conflict, or details are incomplete.
- Copy numbers, units and dates exactly as printed. Never convert units or round values.
- source_snippet must be copied verbatim from the document, never paraphrased.
- For lab results, mention the printed reference range or H/L flag in notes only if the document shows it.
- Keep output concise and omit duplicate actions.
- If no actions exist in the document, return an empty "actions" array.
"""


class ClinicalAction(BaseModel):
    category: Literal["medication", "lab", "appointment", "lifestyle"]
    item: str = Field(..., min_length=1)
    value_or_dose: str = ""
    timing_or_frequency: str = ""
    confidence: Literal["high", "medium", "low"] = "medium"
    source_snippet: str = ""
    notes: str = ""
    verified: bool = False


class ExtractionResult(BaseModel):
    patient_summary: str = ""
    actions: list[ClinicalAction] = Field(default_factory=list)


# --------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------
def _strip_json_fences(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


_CATEGORY_ALIASES = {
    "medicine": "medication", "medications": "medication", "drug": "medication", "prescription": "medication",
    "labs": "lab", "lab test": "lab", "test": "lab", "investigation": "lab",
    "follow-up": "appointment", "follow up": "appointment", "followup": "appointment", "visit": "appointment",
    "diet": "lifestyle", "exercise": "lifestyle", "advice": "lifestyle", "habit": "lifestyle",
}


def _clean_action_dict(a: dict) -> dict:
    """Tolerate harmless formatting drift from the model (case, plural, synonyms)."""
    a = dict(a)
    cat = str(a.get("category", "")).strip().lower()
    a["category"] = _CATEGORY_ALIASES.get(cat, cat)
    conf = str(a.get("confidence", "medium")).strip().lower()
    a["confidence"] = conf if conf in ("high", "medium", "low") else "medium"
    for key in ("value_or_dose", "timing_or_frequency", "source_snippet", "notes", "item"):
        if a.get(key) is None:
            a[key] = ""
        a[key] = str(a[key]).strip()
    a["verified"] = False  # a human must tick this, never the model
    return a


def _norm(s: str) -> str:
    """Lowercase, drop punctuation/whitespace noise, keep digits and . % / so numbers survive."""
    return re.sub(r"[^a-z0-9.%/]+", " ", s.lower()).strip()


_NUM = re.compile(r"\d+(?:[.,]\d+)?")


def _numbers(s: str) -> set[str]:
    return {n.replace(",", "") for n in _NUM.findall(s)}


def snippet_is_grounded(snippet: str, text: str, threshold: float = 0.8) -> bool:
    """True if (almost all of) the quoted snippet really appears in the document."""
    # Compare with all spaces removed so "500mg" vs "500 mg" or line-wrap differences don't matter.
    s, t = _norm(snippet).replace(" ", ""), _norm(text).replace(" ", "")
    if not s:
        return True
    if s in t:
        return True
    match = difflib.SequenceMatcher(None, s, t, autojunk=False).find_longest_match(0, len(s), 0, len(t))
    return match.size >= threshold * len(s)


def values_are_grounded(value: str, text: str) -> bool:
    """Every number in the extracted value/dose must also occur in the document."""
    wanted = _numbers(value)
    return wanted <= _numbers(text) if wanted else True


def _append_note(notes: str, flag: str) -> str:
    return notes if flag in notes else (f"{notes} | {flag}" if notes else flag)


def verify_action(action: ClinicalAction, text: str) -> ClinicalAction:
    """Deterministic fact-check of one extracted row against the source text.

    The LLM can still hallucinate. These checks catch the two most dangerous cases:
    an invented quote and an invented number, and force the row to low confidence.
    """
    updates: dict = {}
    notes = action.notes
    confidence = action.confidence

    if not action.source_snippet.strip():
        if confidence == "high":
            confidence = "medium"  # nothing to prove it
    elif not snippet_is_grounded(action.source_snippet, text):
        confidence = "low"
        notes = _append_note(notes, QUOTE_FLAG)

    if not values_are_grounded(action.value_or_dose, text):
        confidence = "low"
        notes = _append_note(notes, VALUE_FLAG)

    updates["confidence"], updates["notes"] = confidence, notes
    return action.model_copy(update=updates)


_RANK = {"low": 0, "medium": 1, "high": 2}


def _dedupe(actions: list[ClinicalAction]) -> list[ClinicalAction]:
    best: dict[tuple, ClinicalAction] = {}
    for a in actions:
        key = (a.category, _norm(a.item), _norm(a.value_or_dose), _norm(a.timing_or_frequency))
        if key not in best or _RANK[a.confidence] > _RANK[best[key].confidence]:
            best[key] = a
    return list(best.values())


def _split_chunks(text: str, max_chars: int) -> list[str]:
    """Split on line boundaries so a medication line is never cut in half."""
    if len(text) <= max_chars:
        return [text]
    chunks, current = [], ""
    for line in text.splitlines(keepends=True):
        while len(line) > max_chars:  # pathological single huge line
            if current:
                chunks.append(current)
                current = ""
            chunks.append(line[:max_chars])
            line = line[max_chars:]
        if len(current) + len(line) > max_chars:
            chunks.append(current)
            current = ""
        current += line
    if current.strip():
        chunks.append(current)
    return chunks


# --------------------------------------------------------------------------------------
# LLM call (isolated so tests can replace it)
# --------------------------------------------------------------------------------------
def _call_llm(chunk_text: str, strict: bool = False) -> dict:
    from groq import Groq  # imported here so the rest of the module works without the SDK

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY not found. Check your .env file.")

    system = SYSTEM_PROMPT + ("\nReturn ONLY the JSON object, no prose, no markdown." if strict else "")
    completion = Groq(api_key=api_key).chat.completions.create(
        model=DEFAULT_MODEL,
        temperature=0.0,
        max_tokens=2500,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": f"PATIENT DOCUMENT:\n\n{chunk_text}"},
        ],
    )
    content = completion.choices[0].message.content or "{}"
    return json.loads(_strip_json_fences(content))


def _extract_chunk(chunk_text: str) -> ExtractionResult:
    """One chunk -> validated result. Retries once with a stricter prompt if the JSON is unusable."""
    last_error: Exception | None = None
    for strict in (False, True):
        try:
            data = _call_llm(chunk_text, strict=strict)
            data["actions"] = [_clean_action_dict(a) for a in data.get("actions", []) if isinstance(a, dict)]
            return ExtractionResult.model_validate(data)
        except (json.JSONDecodeError, ValidationError, AttributeError, TypeError) as exc:
            last_error = exc
    raise ValueError(f"The model returned invalid JSON twice: {last_error}")


# --------------------------------------------------------------------------------------
# Public API (signature unchanged)
# --------------------------------------------------------------------------------------
def extract_clinical_actions(
    document_text: str, max_chars: int = 12000
) -> tuple[ExtractionResult, bool]:
    """Extract structured clinical actions, fact-check them against the source, and merge chunks.

    Returns (result, truncated). `truncated` is True only if the document was longer than
    MAX_CHUNKS * max_chars, so some text was never read.
    """
    if not document_text.strip():
        return ExtractionResult(), False

    chunks = _split_chunks(document_text, max_chars)
    truncated = len(chunks) > MAX_CHUNKS
    chunks = chunks[:MAX_CHUNKS]
    processed_text = "\n".join(chunks)

    summaries: list[str] = []
    actions: list[ClinicalAction] = []
    for chunk in chunks:
        result = _extract_chunk(chunk)
        if result.patient_summary.strip():
            summaries.append(result.patient_summary.strip())
        actions.extend(verify_action(a, processed_text) for a in result.actions)

    return (
        ExtractionResult(
            patient_summary=" ".join(summaries[:2]),
            actions=_dedupe(actions),
        ),
        truncated,
    )
