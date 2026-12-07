# AskMyNotes

Ask questions about your own notes and get answers from them. It works on `.txt` notes, PDF, PowerPoint and Word files. It uses RAG (Retrieval-Augmented Generation): find the right part of your notes first, then let an LLM (Gemini) write the answer from only that part.

## What you need
- Python 3 (on Windows the command is `py`, on Mac/Linux use `python3`)
- A free Gemini API key from Google AI Studio

## Setup (once)
1. Download this folder.
2. Install the libraries:

        pip install sentence-transformers pypdf python-pptx python-docx

3. Save your Gemini key. Windows PowerShell:

        setx GEMINI_API_KEY "your-key"

   Mac/Linux:

        export GEMINI_API_KEY="your-key"

   Then open a new terminal so the key is picked up. The key is read from this variable and is never stored in the code.

The first run downloads a small embedding model (about 90 MB), so it takes a little longer.

## Run in the terminal
With the sample notes:

    py search_notes.py

With your own file (use quotes if the name has spaces):

    py search_notes.py mynotes.pdf
    py search_notes.py "my slides.pptx"
    py search_notes.py notes.docx

Type a question and press Enter. Type `quit` to stop. The line "Sending notes" shows which part of the file was used, for example `mynotes.pdf, page 4`.

## Run the web page
    py web_app.py

Or open one of your own files (txt, pdf, pptx, docx):

    py web_app.py mynotes.pdf

Open http://localhost:5000 in your browser. The top bar shows which file is being searched. It runs only on your own computer. Stop it with Ctrl+C.

## Supported files
| File | How it is read |
| --- | --- |
| `.txt` | One note per `# Topic` heading |
| `.pdf` | Page by page |
| `.pptx` | Slide by slide |
| `.docx` | One note per Word heading |

PDF, PowerPoint and long Word text is cut into chunks of about 600 characters. Each chunk remembers its file and page, slide or heading.

Only text is read. Scanned PDFs and image-only slides give a clear "No readable text found" message. A wrong file name or an unsupported file type also gives a clear message.

## How it works
1. The file is loaded and split into chunks.
2. Each chunk is turned into an embedding (a vector of numbers) with `all-MiniLM-L6-v2` from sentence-transformers.
3. Your question is embedded too and compared with every chunk using cosine similarity. A small keyword bonus helps exact topic words.
4. Typos in your question are fixed by matching against words in your notes.
5. If no chunk passes the similarity threshold, it says "Not found in your notes" and does not call any API.
6. Otherwise the best chunks and your question go to Gemini with the rule: answer only from these notes.

## Files
- `search_notes.py`: search and answer (terminal)
- `web_app.py`: the local web page
- `file_loader.py`: reads txt, pdf, pptx, docx
- `chunker.py`: splits `.txt` notes by heading
- `notes.txt`: sample notes

## Tech
Python, sentence-transformers, cosine similarity, Gemini API (plain HTTP), pypdf, python-pptx, python-docx.

## Troubleshooting
- "GEMINI_API_KEY is not set": set the key and open a new terminal.
- An error about a missing library: run the `pip install` line again.
- A rate limit message from Gemini: the free plan has limits, wait a minute and try again.
