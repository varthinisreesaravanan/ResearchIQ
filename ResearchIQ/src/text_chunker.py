
from pathlib import Path
import re

DATASET_FOLDER = Path("dataset")

CHUNK_SIZE = 1500
CHUNK_OVERLAP = 200


def remove_references(text):
    # Remove bibliography/reference section
    pattern = re.compile(
        r"(?im)^\s*(references|bibliography|works cited)\s*$"
    )

    match = pattern.search(text)

    if match:
        text = text[:match.start()]

    return text


def split_text(text):

    text = remove_references(text)

    paragraphs = re.split(r"\n\s*\n", text)

    chunks = []
    current_chunk = ""

    for paragraph in paragraphs:

        paragraph = paragraph.strip()

        if not paragraph:
            continue

        if len(current_chunk) + len(paragraph) <= CHUNK_SIZE:
            current_chunk += paragraph + "\n\n"

        else:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())

            overlap = current_chunk[-CHUNK_OVERLAP:]

            current_chunk = overlap + "\n" + paragraph + "\n\n"

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


for text_file in DATASET_FOLDER.glob("*.txt"):

    if "_chunks" in text_file.stem:
        continue

    print(f"\nProcessing: {text_file.name}")

    text = text_file.read_text(encoding="utf-8")

    chunks = split_text(text)

    output_file = DATASET_FOLDER / f"{text_file.stem}_chunks.txt"

    with output_file.open("w", encoding="utf-8") as file:

        for index, chunk in enumerate(chunks, start=1):
            file.write(f"\n--- Chunk {index} ---\n")
            file.write(chunk)
            file.write("\n")

    print("Total chunks created:", len(chunks))

print("\nImproved text chunking completed!")
