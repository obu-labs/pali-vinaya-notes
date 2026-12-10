#!/bin/python3
"""Naming the notes and their folders."""

from functools import reduce
from typing import Collection, Iterable, Sequence
import re

from unidecode import unidecode

from utils.bilara import BilaraText

from .markup import is_end_of_passage, is_homage, rule_tag

HEADING_TITLE_LENGTH = 100
UNIT_TITLE_LENGTH = 70
FINISHED_RE = re.compile(r"^(.+?),? (?:is|are) finished\.?$")
# "The first section for recitation is finished" doesn't name what was in it
UNINFORMATIVE_ENDING_RE = re.compile(r"recitation|sections|chapter")

TAG_RE = re.compile(r"<[^>]+>")
# e.g. "3. ", "14.1. " or "17–18. "
NUMBER_PREFIX_RE = re.compile(r"^\d+([.–-]\d+)*\.\s+")
SENTENCE_END_RE = re.compile(r"[.?!][”’]*(?=\s|$)")
ENDS_SENTENCE_RE = re.compile(r"[.?!][”’]*$")
# Not a good look at the end of a truncated title
TRAILING_WORDS = frozenset({
  'a', 'an', 'the', 'of', 'to', 'as', 'and', 'or', 'in', 'for', 'with', 'at',
  'by', 'on', 'who', 'that', 'is', 'are', 'be', 'if', 'but', 'from', 'when',
  'which', 'has', 'have', 'not', 'was', 'were', 'than', 'into',
})


def plain_text(html: str) -> str:
  """Strips the tags and extra whitespace out of `html`"""
  return re.sub(r"\s+", " ", TAG_RE.sub("", html)).strip()


def strip_number_prefix(title: str) -> str:
  """ "17–18. The account of Ambapālī" -> "The account of Ambapālī" """
  return NUMBER_PREFIX_RE.sub("", title)


def ends_sentence(text: str) -> bool:
  return bool(ENDS_SENTENCE_RE.search(text))


def first_sentence(text: str, min_length: int = 12) -> str:
  """Returns `text` up to (not including) the end of its first sentence,
  unless that would leave fewer than `min_length` characters."""
  end = SENTENCE_END_RE.search(text)
  if end and end.start() >= min_length:
    return text[:end.start()]
  return text


def append_phrase(text: str, phrase: str) -> str:
  """Adds `phrase` to `text` with a space, unless `text` ends with a dash"""
  if text.endswith("—"):
    return text + phrase
  return f"{text} {phrase}".strip()


def join_phrases(phrases: Iterable[str]) -> str:
  return reduce(append_phrase, phrases, "")


def filename_title(
  text: str,
  max_length: int,
  trailing_words: Collection[str] = TRAILING_WORDS,
) -> str:
  """Turns a bit of text into something safe to use in a filename and a link.

  Titles longer than `max_length` are cut off at the end of a word
  (and not at one of the `trailing_words`)."""
  text = unidecode(plain_text(text))
  text = re.sub(r"(?<=\d)\.(?=\d)", "\0", text) # keep any decimal points
  text = re.sub(r"\s*(?:--|[:;])\s*", ", ", text)
  text = re.sub(r"[^A-Za-z0-9 ,'()\0-]", "", text)
  text = re.sub(r"\s+", " ", text)
  text = re.sub(r"(?:\s*,)+", ",", text).strip(" ,-'")
  if len(text) > max_length:
    words = text[:max_length + 1].split(" ")[:-1]
    while len(words) > 1 and words[-1].strip(",-'").lower() in trailing_words:
      words.pop()
    text = " ".join(words).rstrip(" ,-'")
  return text.replace("\0", ".") or "Untitled"


def folder_name(acronym: str, pali_title: str) -> str:
  """e.g. "Kd 4 Pavarana" for the Pavāraṇākkhandhaka"""
  name = pali_title.strip()
  if name.endswith('khandhaka'):
    name = name[:-len('khandhaka')]
    if name.endswith('k'):
      name = name[:-1]
  return f"{acronym} {unidecode(name)}"


def heading_title(text: BilaraText, key: str) -> str:
  """The heading at `key` in English (or failing that in Pāli) without its number"""
  return strip_number_prefix(plain_text(text.en(key)) or plain_text(text.pali(key)))


def unit_title(text: BilaraText, keys: Sequence[str]) -> str:
  """Untitled units are named for what the text says has just "finished",
  or else for their (first) rule, or else for their opening line."""
  last = next((k for k in reversed(keys) if text.en(k).strip()), None)
  if last and is_end_of_passage(text.html[last]):
    finished = FINISHED_RE.match(first_sentence(plain_text(text.en(last))))
    if finished and not UNINFORMATIVE_ENDING_RE.search(finished.group(1)):
      return finished.group(1)
  keys = [k for k in keys if not is_homage(text.html[k])]
  start = next((
    i for i, k in enumerate(keys)
    if rule_tag(text.html[k]) and text.en(k).strip()
  ), 0)
  title = ""
  for key in keys[start:]:
    title = append_phrase(title, plain_text(text.en(key)))
    # Short opening lines such as "The Buddha said," don't say much
    if len(title) >= UNIT_TITLE_LENGTH // 2 or ends_sentence(title):
      break
  return first_sentence(title).strip("“”‘’ ") or "Untitled"


def note_stem(number: Sequence[int], title: str, is_heading: bool) -> str:
  """The filename (without the ".md") for a note"""
  dotted = ".".join(str(n) for n in number)
  limit = HEADING_TITLE_LENGTH if is_heading else UNIT_TITLE_LENGTH
  return f"{dotted} - {filename_title(title, limit)}"


def toc_stem(chapter_title: str) -> str:
  return "0 - " + filename_title(chapter_title, HEADING_TITLE_LENGTH)
