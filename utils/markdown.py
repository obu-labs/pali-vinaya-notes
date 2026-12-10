#!/bin/python3
"""Markdown, Pāli line, and Obsidian link helpers shared by Pātimokkha and Khandhaka generators."""

from pathlib import Path
from typing import Callable, Mapping, Optional, Sequence
import re

import markdownify

from vnmutils.mdutils import abs_path_to_obsidian_link_text

PARAGRAPH_BREAK_RE = re.compile(r"\n\s*\n")

# Takes a footnote's text and returns its inline marker (e.g. "[^1]")
Footnoter = Callable[[str], str]
VariantLocator = Callable[[list[str], str], Optional[Mapping[int, Sequence[str]]]]


def split_pali_words(line: str) -> list[str]:
  """Splits a Pāli line on whitespace and after em-dashes."""
  return line.replace('—', '— ').split()


def render_pali_line(
  pali: str,
  variant: Optional[str],
  key: str,
  footnote: Footnoter,
  locate_variants: VariantLocator,
) -> str:
  """Returns a Pāli line with its variant readings footnoted."""
  words = split_pali_words(pali)
  if not variant:
    line = " ".join(words)
  else:
    locations = locate_variants(words, key)
    if locations:
      line = " ".join(
        word + (footnote(" → ".join(locations[i])) if i in locations else "")
        for i, word in enumerate(words)
      )
    else:
      # We can't tell which word(s) this variant is about,
      # so the note just goes at the end of the line
      line = " ".join(words) + footnote(variant.strip())
  if "— " not in pali:
    line = line.replace("— ", "—") # undo the word splitting
  return line


def render_inline_markdown(html: str) -> str:
  """Converts an inline HTML fragment (e.g. <i lang='pi'>) to Markdown."""
  return markdownify.markdownify(html).strip()


def indent_later_paragraphs(markdown: str, indent: str = "    ") -> str:
  """Indents every paragraph after the first, which is what it takes
  to keep them all inside of the one markdown footnote or list item."""
  return PARAGRAPH_BREAK_RE.sub("\n\n" + indent, markdown)


def render_footnotes(
  footnotes: Sequence[str],
  heading: str = "Footnotes",
  blank_lines: bool = False,
) -> str:
  """Renders a `## Footnotes` section, or empty string if there are none."""
  if not footnotes:
    return ""
  if blank_lines:
    ret = f"\n## {heading}\n"
    for i, footnote in enumerate(footnotes):
      ret += f"\n[^{i + 1}]: {footnote}\n"
    return ret
  ret = f"\n## {heading}\n\n"
  for i, footnote in enumerate(footnotes):
    ret += f"[^{i + 1}]: {footnote}\n"
  return ret


def markdown_link(label: str, target: Path, cwd: Path) -> str:
  """Returns an Obsidian-compatible relative markdown link to `target` from `cwd`."""
  return f"[{label}{abs_path_to_obsidian_link_text(target, cwd)}"
