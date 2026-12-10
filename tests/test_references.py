"""Tests for mapping PTS references (`pts-cs` and `pts-vp-pli`) to notes."""

from pathlib import Path

from vnmutils.idrangepathstore import IDRangePathStore

from khandhakas.model import Note
from khandhakas.references import pts_cs_paths, pts_paths, pts_vp_pli_paths
from utils.bilara import (
  BilaraText,
  pts_references,
  pts_vp_pli_paths_for_segments,
  register_plain_if_absent,
)


def _make_text(keys_and_refs: list[tuple[str, str]]) -> BilaraText:
  keys = [k for k, _ in keys_and_refs]
  refs = {k: r for k, r in keys_and_refs if r}
  return BilaraText(
    keys=keys,
    html={k: "<p>{}</p>" for k in keys},
    translation={k: "text" for k in keys},
    root={k: "pali" for k in keys},
    references=refs,
  )


def test_pts_cs_numbers_filters_other_systems_and_splits_multiple():
  ref = (
    "csp1ed3.221, csp2ed3.221, dr4.268, mc4.235, ms3V_954, "
    "pts-cs1.5, pts-cs1.6, pts-cs1.7, pts-vp-pli1.158, pts-vp-en4.209, vri89.210"
  )
  assert pts_references(ref, "pts-cs") == ["1.5", "1.6", "1.7"]


def test_pts_cs_numbers_expands_hyphenated_ranges():
  assert pts_references("pts-cs20.4-5", "pts-cs") == ["20.4", "20.5"]
  assert pts_references("pts-cs20.4-20.6", "pts-cs") == ["20.4", "20.5", "20.6"]
  assert pts_references("pts-cs4-5", "pts-cs") == ["4", "5"]


def test_pts_cs_numbers_ignores_empty_or_non_pts_cs():
  assert pts_references("", "pts-cs") == []
  assert pts_references("pts-vp-pli1.86, pts-vp-en4.109, ms3V_482", "pts-cs") == []
  assert pts_references("pts-cs", "pts-cs") == []


def test_pts_cs_paths_maps_subsection_on_heading_to_leaf_not_multi_section_toc():
  # Mirrors Kd 1 sections 50 & 51 under a shared parent TOC note 37.
  toc = Note((37,), "Deadly disease", heading_key="pli-tv-kd1:50.1.0", path=Path("/kd1/37.md"))
  leaf_50 = Note((37, 1), "Age 15", keys=["pli-tv-kd1:50.1.1"], parent=toc, path=Path("/kd1/37.1.md"))
  leaf_51 = Note((37, 2), "Scaring crows", keys=["pli-tv-kd1:51.1.1"], parent=toc, path=Path("/kd1/37.2.md"))
  toc.children = [leaf_50, leaf_51]

  # Even when pts-cs50.1 sits on the .0 heading segment, it must map to leaf_50.
  text = _make_text([
    ("pli-tv-kd1:50.1.0", "pts-cs50.1"),
    ("pli-tv-kd1:50.1.1", ""),
    ("pli-tv-kd1:51.1.1", "pts-cs51.1"),
  ])
  assert pts_cs_paths("pli-tv-kd1", text, [toc]) == {
    "pts-cs-kd1:50.1": Path("/kd1/37.1.md"),
    "pts-cs-kd1:50": Path("/kd1/37.1.md"),
    "pts-cs-kd1:51.1": Path("/kd1/37.2.md"),
    "pts-cs-kd1:51": Path("/kd1/37.2.md"),
  }


def test_pts_cs_paths_maps_dedicated_section_toc_for_section_key():
  # Mirrors Kd 8 section 24 (Mv.VIII.24) owned exclusively by parent TOC note 21.
  toc = Note((21,), "Sangha robe-cloth", heading_key="pli-tv-kd8:24.1.0", path=Path("/kd8/21.md"))
  c1 = Note((21, 1), "Part 1", keys=["pli-tv-kd8:24.1.1", "pli-tv-kd8:24.2.1"], parent=toc, path=Path("/kd8/21.1.md"))
  c2 = Note((21, 2), "Part 2", keys=["pli-tv-kd8:24.3.1", "pli-tv-kd8:24.4.1"], parent=toc, path=Path("/kd8/21.2.md"))
  toc.children = [c1, c2]

  text = _make_text([
    ("pli-tv-kd8:24.1.0", ""),
    ("pli-tv-kd8:24.1.1", "pts-cs24.1"),
    ("pli-tv-kd8:24.2.1", "pts-cs24.2"),
    ("pli-tv-kd8:24.3.1", "pts-cs24.3"),
    ("pli-tv-kd8:24.4.1", "pts-cs24.4"),
  ])
  assert pts_cs_paths("pli-tv-kd8", text, [toc]) == {
    "pts-cs-kd8:24.1": Path("/kd8/21.1.md"),
    "pts-cs-kd8:24.2": Path("/kd8/21.1.md"),
    "pts-cs-kd8:24.3": Path("/kd8/21.2.md"),
    "pts-cs-kd8:24.4": Path("/kd8/21.2.md"),
    "pts-cs-kd8:24": Path("/kd8/21.md"),
  }


