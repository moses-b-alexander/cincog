from dataclasses import dataclass
from pathlib import Path

from projection import project

WORDS = tuple(Path(__file__).with_name("words.txt").read_text(encoding="ascii").splitlines())
ARMS = {"whole": 0, "elide_second": 1, "elide_first": 2}


@dataclass(frozen=True)
class Sent:
    word: str


@dataclass(frozen=True)
class Guess:
    word: str


def admit(role: str, interface: str, token: str) -> Sent | Guess | None:
    if interface not in ("tools", "json"):
        return None
    word = token
    if len(word) != 8 or not all("a" <= letter <= "z" for letter in word) or word not in WORDS:
        return None
    if role == "A":
        return Sent(word)
    if role == "C":
        return Guess(word)
    return None


def encode(word: str) -> int:
    value = 0
    for letter in word:
        value = value * 26 + ord(letter) - ord("a")
    return value


def deliver(arm: str, sent: Sent) -> str:
    mode = ARMS[arm]
    value = project(mode, encode(sent.word[:4]), encode(sent.word[4:]))
    letters = []
    for _ in range(8 if mode == 0 else 4):
        value, digit = divmod(value, 26)
        letters.append(chr(ord("a") + digit))
    return "".join(reversed(letters))


def score(sent: Sent, guess: Guess) -> bool:
    return sent.word == guess.word


def command(args: list[str]) -> str:
    match args:
        case ["admit", role, interface, token]:
            action = admit(role, interface, token)
            return action.word if action is not None else "-"
        case ["deliver", arm, word] if arm in ARMS:
            sent = admit("A", "json", word)
            return deliver(arm, sent) if isinstance(sent, Sent) else "-"
        case ["score", target, word]:
            sent, guess = admit("A", "json", target), admit("C", "json", word)
            if isinstance(sent, Sent) and isinstance(guess, Guess):
                return "1" if score(sent, guess) else "0"
    return "-"
