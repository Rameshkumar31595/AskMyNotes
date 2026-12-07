import os
import json
import urllib.request
import urllib.error
import re
import difflib
import sys
from sentence_transformers import SentenceTransformer, util
from file_loader import load_any

THRESHOLD = 0.28
BONUS = 0.2  # max extra score for matching words

SKIP = {"what", "is", "the", "a", "an", "how", "does", "are", "of", "to", "me",
        "in", "this", "these", "that", "those", "for", "and", "or", "on", "at",
        "with", "do", "did", "was", "were", "can", "it", "its", "my", "i", "you",
        "about", "be", "by", "from", "as", "which", "who", "why", "when", "tell"}

model = SentenceTransformer("all-MiniLM-L6-v2")
path = sys.argv[1] if len(sys.argv) > 1 else "notes.txt"
try:
    chunks = load_any(path)
except ValueError as error:
    print(error)
    sys.exit(1)

chunk_vecs = model.encode([c["title"] + ". " + c["text"] for c in chunks])

def words(text):
    # lowercase words only, without small filler words
    found = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in found if w not in SKIP}

vocab = set()
for c in chunks:
    vocab |= words(c["title"] + " " + c["text"])
pool = vocab | SKIP

def fix_typos(question):
    fixed = []
    for w in question.split():
        clean = re.sub(r"[^a-z0-9]", "", w.lower())
        if len(clean) >= 4 and clean not in pool:
            m = difflib.get_close_matches(clean, pool, n=1, cutoff=0.7)
            fixed.append(m[0] if m else w)
        else:
            fixed.append(w)
    return " ".join(fixed)

def search(question, k=3):
    question_vec = model.encode(question)
    scores = util.cos_sim(question_vec, chunk_vecs)[0].tolist()
    q_words = words(question)
    results = []
    for chunk, score in zip(chunks, scores):
        note_words = words(chunk["title"] + " " + chunk["text"])
        if q_words:
            matched = len(q_words & note_words) / len(q_words)
        else:
            matched = 0
        results.append((chunk, score + BONUS * matched))
    results.sort(key=lambda r: r[1], reverse=True)
    return results[:k]

def ask_gemini(question, note):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return "Error: GEMINI_API_KEY is not set. Set it in PowerShell and try again."

    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           "gemini-3.5-flash-lite:generateContent?key=" + key)
    prompt = ("Answer the question using ONLY the notes below. "
              "If the question is just a topic name, explain that topic from the notes. "
              "If the notes do not contain the answer, reply exactly: Not found.\n\n"
              "Notes:\n" + note + "\n\nQuestion: " + question)
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        candidate = data["candidates"][0]
        text = "".join(p.get("text", "") for p in candidate["content"]["parts"]).strip()
        reason = candidate.get("finishReason", "")
        if reason and reason != "STOP":
            text += "\n[Gemini stopped early. Reason: " + reason + "]"
        return text
    except urllib.error.HTTPError as e:
        return "Error: Gemini rejected the request (code " + str(e.code) + "). Check your key or model name."
    except urllib.error.URLError:
        return "Error: cannot reach Gemini. Check your internet."
    except (KeyError, IndexError):
        return "Error: Gemini sent an unexpected reply. Try again."

def main():
    while True:
        question = input("\nAsk (or type quit): ")
        if question.strip().lower() == "quit":
            break
        if not question.strip():
            continue
        question = fix_typos(question)
        results = search(question, k=3)
        good = [c for c, s in results if s >= THRESHOLD]
        print("Sending notes:", [c["title"] for c in good])
        if not good:
            print("Not found in your notes")
        else:
            combined = "\n\n".join(c["title"] + ". " + c["text"] for c in good)
            answer = ask_gemini(question, combined)
            print(answer)


if __name__ == "__main__":
    main()
