#!/bin/python3
"""SuttaCentral HTML and segment-id helpers for Khandhakas."""

from typing import Mapping, Optional, Sequence
import re

# The <h5>s are labels inside of the text rather than divisions of it
HEADING_RE = re.compile(r"<h([2-4])\b")
END_OF_CHAPTER_RE = re.compile(r"class='end(sutta|book)'")
END_MARKER_RE = re.compile(r"<p class='end(sutta|book)?'>\{\}")
# e.g. "The first wonder is finished."
END_OF_PASSAGE_RE = re.compile(r"^<p class='end'>\{\}</p>$")
RULE_RE = re.compile(r"<(p|li)\b[^>]*\bclass='rule'[^>]*>")
COUNTER_RE = re.compile(r"\sdata-counter='([^']*)'")
COUNTED_PARAGRAPH_RE = re.compile(r"<p data-counter='([^']*)'>")
LIST_ITEM_RE = re.compile(r"<li(?: value='(\d+)')?>")
BLOCK_TAG_RE = re.compile(
  r"<(/?)(p|li|ol|ul|dl|dt|dd|blockquote|section)\b(?:[^>]*\bclass='([^']*)')?[^>]*>"
)
# Embedded texts which are kept whole
STORY_SECTIONS = frozenset({'suttanta', 'jataka'})

# An open block-level HTML element: (tag, css class)
Element = tuple[str, str]


def segment_numbers(key: str) -> list[str]:
  """ "pli-tv-kd20:27.2.8" -> ['27', '2', '8'] """
  return key.split(':')[1].split('.')


def paragraph_of(key: str) -> list[str]:
  """The "paragraph" that the segment id says it's part of.

  pli-tv-kd20:27.2.8 is in ['27', '2'], as is pli-tv-kd15:16.1.11.2
  whereas pli-tv-kd16:7.5 is in ['7']."""
  numbers = segment_numbers(key)
  return numbers[:2] if len(numbers) > 2 else numbers[:1]


def first_number(key: str) -> str:
  """ "pli-tv-kd20:27.2.8" -> "27" """
  return segment_numbers(key)[0]


def block_tags(fragment: str) -> list[tuple[bool, str, str]]:
  """Returns (is_closing, tag, css class) for each block-level tag in `fragment`"""
  return [
    (bool(closing), tag, css_class)
    for closing, tag, css_class in BLOCK_TAG_RE.findall(fragment)
  ]


def update_open_elements(
  open_elements: tuple[Element, ...], fragment: str,
) -> tuple[tuple[Element, ...], list[Element]]:
  """Works out which block-level elements are still open after `fragment`.

  Returns (the new open elements, the outermost elements which got closed).
  A closing tag closes the innermost element with that tag, along with
  anything left open inside of it. One that matches nothing is ignored."""
  elements = list(open_elements)
  closed_outermost: list[Element] = []
  for closing, tag, css_class in block_tags(fragment):
    if not closing:
      elements.append((tag, css_class))
      continue
    for i in range(len(elements) - 1, -1, -1):
      if elements[i][0] == tag:
        if i == 0:
          closed_outermost.append(elements[i])
        del elements[i:]
        break
  return (tuple(elements), closed_outermost)


def heading_level(template: str) -> Optional[int]:
  """Returns 2 for an <h2> etc. or None if this isn't one of the headings dividing up the text"""
  heading = HEADING_RE.search(template)
  return int(heading.group(1)) if heading else None


def rule_tag(template: str) -> Optional[re.Match]:
  """Returns the opening tag of the rule starting in `template`, if there is one"""
  return RULE_RE.search(template)


def rule_end(html: Mapping[str, str], keys: Sequence[str], start: int, tag: re.Match) -> int:
  """Returns the index in `keys` of the last segment of the rule starting at `start`"""
  closing_tag = f"</{tag.group(1)}>"
  end = start
  while closing_tag not in html[keys[end]].split('{}', 1)[1] and end < len(keys) - 1:
    end += 1
  return end


def is_end_of_chapter(template: str) -> bool:
  return bool(END_OF_CHAPTER_RE.search(template))


def is_end_marker(template: str) -> bool:
  """Is this any of the lines announcing that something has finished?"""
  return bool(END_MARKER_RE.search(template))


def is_end_of_passage(template: str) -> bool:
  """Is this a line announcing that some part of the chapter has finished?"""
  return bool(END_OF_PASSAGE_RE.match(template))


def is_homage(template: str) -> bool:
  """Is this the "Namo tassa..."?"""
  return "class='namo'" in template


def is_counted(template: str) -> bool:
  """Is this one of the paragraphs that SuttaCentral numbers in the margin?"""
  return 'data-counter' in template


def starts_story(template: str) -> bool:
  return any(f"<section class='{story}'" in template for story in STORY_SECTIONS)


def is_ruled_off(template: str) -> bool:
  """Is there a horizontal rule above this?
  (Not counting those between numbered paragraphs, which are never divisions)"""
  return '<hr' in template and not is_counted(template)
