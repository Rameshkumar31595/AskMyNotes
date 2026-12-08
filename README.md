# AskMyNotes

Ask questions about your own notes and get answers from them. It works on `.txt` notes, PDF, PowerPoint and Word files. It uses RAG (Retrieval-Augmented Generation): find the right part of your notes first, then let an LLM write the answer from only that part.

You pick the LLM each time: **Cloud (Gemini)** or **Local (Ollama)**.

| | Cloud (Gemini) | Local (Ollama) |
| --- | --- | --- |
| Answer quality | Usually better | Depends on model size, usually weaker |
| Works on | Any laptop | Needs a decent laptop (8 GB+ RAM recommended) |
| Needs | Internet + free API key | Ollama installed, no internet after setup |
| Privacy | On the free tier, Google may use what you send for training | Fully private, notes never leave your laptop |
| Cost | Free tier with limits | Free |

Rule of thumb: private notes go to Local, everyday study goes to Cloud.

## What you need
- Python 3 (on Windows the command is `py`, on Mac/Linux use `python3`)
- For Cloud: a free Gemini API key from Google AI Studio
- For Local: Ollama from https://ollama.com, then once:

      ollama pull llama3.2

  (about 2 GB download, keeps the model on your laptop)

## Setup (once)
1. Download this folder.
2. Install the libraries:

        pip install sentence-transformers pypdf python-pptx python-docx

3. For Cloud mode, save your Gemini key. Windows PowerShell:

        setx GEMINI_API_KEY "your-key"

   Mac/Linux:

        export GEMINI_API_KEY="your-key"

   Then open a new terminal so the key is picked up. The key is read from this variable and is never stored in the code.

The first run downloads a small embedding model (about 90 MB), so it takes a little longer. The embedding step always runs on your laptop; only the final answer step uses the model you picked.

## Run in the terminal
With the sample notes:

    py search_notes.py

With your own file (use quotes if the name has spaces):

    py search_notes.py mynotes.pdf
    py search_notes.py "my slides.pptx"
    py search_notes.py notes.docx

At start it asks which model should answer (1 for Cloud, 2 for Local). Type a question and press Enter. Type `switch` to change the model, `quit` to stop. The line "Sending notes" shows which part of the file was used, for example `mynotes.pdf, page 4`.

## Run the web page
    py web_app.py

Or open one of your own files (txt, pdf, pptx, docx):

    py web_app.py mynotes.pdf

Open http://localhost:5000 in your browser. The top bar shows which file is being searched. Pick Cloud or Local with the radio buttons; each option shows its pros and cons and whether it is ready on your laptop (key found, Ollama running). It runs only on your own computer. Stop it with Ctrl+C.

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
5. If no chunk passes the similarity threshold, it says "Not found in your notes" and no LLM is called.
6. Otherwise the best chunks and your question go to the model you picked (Gemini or Ollama) with the rule: answer only from these notes.

## Privacy note
Only the small part of your notes that matched the question is sent to the answering model, never the whole file. In Cloud mode that part goes to Google (on the free tier it may be used for training). In Local mode it goes to Ollama on your own laptop, so nothing leaves the machine.

## Change the local model
Set `OLLAMA_MODEL` to any model you pulled, for example:

    setx OLLAMA_MODEL "llama3.2:1b"

## Files
- `search_notes.py`: search and answer (terminal), model choice lives here
- `web_app.py`: the local web page
- `file_loader.py`: reads txt, pdf, pptx, docx
- `chunker.py`: splits `.txt` notes by heading
- `notes.txt`: sample notes

## Tech
Python, sentence-transformers, cosine similarity, Gemini API and Ollama (both plain HTTP), pypdf, python-pptx, python-docx.

## Troubleshooting
- "GEMINI_API_KEY is not set": set the key and open a new terminal.
- "Ollama is not running": install Ollama, run `ollama pull llama3.2` once, and make sure Ollama is started.
- An error about a missing library: run the `pip install` line again.
- A rate limit message from Gemini: the free plan has limits, wait a minute and try again.
- Local answers are very slow: your laptop is running the model on CPU. Try a smaller model with `setx OLLAMA_MODEL "llama3.2:1b"`.
