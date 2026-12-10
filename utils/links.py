#!/bin/python3
"""Fixing up links to SuttaCentral and reference works in translations and notes."""

from typing import Callable, Optional
import re

# Ajahn Brahmali's notes link to the rules by their Vibhaṅga id.
# When the link doesn't name a segment we have a note for (see
# mdutils.rewrite_suttacentral_links_in_folder), we send it to the rule's note.
RULE_HREF_RE = re.compile(
  r"href=(['\"])https://suttacentral\.net/"
  r"(pli-tv-b[ui]-vb-[a-z]{2}\d+|B[ui] [A-Z][a-z] \d+)/en/brahmali/?(?:#([0-9.]*))?\1"
)
RULE_MENTION_RE = re.compile(r"\b(Bu|Bi) (Pj|Ss|Ay|Np|Pc|Pd|Sk) (\d+)\b")
ANCHOR_SPLIT_RE = re.compile(r"(<a\b.*?</a>)", re.DOTALL)
# Some links in the translations ("To be expanded as in Kd 7:6.1.1" or Vibhaṅga
# relinquishment procedures) leave off the "/en/brahmali" that mdutils looks for
# when it rewrites SuttaCentral links into internal vault links.
BARE_LINK_RE = re.compile(r"(https://suttacentral\.net/pli-tv-[\w-]+)(?=#)")
# Ajahn Brahmali's notes sometimes link Sutta Piṭaka texts (dn, mn, sn, an, ud,
# iti, thig, ...) with "/en/brahmali" instead of Bhikkhu Sujato's translation.
SUTTA_BRAHMALI_RE = re.compile(
  r"(https://suttacentral\.net/(?!pli-tv-|edition/)[a-z][a-z0-9.-]+)/en/brahmali\b"
)
SAF_RE = re.compile(r"\bSAF\b")
SAF_URL = "https://buddhistuniversity.net/content/articles/south-asian-flora_liyanaratne"
OPM_RE = re.compile(r"\bOPM\b")
OPM_URL = "https://archive.org/details/oldestpalimanuscriptoscarvonhinueber_931_d"
TRUNCATED_DISCOURSE_RE = re.compile(
  r"https://discourse\.suttacentral\.net/t/on-the-brahmin-who-said-hu(?!/\d)"
)

EXTERNAL_TEXT_LINKS = (
  (
    "OPM, pp. 13-20 and 27",
    f'<a href="{OPM_URL}">OPM</a>, pp. '
    f'<a href="{OPM_URL}/page/13/mode/1up">13-20</a> and '
    f'<a href="{OPM_URL}/page/27/mode/1up">27</a>',
  ),
  (
    "Atharva Veda 11.3.26a, 15.1.8a",
    'Atharva Veda <a href="https://en.wikisource.org/wiki/Atharva-Veda_Samhita/Book_XI/Hymn_3">11.3.26a</a>, '
    '<a href="https://en.wikisource.org/wiki/Atharva-Veda_Samhita/Book_XV/Paryaya_1">15.1.8a</a>',
  ),
  (
    "Bṛhadāraṇyaka Upaniṣad 14.7.3.1",
    '<a href="https://www.wisdomlib.org/hinduism/book/the-brihadaranyaka-upanishad/d/doc122154.html">'
    'Bṛhadāraṇyaka Upaniṣad 14.7.3.1</a>',
  ),
  (
    "Chāndogya Upaniṣad 2.24.1",
    '<a href="https://www.wisdomlib.org/hinduism/book/chandogya-upanishad-english/d/doc238916.html">'
    'Chāndogya Upaniṣad 2.24.1</a>',
  ),
)


def complete_bare_links(html: str) -> str:
  """ "suttacentral.net/pli-tv-kd7#6.1.1" -> "suttacentral.net/pli-tv-kd7/en/brahmali#6.1.1" """
  return BARE_LINK_RE.sub(r"\1/en/brahmali", html)


def fix_external_links(note: str) -> str:
  """Fixes Sutta Piṭaka SuttaCentral URLs (brahmali -> sujato) and links
  selected reference works (SAF, Vedic/Upaniṣadic citations, broken Discourse URL)
  in a translator's HTML note."""
  note = SUTTA_BRAHMALI_RE.sub(r"\1/en/sujato", note)
  parts = ANCHOR_SPLIT_RE.split(note)
  for i in range(0, len(parts), 2):
    part = SAF_RE.sub(f'<a href="{SAF_URL}">SAF</a>', parts[i])
    part = TRUNCATED_DISCOURSE_RE.sub(
      '<a href="https://discourse.suttacentral.net/t/on-the-brahmin-who-said-hu/34440">'
      'On the brahmin who said “huṁ”</a>',
      part,
    )
    for text, linked in EXTERNAL_TEXT_LINKS:
      part = part.replace(text, linked)
    # Link any remaining bare OPM mentions (skipping the ones just linked above)
    subparts = ANCHOR_SPLIT_RE.split(part)
    for j in range(0, len(subparts), 2):
      subparts[j] = OPM_RE.sub(f'<a href="{OPM_URL}">OPM</a>', subparts[j])
    parts[i] = "".join(subparts)
  return "".join(parts)


def rule_uid_for_mention(sangha: str, rule_class: str, number: str) -> str:
  """("Bu", "Ss", "13") -> "pli-tv-bu-vb-ss13" """
  return f"pli-tv-{sangha.lower()}-vb-{rule_class.lower()}{number}"


def link_rule_mentions(
  note: str,
  href_for_rule: Callable[[str], Optional[str]],
  has_note_for_segment: Callable[[str], bool],
) -> str:
  """Points the Pātimokkha rules mentioned in `note` (html) at their notes.

  `href_for_rule` takes a rule's uid ("pli-tv-bu-vb-ss13") and returns the link
  to its note, or None if it hasn't got one. `has_note_for_segment` says whether
  a particular segment ("pli-tv-bu-vb-ss13:1.2.3") will be linked up later on."""
  def replace_href(match: re.Match) -> str:
    uid = match.group(2)
    if ' ' in uid: # A typo'd link such as "suttacentral.net/Bi Pc 12/en"
      uid = rule_uid_for_mention(*uid.split(' '))
    segment = (match.group(3) or '').rstrip('.')
    if segment and has_note_for_segment(f"{uid}:{segment}"):
      return f'href="https://suttacentral.net/{uid}/en/brahmali#{segment}"'
    href = href_for_rule(uid)
    if not href:
      return match.group(0)
    return f'href="{href}"'

  def replace_mention(match: re.Match) -> str:
    href = href_for_rule(rule_uid_for_mention(*match.groups()))
    if not href:
      return match.group(0)
    return f'<a href="{href}">{match.group(0)}</a>'

  parts = ANCHOR_SPLIT_RE.split(note)
  for i, part in enumerate(parts):
    if i % 2: # an existing <a> tag
      parts[i] = RULE_HREF_RE.sub(replace_href, part)
    else:
      parts[i] = RULE_MENTION_RE.sub(replace_mention, part)
  return "".join(parts)
