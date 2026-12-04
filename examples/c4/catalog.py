from pathlib import Path

HERE = Path(__file__).resolve().parent
WORDS = tuple((HERE / "words.txt").read_text(encoding="ascii").splitlines())
ARMS = ("whole", "elide_second", "elide_first")
