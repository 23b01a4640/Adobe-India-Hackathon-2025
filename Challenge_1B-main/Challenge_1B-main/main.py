import json
import fitz  # PyMuPDF
import os
import numpy as np
from datetime import datetime
import time
import re

def simple_sentence_split(text):
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
    result = []
    for sent in sentences:
        if len(sent.split()) > 50:
            subsents = re.split(r'(?<=[.!?])\s+|\s*[;]\s*', sent)
            result.extend([s.strip() for s in subsents if s.strip()])
        else:
            result.append(sent.strip())
    return [s for s in result if s]

def clean_text(text):
    import unicodedata
    import re
    if not isinstance(text, str):
        return text
    custom_chars = {
        '•': '*', '‣': '*', '⁃': '*', '⁎': '*', '⁕': '*', '★': '*', '⭐': '*',
        '▪': '*', '▫': '*', '◦': '*', '●': '*', '○': '*',
        '"': '"', '–': '-', '—': '-', '…': '...', '\u00a0': ' ',
        '’': "'", '‘': "'", '“': '"', '”': '"'
    }
    for old, new in custom_chars.items():
        text = text.replace(old, new)
    ligature_pattern = re.compile(r'[\ufb00-\ufb06]')
    def replace_ligature(match):
        ligature_map = {
            '\ufb00': 'ff', '\ufb01': 'fi', '\ufb02': 'fl',
            '\ufb03': 'ffi', '\ufb04': 'ffl', '\ufb05': 'ft',
            '\ufb06': 'st'
        }
        return ligature_map.get(match.group(0), match.group(0))
    text = ligature_pattern.sub(replace_ligature, text)
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(c for c in text if not unicodedata.combining(c) and ord(c) < 128)
    text = re.sub(r'\b\d+\b(?:\s*\|\s*Page)?\s*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*(?:Page\s+\d+|\d+\s*of\s*\d+)\s*$', '', text, flags=re.MULTILINE)
    text = ' '.join(text.split())
    return text.strip().lower()

def extract_sections_from_pdf(pdf_path, chunk_size=350):
    doc = fitz.open(pdf_path)
    sections = []
    current_text = []
    current_pages = set()
    try:
        for page_num in range(len(doc)):
            page = doc[page_num]
            blocks = page.get_text("dict")["blocks"]
            page_text = []
            for block in blocks:
                if block["type"] == 0:
                    block_text = " ".join(span["text"] for line in block["lines"]
                                          for span in line["spans"]).strip()
                    block_text = clean_text(block_text)
                    if block_text:
                        page_text.append(block_text)
            if page_text:
                text = "\n".join(page_text)
            else:
                text = page.get_text().strip()
            if text:
                sentences = simple_sentence_split(text)
                for sent in sentences:
                    sent = sent.strip()
                    if sent:
                        current_text.append(sent)
                        current_pages.add(page_num + 1)
                        text_so_far = " ".join(current_text)
                        words = text_so_far.split()
                        create_section = False
                        if len(words) >= chunk_size:
                            create_section = True
                        elif sent.endswith('.') and len(words) >= chunk_size * 0.8:
                            create_section = True
                        if create_section:
                            cleaned_text = clean_text(text_so_far)
                            if len(cleaned_text.split()) >= 50:
                                sections.append({
                                    'text': cleaned_text,
                                    'pages': sorted(list(current_pages)),
                                    'document': os.path.basename(pdf_path)
                                })
                                current_text = []
                                current_pages = set()
        if current_text:
            text_so_far = " ".join(current_text)
            cleaned_text = clean_text(text_so_far)
            if len(cleaned_text.split()) >= 50:
                sections.append({
                    'text': cleaned_text,
                    'pages': sorted(list(current_pages)),
                    'document': os.path.basename(pdf_path)
                })
    finally:
        doc.close()
    return sections

def normalize_text(text):
    if not isinstance(text, str):
        return text
    replacements = [
        ("â€™", "'"), ("â€—", "–"), ("â€”", "—"), ("â€œ", '“'),
        ("â€", '”'), ("â€¦", '…'), ("â¢", '•'), ("âœ", '“'),
        ("â", '”'), ("\u2019", "’"), ("\u201c", '“'), ("\u201d", '”'),
        ("\u2013", '–'), ("\u2014", '—'), ("\u2026", '…'),
        ("\u2022", '•'), ("\u00a0", ' ')
    ]
    for bad, good in replacements:
        text = text.replace(bad, good)
    return text

def main():
    start_time = time.time()
    with open('input.json', 'r') as f:
        input_data = json.load(f)

    query = clean_text(f"{input_data['persona']['role']}. {input_data['job_to_be_done']['task']}")
    all_sections = []

    for doc in input_data['documents']:
        pdf_path = os.path.join('input', doc['filename'])
        if not os.path.exists(pdf_path):
            continue
        print(f"Processing {pdf_path}...")
        sections = extract_sections_from_pdf(pdf_path)
        all_sections.extend(sections)

    if not all_sections:
        print("No sections found in any document. Exiting.")
        return

    # Basic heuristic: sort by number of matching words (non-ML fallback)
    def simple_score(section_text):
        query_words = set(query.split())
        section_words = set(section_text.split())
        return len(query_words & section_words)

    for section in all_sections:
        section['score'] = simple_score(section['text'])

    all_sections.sort(key=lambda x: x['score'], reverse=True)
    top_sections = [s for s in all_sections if s['score'] > 0][:10]

    if len(top_sections) < 3:
        top_sections = all_sections[:3]

    refined_sections = []
    for section in top_sections:
        sentences = simple_sentence_split(section['text'])
        refined_text = " ".join(sentences[:3])
        refined_sections.append({
            'document': section['document'],
            'refined_text': clean_text(refined_text),
            'page_number': section['pages'][0] if section['pages'] else None
        })

    output = {
        'metadata': {
            'persona': input_data['persona']['role'],
            'job': input_data['job_to_be_done']['task'],
            'timestamp': datetime.now().isoformat()
        },
        'extracted_sections': [
            {
                'document': section['document'],
                'page_number': section['pages'][0] if section['pages'] else None,
                'importance_rank': i + 1
            } for i, section in enumerate(top_sections)
        ],
        'subsection_analysis': refined_sections
    }

    os.makedirs('output', exist_ok=True)
    output_path = os.path.join('output', 'output.json')
    with open(output_path, 'w', encoding='ascii') as f:
        json.dump(output, f, indent=2, ensure_ascii=True)

    print(f"Processing completed in {time.time() - start_time:.2f} seconds")
    print(f"Results saved to {output_path}")

if __name__ == "__main__":
    main()
