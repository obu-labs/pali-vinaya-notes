#!/bin/python3
"""A read-only view of the segmented texts SuttaCentral's "bilarasuttas" API returns."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Mapping, Optional, Sequence
import re

_SAME_PREFIX_RANGE_RE = re.compile(r"^(\d+(?:\.\d+)*)\.(\d+)-\1\.(\d+)$")
_TRAILING_RANGE_RE = re.compile(r"^(\d+(?:\.\d+)*\.)?(\d+)-(\d+)$")
_MAX_RANGE_EXPANSION = 100


def without_blanks(texts: Mapping[str, str]) -> dict[str, str]:
  return {key: text for key, text in texts.items() if text and text.strip()}


def _expand_pts_range(raw: str) -> list[str]:
  """Expands a hyphenated PTS reference like '20.4-5' or '1.334-336' into individual IDs."""
  if match := _SAME_PREFIX_RANGE_RE.match(raw):
    prefix, start, end = f"{match.group(1)}.", int(match.group(2)), int(match.group(3))
  elif match := _TRAILING_RANGE_RE.match(raw):
    prefix, start, end = match.group(1) or "", int(match.group(2)), int(match.group(3))
  else:
    return [raw]
  if start <= end and end - start <= _MAX_RANGE_EXPANSION:
    return [f"{prefix}{n}" for n in range(start, end + 1)]
  return [raw]


def pts_references(reference_text: str, prefix: str) -> list[str]:
  """Extracts normalized numbers for `prefix` (e.g. 'pts-cs' or 'pts-vp-pli')
  from a comma-separated SuttaCentral reference string.

  Filters out other reference systems, handles multiple tokens of the same
  prefix on one segment, and expands hyphenated ranges such as 'pts-cs20.4-5'
  into ['20.4', '20.5'] or 'pts-vp-pli1.334-336' into ['1.334', '1.335', '1.336'].
  """
  numbers: list[str] = []
  for token in reference_text.split(","):
    token = token.strip()
    if not token.startswith(prefix):
      continue
    raw = token[len(prefix):].strip()
    if not raw or raw.startswith("-"):
      continue
    numbers.extend(_expand_pts_range(raw))
  return numbers


def pts_vp_pli_paths_for_segments(
  keys: Sequence[str],
  references: Mapping[str, str],
  resolve_path: Callable[[str], Optional[Path]],
) -> dict[str, Path]:
  """Maps each `pts-vp-pli:<vol>.<page>` marker in `keys` to the first rendered
  note on that page.

  If a page marker sits on an unrendered segment (such as a pre-rule header),
  this falls forward through subsequent segments on the same page (stopping at
  the next `pts-vp-pli` marker) to find the first rendered note on that page.
  Pages with no rendered segments at all are omitted.
  """
  paths: dict[str, Path] = {}
  for i, key in enumerate(keys):
    ref = references.get(key)
    if not ref:
      continue
    vp_nums = pts_references(ref, "pts-vp-pli")
    if not vp_nums:
      continue
    path = resolve_path(key)
    if path is None:
      for j in range(i + 1, len(keys)):
        next_ref = references.get(keys[j])
        if next_ref and pts_references(next_ref, "pts-vp-pli"):
          break
        path = resolve_path(keys[j])
        if path is not None:
          break
    if path is None:
      continue
    for vp in vp_nums:
      paths.setdefault(f"pts-vp-pli:{vp}", path)
  return paths


def register_plain_if_absent(store, entries: Mapping[str, Path]) -> None:
  """Adds `{id: path}` plain entries to an `IDRangePathStore` without overwriting
  existing ones, safely ignoring `ValueError` from non-integer IDs on misses."""
  for key, path in entries.items():
    try:
      exists = store.get(key) is not None
    except ValueError:
      exists = False
    if not exists:
      store.add(key, "", path)


@dataclass(frozen=True)
class BilaraText:
  """A text as a list of segment ids (`keys`) and what there is for each of them:
  the `html` it goes in (with a "{}" for where), its `translation`, its `root`
  text, any `comments` on the translation, `variants` of the root, and
  cross-edition `references`."""
  keys: list[str]
  html: Mapping[str, str]
  translation: Mapping[str, str]
  root: Mapping[str, str]
  comments: Mapping[str, str] = field(default_factory=dict)
  variants: Mapping[str, str] = field(default_factory=dict)
  references: Mapping[str, str] = field(default_factory=dict)

  @classmethod
  def from_json(cls, data: dict) -> 'BilaraText':
    """Takes the API's response, minus the blanks it has for the
    segments that don't have a comment, variant, or reference."""
    return cls(
      keys=list(data['keys_order']),
      html=data['html_text'],
      translation=data['translation_text'],
      root=data['root_text'],
      comments=without_blanks(data.get('comment_text', {})),
      variants=without_blanks(data.get('variant_text', {})),
      references=without_blanks(data.get('reference_text', {})),
    )

  def en(self, key: str) -> str:
    return self.translation.get(key, '')

  def pali(self, key: str) -> str:
    return self.root.get(key, '')

  def size(self, keys: Iterable[str]) -> int:
    """How many of `keys` have been translated"""
    return sum(1 for key in keys if self.en(key).strip())
