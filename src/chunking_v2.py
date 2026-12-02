
from pathlib import Path
import re


def load_and_chunk(file_path, source, chunk_size=350):
    text = Path(file_path).read_text(encoding="utf-8")

    # Remove an accidental escape character before Markdown headings.
    text = re.sub(r"(?m)^\\(?=#)", "", text)

    sections = re.split(r"(?m)^##\s+", text)

    chunks = []
    section_number = 0

    for section in sections:
        section = section.strip()

        if not section or section.startswith("# "):
            continue

        lines = section.splitlines()
        heading = lines[0].strip()

        content = "\n".join(lines[1:]).strip()

        if not content:
            continue

        section_number += 1

        prefix = "hr" if source == "hr_policy.md" else "it"
        section_id = f"{prefix}_{section_number:03d}"

        # Keep each paragraph intact.
        paragraphs = [
            p.strip()
            for p in re.split(r"\n\s*\n", content)
            if p.strip()
        ]

        current_paragraphs = []
        current_length = 0
        part = 0

        for paragraph in paragraphs:
            paragraph_length = len(paragraph)

            if (
                current_paragraphs
                and current_length + paragraph_length > chunk_size
            ):
                chunk_text = "\n\n".join(current_paragraphs)

                chunks.append({
                    "id": f"{section_id}_v2_{part:02d}",
                    "text": f"{heading}\n\n{chunk_text}",
                    "source": source,
                    "section_id": section_id,
                    "section": heading
                })

                part += 1
                current_paragraphs = []
                current_length = 0

            current_paragraphs.append(paragraph)
            current_length += paragraph_length

        # Save the remaining paragraphs.
        if current_paragraphs:
            chunk_text = "\n\n".join(current_paragraphs)

            chunks.append({
                "id": f"{section_id}_v2_{part:02d}",
                "text": f"{heading}\n\n{chunk_text}",
                "source": source,
                "section_id": section_id,
                "section": heading
            })

    return chunks


if __name__ == "__main__":
    all_chunks = []

    for filename in ["hr_policy.md", "it_policy.md"]:
        all_chunks.extend(
            load_and_chunk(Path("data") / filename, filename)
        )

    print("Total RAG v2 chunks:", len(all_chunks))

    for chunk in all_chunks[:5]:
        print("\nID:", chunk["id"])
        print("Section:", chunk["section"])
        print("Section ID:", chunk["section_id"])
        print("Text:", chunk["text"])
