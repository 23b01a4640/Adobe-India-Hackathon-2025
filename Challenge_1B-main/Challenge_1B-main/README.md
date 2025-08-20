# Adobe India Hackathon Round 1B - Persona-Driven Document Intelligence

This project implements a fully offline, rule-based solution to extract and prioritize the most relevant sections from a collection of PDF documents based on a given persona and their job-to-be-done.

---

# Approach Explanation

## 🧩 Problem Understanding

The goal is to extract and prioritize relevant content from multiple PDFs based on a given **persona** and their **task**. The output should include:
- Top matching sections with page numbers and importance ranking
- Subsection-level summaries or insights

---

## 🚫 No ML, No Internet, No API

This solution is built entirely without machine learning or external APIs. It is 100% rule-based and designed to run **offline** in a **constrained Docker container** (no GPU, CPU-only, <60s execution time).

---

## 🧠 Key Steps in the Approach

### 1. Text Extraction from PDF
- We use **PyMuPDF (fitz)** to extract structured text from each page.
- If structured layout fails, fallback to plain text extraction.

### 2. Cleaning and Normalization
- Unicode normalization and custom character replacement (e.g., bullets, quotes, ligatures).
- Removal of page numbers, headers, and extra whitespace.

### 3. Sentence Splitting
- Sentences are split using regular expressions based on punctuation and capitalization.
- Long sentences are further broken down using delimiters like `;` or newline.

### 4. Chunking
- Text is chunked into sections of ~350 words.
- A new section is created when a sentence ends and the word count is sufficient.

### 5. Relevance Scoring (Rule-Based)
- A simple heuristic is used: count the number of overlapping words between the section and the cleaned `persona + job` text.
- Sections are ranked based on this score.

### 6. Subsection Analysis
- For top-ranked sections, the top 3 most relevant sentences are picked (first 3 sentences after sentence splitting).
- These form the final `refined_text` for each subsection.

---

## ⚙️ Dockerized Workflow

The solution is fully dockerized and adheres to the hackathon's required execution constraints:
- CPU-only
- Linux AMD64 architecture
- No network access during runtime
- Output generated to `/app/output/output.json`

---

## ✅ Why This Approach Works

- **Fast**: Lightweight, no heavy models or external dependencies
- **Reliable**: Works across structured and unstructured PDFs
- **Transparent**: All logic is rule-based and explainable
- **Robust**: Cleans and preprocesses noisy PDFs for better analysis

---

## 📌 Limitations

- No semantic understanding — relies purely on keyword overlap
- May miss nuanced context without ML
- Future versions could use lightweight offline embeddings (≤1GB) for improved accuracy

---

## 📚 Tech Stack

- Python 3.8
- PyMuPDF (fitz)
- Standard libraries: `os`, `json`, `re`, `time`, `datetime`

---

## 📁 Folder Structure

```
challenge_1B/
├── input/                    # PDF documents
├── output/                   # Output JSON (auto-generated)
├── input.json               # Input with persona, job, and filenames
├── main.py                  # Main script
├── Dockerfile               # Docker setup (no internet or GPU required)
├── requirements.txt         # Python dependencies
├── README.md                # You are here
```

---

## 🛠️ Setup & Build (Without Docker Compose)

### Step 1: Build the Docker Image

```bash
docker build --platform linux/amd64 -t challenge1b:latest .
```

### Step 2: Run the Container

**On Linux/macOS:**

```bash
docker run --rm \
  -v "$(pwd)/input:/app/input" \
  -v "$(pwd)/output:/app/output" \
  --network none \
  challenge1b:latest
```

**On Windows PowerShell:**

```powershell
docker run --rm `
  -v "${PWD}/input:/app/input" `
  -v "${PWD}/output:/app/output" `
  --network none `
  challenge1b:latest
```

✅ The results will be saved in `output/output.json`.

---

## 📄 Input Format

`input.json`

```json
{
  "persona": {
    "role": ""
  },
  "job_to_be_done": {
    "task": ""
  },
  "documents": [
    {
      "filename": ""
    },
    {
      "filename": ""
    },
    {
      "filename": ""
    }
  ]
}
```

---

## 📤 Output Format

The generated `output/output.json` contains:
* Metadata (persona, job, timestamp)
* Top extracted sections with page numbers and importance rank
* Subsection summaries from those sections

---

## ✅ Constraints Met

* ✅ No internet access during execution
* ✅ Runs on CPU (no GPU)
* ✅ Fully offline and Dockerized
* ✅ No ML model used
* ✅ Output generated in under 60 seconds for 3–5 PDFs