def test_pts_cs_paths_does_not_claim_parent_toc_with_untagged_earlier_sibling():
  # If a parent TOC's first child has no pts-cs tag, the later section must not claim the TOC.
  toc = Note((10,), "Parent", heading_key="pli-tv-kd99:9.1.0", path=Path("/kd99/10.md"))
  c1 = Note((10, 1), "Untagged", keys=["pli-tv-kd99:9.1.1"], parent=toc, path=Path("/kd99/10.1.md"))
  c2 = Note((10, 2), "Part 1", keys=["pli-tv-kd99:10.1.1"], parent=toc, path=Path("/kd99/10.2.md"))
  c3 = Note((10, 3), "Part 2", keys=["pli-tv-kd99:10.2.1"], parent=toc, path=Path("/kd99/10.3.md"))
  toc.children = [c1, c2, c3]

  text = _make_text([
    ("pli-tv-kd99:9.1.0", ""),
    ("pli-tv-kd99:9.1.1", ""),
    ("pli-tv-kd99:10.1.1", "pts-cs10.1"),
    ("pli-tv-kd99:10.2.1", "pts-cs10.2"),
  ])
  assert pts_cs_paths("pli-tv-kd99", text, [toc]) == {
    "pts-cs-kd99:10.1": Path("/kd99/10.2.md"),
    "pts-cs-kd99:10.2": Path("/kd99/10.3.md"),
    "pts-cs-kd99:10": Path("/kd99/10.2.md"),
  }


def test_pts_cs_paths_patches_upstream_missing_kd18_and_kd20_markers():
  toc18 = Note((10,), "Restrooms", heading_key="pli-tv-kd18:9.1.0", path=Path("/kd18/10.md"))
  c18_1 = Note((10, 1), "Washing", keys=["pli-tv-kd18:9.1.1"], parent=toc18, path=Path("/kd18/10.1.md"))
  c18_2 = Note((10, 2), "Order", keys=["pli-tv-kd18:10.1.1"], parent=toc18, path=Path("/kd18/10.2.md"))
  toc18.children = [c18_1, c18_2]
  text18 = _make_text([
    ("pli-tv-kd18:9.1.1", "ms4V_1704"),
    ("pli-tv-kd18:10.1.1", "pts-cs10.1"),
  ])
  assert pts_cs_paths("pli-tv-kd18", text18, [toc18]) == {
    "pts-cs-kd18:9.1": Path("/kd18/10.1.md"),
    "pts-cs-kd18:9": Path("/kd18/10.1.md"),
    "pts-cs-kd18:10.1": Path("/kd18/10.2.md"),
    "pts-cs-kd18:10": Path("/kd18/10.2.md"),
  }

  toc20 = Note((3, 14), "Ordination", heading_key="pli-tv-kd20:17.1.0", path=Path("/kd20/3.14.md"))
  c20_1 = Note((3, 14, 1), "Obstacles", keys=["pli-tv-kd20:17.1.1"], parent=toc20, path=Path("/kd20/3.14.1.md"))
  c20_2 = Note((3, 14, 2), "Procedure", keys=["pli-tv-kd20:17.2.1"], parent=toc20, path=Path("/kd20/3.14.2.md"))
  toc20.children = [c20_1, c20_2]
  text20 = _make_text([
    ("pli-tv-kd20:17.1.1", "ms4V_2061"),
    ("pli-tv-kd20:17.2.1", "pts-cs17.2"),
  ])
  assert pts_cs_paths("pli-tv-kd20", text20, [toc20]) == {
    "pts-cs-kd20:17.1": Path("/kd20/3.14.1.md"),
    "pts-cs-kd20:17.2": Path("/kd20/3.14.2.md"),
    "pts-cs-kd20:17": Path("/kd20/3.14.md"),
  }


def test_pts_cs_paths_multi_note_section_without_dedicated_parent_uses_first_note():
  n1 = Note((1,), "First", keys=["pli-tv-kd2:15.1.1"], path=Path("/kd2/1.md"))
  n2 = Note((2,), "Second", keys=["pli-tv-kd2:15.2.1"], path=Path("/kd2/2.md"))
  text = _make_text([
    ("pli-tv-kd2:15.1.1", "pts-cs15.1"),
    ("pli-tv-kd2:15.2.1", "pts-cs15.2"),
  ])
  assert pts_cs_paths("pli-tv-kd2", text, [n1, n2]) == {
    "pts-cs-kd2:15.1": Path("/kd2/1.md"),
    "pts-cs-kd2:15.2": Path("/kd2/2.md"),
    "pts-cs-kd2:15": Path("/kd2/1.md"),
  }


