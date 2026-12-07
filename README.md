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

## Use your own PDF or PowerPoint

1. Put your file in the AskMyNotes folder. Supported: `.txt` (notes format), `.pdf`, `.pptx`.
2. Install once:

        pip install pypdf python-pptx

3. Run with the file name (use quotes if the name has spaces):

        py search_notes.py mynotes.pdf
        py search_notes.py "my slides.pptx"

4. Ask a question. The line "Sending notes" shows the source, for example `mynotes.pdf, page 4` or `slides.pptx, slide 2`.

Without a file name it uses notes.txt.

How it works: PDF text is read page by page and PowerPoint text slide by slide. The text is cut into chunks of about 600 characters. Each chunk remembers its file and page or slide. After that the normal flow runs: search by meaning, send the top 3 chunks to Gemini, answer only from them.

Limits: only text is read. Scanned PDFs and image-only slides give a clear "No readable text found" message. A wrong file name or unsupported file type also gives a clear message.

## Testing

Tested by hand (no automated test suite yet):

- Terminal: question with a typo ("wat is stak?") is fixed and answered; a bare topic name ("Queue") is explained; empty input is skipped; an unknown word gives "Not found in your notes".
- Web page: opens at http://localhost:5000, answers with real Gemini, shows the notes used, shows "Not found in your notes", and shows a clear message when GEMINI_API_KEY is not set.
- PDF: a multi-page PDF returns the right page as the source.
- PowerPoint: a slide deck returns the right slide as the source.
- Error cases: wrong file name, unsupported file type and a blank PDF each print a clear message instead of crashing.
- Gemini answers are joined from all response parts, so answers are not cut short.

Not tested yet: very large PDFs, scanned PDFs (not supported), Windows with Python 3.14.
