import pypdf
import json

def preview_pdf(filepath, num_pages=5):
    with open(filepath, 'rb') as f:
        reader = pypdf.PdfReader(f)
        text = ""
        for i in range(min(num_pages, len(reader.pages))):
            text += f"--- Page {i+1} ---\n"
            text += reader.pages[i].extract_text() + "\n"
        return text

if __name__ == "__main__":
    filepath = "himnarioAcordes.pdf"
    preview = preview_pdf(filepath)
    with open("preview.txt", "w", encoding="utf-8") as f:
        f.write(preview)
    print("Preview saved to preview.txt")
