from pathlib import Path

folder = Path(r"C:\Users\Rashi Verma\Desktop\ticket_support_intelligence")

for file_path in folder.glob("*.txt"):
    """
    Knowing the character and word count of all the articles for deciding the chunking technique.
    """
    text = file_path.read_text(encoding="utf-8")
    char_count = len(text)
    word_count = len(text.split())
    print(f"{file_path.stem}: {char_count} characters, {word_count} words")