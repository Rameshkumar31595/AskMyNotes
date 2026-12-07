def load_chunks(path):
    chunks = []
    title = "Intro"
    lines = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line.startswith("# "):
            if lines:
                chunks.append({"title": title, "text": " ".join(lines)})
            title = line[2:]
            lines = []
        elif line:
            lines.append(line)
    if lines:
        chunks.append({"title": title, "text": " ".join(lines)})
    return chunks
