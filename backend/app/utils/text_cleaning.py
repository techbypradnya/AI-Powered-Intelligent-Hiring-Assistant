import re
import wordninja

_WS_RE = re.compile(r"\s+")
_EXPERIENCE_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s*(?:of)?\s*experience", re.IGNORECASE
)
_CAMEL_BOUNDARY_RE = re.compile(r"(?<=[a-z])(?=[A-Z])")
_PIPE_RE = re.compile(r"\s*\|\s*")
_LONG_TOKEN_RE = re.compile(r"[A-Za-z]{16,}")


def _segment_long_token(match: re.Match) -> str:
    """wordninja splits a glued lowercase run using dictionary + frequency
    stats (e.g. 'selectedforthemeritbased' -> 'selected for the merit based').
    Only applied to tokens that survived the camelCase pass and are still
    unusually long, so normal long words are left untouched. Explicitly skips
    email usernames and URLs (checked via surrounding context) since those
    are legitimately unspaced and segmenting them would corrupt contact info."""
    token = match.group(0)
    full_text = match.string
    end = match.end()
    start = match.start()

    # skip if this token is (part of) an email local-part — look ahead past
    # any trailing digits for an '@' before hitting whitespace/pipe/end
    lookahead = full_text[end:end + 15]
    stop = re.search(r"[\s|]", lookahead)
    lookahead = lookahead[:stop.start()] if stop else lookahead
    if "@" in lookahead:
        return token
    # skip if this token looks like it's inside a URL (preceded by http/www or a slash)
    context_before = full_text[max(0, start - 12):start].lower()
    if "http" in context_before or "www." in context_before or full_text[max(0, start - 1):start] == "/":
        return token

    words = wordninja.split(token)
    if len(words) <= 1:
        return token
    return " ".join(words)


def _unglue_text(text: str) -> str:
    """Best-effort repair for PDFs where certain embedded/subset fonts (common
    in resumes built with design tools like Canva) cause pdfplumber to drop
    spaces between words. Two passes:
      1. Case-transition split (DataScienceIntern -> Data Science Intern) —
         cheap, exact, handles the common camelCase-glued case.
      2. Dictionary-based segmentation (wordninja) for whatever's left, which
         catches all-lowercase glued runs the first pass can't touch.
    Not perfect (rare genuine compounds like "PowerPoint" get split too), but
    a clear net improvement for readability and skill-keyword matching."""
    text = _CAMEL_BOUNDARY_RE.sub(" ", text)
    text = _PIPE_RE.sub(" | ", text)
    text = _LONG_TOKEN_RE.sub(_segment_long_token, text)
    return text


def clean_text(text: str) -> str:
    """Normalize whitespace, strip control characters, and repair glued-together
    PDF extraction artifacts."""
    text = text.replace("\x00", " ")
    text = _unglue_text(text)
    text = _WS_RE.sub(" ", text)
    return text.strip()


def extract_years_experience(text: str) -> float | None:
    """Very lightweight heuristic to pull a 'X years experience' style figure out of free text.
    In production this would be replaced/augmented by a trained NER model."""
    matches = _EXPERIENCE_RE.findall(text)
    if not matches:
        return None
    values = [float(m) for m in matches]
    return max(values)


def guess_candidate_name(text: str, filename: str) -> str:
    """Heuristic: the first non-empty line that looks like a name (<= 5 words, no digits)."""
    for line in text.splitlines()[:5]:
        line = line.strip()
        if not line or any(ch.isdigit() for ch in line):
            continue
        words = line.split()
        if 1 <= len(words) <= 5 and all(w[0:1].isalpha() for w in words):
            return line.title()
    # fallback: derive from filename
    stem = filename.rsplit(".", 1)[0]
    return stem.replace("_", " ").replace("-", " ").title()
