#!/bin/python3
"""Maps PTS references (`pts-cs` and `pts-vp-pli`) in a Khandhaka to its notes."""

from pathlib import Path
from typing import Mapping, Optional, Sequence

from utils.bilara import BilaraText, pts_references, pts_vp_pli_paths_for_segments

from .model import Note
from .planning import walk

_PTS_CS_PREFIX = "pts-cs"

# Workaround for missing `pts-cs` markers in SuttaCentral's upstream `bilara-data`
# reference files; harmless once fixed upstream.
MISSING_PTS_CS: Mapping[str, tuple[str, ...]] = {
  "pli-tv-kd18:9.1.1": ("9.1",),
  "pli-tv-kd20:17.1.1": ("17.1",),
}


def _first_readable(note: Note) -> Optional[Note]:
  """The first note in `note`'s subtree that contains body segments."""
  return next((n for n in note.walk() if n.keys), None)


def _lowest_common_ancestor(notes: Sequence[Note]) -> Optional[Note]:
  """The deepest Note that is an ancestor of (or equal to) every note in `notes`."""
  chains: list[list[Note]] = []
  for note in notes:
    chain: list[Note] = []
    current: Optional[Note] = note
    while current is not None:
      chain.append(current)
      current = current.parent
    chain.reverse()
    chains.append(chain)
  lca: Optional[Note] = None
  for level in zip(*chains):
    first = level[0]
    if all(node is first for node in level[1:]):
      lca = first
    else:
      break
  return lca


def _segment_to_content_note(notes: Sequence[Note]) -> dict[str, Note]:
  """Maps every segment key (including `.0` heading keys) to the content note
  where its text actually begins."""
  key_to_note: dict[str, Note] = {}
  for note in walk(notes):
    for key in note.keys:
      key_to_note[key] = note
    if note.heading_key:
      target = note if note.keys else _first_readable(note)
      if target is not None:
        key_to_note[note.heading_key] = target
  return key_to_note


def pts_cs_paths(
  uid: str,
  text: BilaraText,
  notes: Sequence[Note],
  *,
  _key_to_note: Optional[Mapping[str, Note]] = None,
) -> dict[str, Path]:
  """Returns `{f"pts-cs-kd{k}:{pts_num}": path}` for every `pts-cs` marker in `text`.

  Subsection markers (e.g. `50.1`) always point to the content note where that
  subsection's text begins — even if the marker sits on a `.0` heading segment
  whose note is a parent TOC.

  Section-level keys without a subsection (e.g. `pts-cs-kd8:24`) are also added:
  if a parent TOC note exclusively owns all notes of that PTS section (and starts
  at that section's first note), the section key points to that parent TOC note;
  otherwise it points to the first content note where the section begins.
  """
  prefix = f"{_PTS_CS_PREFIX}-{uid.removeprefix('pli-tv-')}"
  key_to_note = _key_to_note if _key_to_note is not None else _segment_to_content_note(notes)

  paths: dict[str, Path] = {}
  section_notes: dict[str, list[Note]] = {}
  section_seen: dict[str, set[Path]] = {}
  subtree_sections: dict[Path, set[str]] = {}

  for key in text.keys:
    ref = text.references.get(key, "")
    nums = pts_references(ref, _PTS_CS_PREFIX) if ref else []
    for extra in MISSING_PTS_CS.get(key, ()):
      if extra not in nums:
        nums.append(extra)
    if not nums:
      continue
    note = key_to_note.get(key)
    if note is None or note.path is None:
      continue
    for pts_num in nums:
      paths.setdefault(f"{prefix}:{pts_num}", note.path)
      section = pts_num.split(".", 1)[0]
      seen = section_seen.setdefault(section, set())
      if note.path not in seen:
        seen.add(note.path)
        section_notes.setdefault(section, []).append(note)
      ancestor: Optional[Note] = note
      while ancestor is not None:
        if ancestor.path is not None:
          subtree_sections.setdefault(ancestor.path, set()).add(section)
        ancestor = ancestor.parent

  for section, notes_for_section in section_notes.items():
    section_key = f"{prefix}:{section}"
    if section_key in paths:
      continue
    target = notes_for_section[0]
    if len(notes_for_section) > 1:
      lca = _lowest_common_ancestor(notes_for_section)
      if (
        lca is not None
        and lca.path is not None
        and subtree_sections.get(lca.path) == {section}
        and _first_readable(lca) is notes_for_section[0]
      ):
        target = lca
    assert target.path is not None
    paths[section_key] = target.path

  return paths


def pts_vp_pli_paths(
  text: BilaraText,
  notes: Sequence[Note],
  *,
  _key_to_note: Optional[Mapping[str, Note]] = None,
) -> dict[str, Path]:
  """Returns `{f"pts-vp-pli:{vol}.{page}": path}` for every PTS Pāli page marker."""
  key_to_note = _key_to_note if _key_to_note is not None else _segment_to_content_note(notes)
  def resolve(key: str) -> Optional[Path]:
    note = key_to_note.get(key)
    return note.path if note is not None else None
  return pts_vp_pli_paths_for_segments(text.keys, text.references, resolve)


def pts_paths(
  uid: str,
  text: BilaraText,
  notes: Sequence[Note],
) -> dict[str, Path]:
  """Returns all `pts-cs` and `pts-vp-pli` plain-store entries for a Khandhaka."""
  key_to_note = _segment_to_content_note(notes)
  return {
    **pts_cs_paths(uid, text, notes, _key_to_note=key_to_note),
    **pts_vp_pli_paths(text, notes, _key_to_note=key_to_note),
  }