def test_pts_cs_paths_keeps_first_occurrence_on_duplicate_markers():
  n1 = Note((1,), "First", keys=["pli-tv-kd1:1.1.1"], path=Path("/kd1/1.md"))
  n2 = Note((2,), "Second", keys=["pli-tv-kd1:1.2.1"], path=Path("/kd1/2.md"))
  text = _make_text([
    ("pli-tv-kd1:1.1.1", "pts-cs1.1"),
    ("pli-tv-kd1:1.2.1", "pts-cs1.1, pts-cs1.2"),
  ])
  assert pts_cs_paths("pli-tv-kd1", text, [n1, n2]) == {
    "pts-cs-kd1:1.1": Path("/kd1/1.md"),
    "pts-cs-kd1:1.2": Path("/kd1/2.md"),
    "pts-cs-kd1:1": Path("/kd1/1.md"),
  }


def test_pts_vp_pli_numbers_extracts_and_expands_ranges():
  ref = "ms3V_954, pts-cs1.5, pts-vp-en4.208, pts-vp-pli1.158, vri89.210"
  assert pts_references(ref, "pts-vp-pli") == ["1.158"]
  assert pts_references("pts-vp-pli1.334-336", "pts-vp-pli") == ["1.334", "1.335", "1.336"]
  assert pts_references("pts-cs-extra1.1, pts-cs1.2", "pts-cs") == ["1.2"]


def test_pts_vp_pli_paths_maps_pages_and_resolves_headings_to_leaf():
  toc = Note((1,), "Parent", heading_key="pli-tv-kd1:1.1.0", path=Path("/kd1/1.md"))
  c1 = Note((1, 1), "First", keys=["pli-tv-kd1:1.1.1"], parent=toc, path=Path("/kd1/1.1.md"))
  c2 = Note((1, 2), "Second", keys=["pli-tv-kd1:1.2.1"], parent=toc, path=Path("/kd1/1.2.md"))
  toc.children = [c1, c2]

  text = _make_text([
    ("pli-tv-kd1:1.1.0", "pts-vp-pli1.1"),
    ("pli-tv-kd1:1.1.1", "pts-vp-pli1.2-3"),
    ("pli-tv-kd1:1.2.1", "pts-vp-pli1.3, pts-vp-pli1.4"),
  ])
  assert pts_vp_pli_paths(text, [toc]) == {
    "pts-vp-pli:1.1": Path("/kd1/1.1.md"),
    "pts-vp-pli:1.2": Path("/kd1/1.1.md"),
    "pts-vp-pli:1.3": Path("/kd1/1.1.md"),
    "pts-vp-pli:1.4": Path("/kd1/1.2.md"),
  }


def test_pts_vp_pli_falls_forward_within_same_page_only():
  # Page 3.10 is wholly unrendered (next marker 3.11 arrives before any rendered segment).
  # Page 3.11 starts on an unrendered segment (4.6) but continues into rendered 5.0.2.
  # Page 3.34 starts after the last rendered segment and has no rendered segments.
  keys = ["r:3.4.14", "r:4.6", "r:5.0.1", "r:5.0.2", "r:9.7.38"]
  refs = {
    "r:3.4.14": "pts-vp-pli3.10",
    "r:4.6": "pts-vp-pli3.11",
    "r:9.7.38": "pts-vp-pli3.34",
  }
  rendered = {"r:5.0.2": Path("/vb/origin.md")}
  assert pts_vp_pli_paths_for_segments(keys, refs, rendered.get) == {
    "pts-vp-pli:3.11": Path("/vb/origin.md"),
  }


def test_pts_paths_combines_pts_cs_and_pts_vp_pli():
  n = Note((1,), "Only", keys=["pli-tv-kd1:1.1.1"], path=Path("/kd1/1.md"))
  text = _make_text([("pli-tv-kd1:1.1.1", "pts-cs1.1, pts-vp-pli1.1")])
  assert pts_paths("pli-tv-kd1", text, [n]) == {
    "pts-cs-kd1:1.1": Path("/kd1/1.md"),
    "pts-cs-kd1:1": Path("/kd1/1.md"),
    "pts-vp-pli:1.1": Path("/kd1/1.md"),
  }


def test_register_plain_if_absent_preserves_existing_and_handles_non_numeric_ids():
  store = IDRangePathStore()
  first = Path("/a.md")
  second = Path("/b.md")
  register_plain_if_absent(store, {"pts-vp-pli:1.1": first, "pts-vp-pli:1.12a": first})
  register_plain_if_absent(store, {"pts-vp-pli:1.1": second, "pts-vp-pli:1.2": second})
  assert store.get("pts-vp-pli:1.1") == first
  assert store.get("pts-vp-pli:1.12a") == first
  assert store.get("pts-vp-pli:1.2") == second
