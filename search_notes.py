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

OLLAMA_URL = "http://localhost:11434"  # Ollama listens here by default
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2")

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

def build_prompt(question, note):
    # same instructions for both models
    return ("Answer the question using ONLY the notes below. "
            "If the question is just a topic name, explain that topic from the notes. "
            "If the notes do not contain the answer, reply exactly: Not found.\n\n"
            "Notes:\n" + note + "\n\nQuestion: " + question)

def ask_gemini(question, note):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return "Error: GEMINI_API_KEY is not set. Set it in PowerShell and try again."

    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           "gemini-3.5-flash-lite:generateContent?key=" + key)
    body = json.dumps({"contents": [{"parts": [{"text": build_prompt(question, note)}]}]}).encode("utf-8")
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

def ollama_running():
    try:
        with urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=3) as resp:
            return resp.status == 200
    except (urllib.error.URLError, OSError):
        return False

def ask_ollama(question, note):
    if not ollama_running():
        return ("Error: Ollama is not running. Install it from https://ollama.com, "
                "run: ollama pull " + OLLAMA_MODEL + ", then start Ollama and ask again.")
    body = json.dumps({"model": OLLAMA_MODEL, "prompt": build_prompt(question, note),
                       "stream": False}).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL + "/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:  # local models can be slow on CPU
            data = json.loads(resp.read().decode("utf-8"))
        answer = data.get("response", "").strip()
        if not answer:
            return "Error: Ollama sent an empty reply. Try again."
        return answer
    except urllib.error.HTTPError as e:
        return ("Error: Ollama rejected the request (code " + str(e.code) + "). "
                "Is the model pulled? Run: ollama pull " + OLLAMA_MODEL)
    except TimeoutError:
        return "Error: Ollama took too long to answer. A smaller model may help (see README)."
    except (urllib.error.URLError, OSError):
        return "Error: cannot reach Ollama. Is it running, or did it take too long?"

def model_name(choice):
    if choice == "local":
        return "Local (Ollama, " + OLLAMA_MODEL + ")"
    return "Cloud (Gemini)"

def ask_llm(question, note, choice):
    if choice == "local":
        return ask_ollama(question, note)
    return ask_gemini(question, note)

def choose_model():
    print("\nWhich model should answer?")
    print("  1. Cloud (Gemini): better answers, works on any laptop.")
    print("     Needs internet and a free key. On the free tier Google may use")
    print("     what you send for training, so avoid private notes here.")
    print("  2. Local (Ollama): private, your notes never leave this laptop.")
    print("     Free and works offline. Needs a decent laptop, answers can be weaker.")
    while True:
        try:
            pick = input("Type 1 or 2: ").strip()
        except (EOFError, KeyboardInterrupt):  # Ctrl+C or Ctrl+D at the choice
            print()
            sys.exit(0)
        if pick == "1":
            return "cloud"
        if pick == "2":
            if ollama_running():
                return "local"
            print("Ollama is not running on this laptop. Install it from https://ollama.com,")
            print("run: ollama pull " + OLLAMA_MODEL + ", start Ollama, then pick 2 again.")
        else:
            print("Please type 1 or 2.")

def main():
    choice = choose_model()
    print("Using " + model_name(choice) + ". Type switch to change model, quit to stop.")
    while True:
        try:
            question = input("\nAsk: ")
        except (EOFError, KeyboardInterrupt):  # Ctrl+C or Ctrl+D stops the app
            break
        low = question.strip().lower()
        if low == "quit":
            break
        if low == "switch":
            choice = choose_model()
            print("Using " + model_name(choice) + ".")
            continue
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
            answer = ask_llm(question, combined, choice)
            print(answer)


if __name__ == "__main__":
    main()
