# AskMyNotes

A terminal chatbot that answers questions from your own notes using RAG (Retrieval-Augmented Generation).

## How it works
1. `chunker.py` splits `notes.txt` into small chunks, one per topic (a line starting with `# ` begins a new topic).
2. Each chunk is turned into an embedding (a vector of numbers) using `all-MiniLM-L6-v2` from sentence-transformers.
3. Your question is embedded too and compared to every chunk with cosine similarity. A small keyword bonus helps exact topic words.
4. Typos in your question are fixed by matching against words in your notes.
5. If no chunk passes the similarity threshold, it replies "Not found in your notes" without calling any API.
6. Otherwise the top 3 chunks are sent to Gemini with a rule: answer only from these notes.

## Setup
```
pip install sentence-transformers
```
Get a Gemini API key from Google AI Studio and save it once in PowerShell:
```
setx GEMINI_API_KEY "your-key"
```
Open a new terminal, then run:
```
py search_notes.py
```

## Web page (local only)
```
py web_app.py
```
Then open http://localhost:5000 in your browser. It runs only on your own computer (127.0.0.1) and uses the same search and Gemini steps as the terminal version. Stop it with Ctrl+C.

## Tech
Python, sentence-transformers, cosine similarity, Gemini API (plain HTTP, no extra library).

## Notes
- Put your own notes in `notes.txt`, one `# Topic` heading per topic.
- The API key is read from an environment variable and is never stored in the code.

## PDF and PowerPoint files

Run with your own file in the terminal:

    py search_notes.py mynotes.pdf
    py search_notes.py slides.pptx

Without a file name it uses notes.txt. PDF text is cut into chunks per page and PowerPoint text per slide. The answer shows which file and page or slide was used. Install once: `pip install pypdf python-pptx`. Only text is read, not images or scanned pages.
