
import fitz
from pathlib import Path

# Research paper folder location
PDF_FOLDER = Path("uploaded_papers")

def extract_text_from_pdf(pdf_path):

    document = fitz.open(pdf_path)

    full_text = ""

    for page_number, page in enumerate(document, start=1):

        text = page.get_text()

        full_text += f"\n--- Page {page_number} ---\n"
        full_text += text

    document.close()

    return full_text


# Extract all PDF files
for pdf_file in PDF_FOLDER.glob("*.pdf"):

    print(f"\nProcessing: {pdf_file.name}")

    extracted_text = extract_text_from_pdf(pdf_file)

    output_file = Path("dataset") / f"{pdf_file.stem}.txt"

    output_file.write_text(extracted_text, encoding="utf-8")

    print(f"Text saved: {output_file}")

print("\nAll PDF files processed successfully!")
