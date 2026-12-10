# The Vinaya of the Pāli Canon Markdown Notes Generator

This repository contains code for pulling the Pāli Vinaya data from the
SuttaCentral API and generating a folder of interlinked markdown notes.

This folder is a Vinaya Notes Module (VNM) meant to work with the
[Bhante Suddhaso notes module](https://github.com/obu-labs/suddhaso-vinaya-notes/)
and the
[Ajahn Brahmali notes module](https://github.com/obu-labs/brahmali-vinaya-notes/).
For more information about the project, see
[The Vinaya Notebook homepage](https://labs.buddhistuniversity.net/vinaya).

To run the generator:
```sh
pip install -r requirements.txt
sh downloaddeps.sh
python3 generate.py "Canon (Pali)"
```

The generated notes will be found in the `Canon (Pali)` folder
or whatever folder you set as the argument to the script.

## Code

- `generate.py` runs everything.
- `suttacentral.py` fetches SuttaCentral data and renders the Pātimokkha rules and their Vibhaṅga.
- `khandhakas/` renders the Khandhakas. Its docstring walks through the steps.
- `utils/` has the helpers shared by both (`bilara`, `links`, `markdown`).
- `data/` holds static metadata, manual overrides (`rulenames.json`, `khandhaka_splits.json`, `khandhaka_titles.json`), and the generated ID-to-path index (`scidmap.json`).

## `data/scidmap.json`

`generate.py` writes `data/scidmap.json` so other Vinaya Notes Modules (such as `bmc-notes` or commentary modules) can link directly to notes in `Canon (Pali)/` using `vnmutils.idrangepathstore.IDRangePathStore`:

```python
from pathlib import Path
from vnmutils.idrangepathstore import IDRangePathStore

store = IDRangePathStore()
store.load_data_from_json(Path("data/scidmap.json").read_text(encoding="utf-8"), vault_root)
path = store.get("pts-cs-kd8:24.1")
```

Paths are stored relative to the vault root (parent of `Canon (Pali)/`). The JSON has two top-level maps — `ranges` (sorted `[lower_seg, upper_seg, path]` ranges per document ID) and `plain` (exact-string lookups) — and indexes three kinds of IDs:

1. **SuttaCentral IDs (`pli-tv-*`)** — Native SuttaCentral document, rule, and segment IDs across the Pātimokkha, Vibhaṅga, and Khandhakas.
   - Segment ranges live in `ranges` (e.g. `store.get("pli-tv-bu-vb-pj1:5.1.1")`, `store.get("pli-tv-kd8:24.1.3")`).
   - Document, rule, category, and TOC-heading IDs live in `plain` (e.g. `pli-tv-bu-pm-pj1`, `pli-tv-kd8`, `pli-tv-kd8:24.1.0`).
2. **PTS Khandhaka chapter-section IDs (`pts-cs-kd<n>:<section>[.<subsection>]`)** — Stored in `plain` from SuttaCentral's `pts-cs` reference markers across all 22 Khandhakas, where `kd1`–`kd10` correspond to Mahāvagga (`Mv.I`–`X`) and `kd11`–`kd22` correspond to Cullavagga (`Cv.I`–`XII`, i.e., `Cv.n` = `kd{10 + n}`).
   - Subsection keys (e.g. `pts-cs-kd8:24.1`, `pts-cs-kd1:50.1`) always point to the content note where that subsection begins (not a multi-section parent TOC). Hyphenated SC markers like `pts-cs20.4-5` are expanded into individual keys (`pts-cs-kd1:20.4`, `pts-cs-kd1:20.5`).
   - Section-level keys without a subsection (e.g. `pts-cs-kd8:24`, `pts-cs-kd1:50`) point to a parent TOC note when it exclusively owns that PTS section, and otherwise to the first content note of the section. These also work as a fallback when SuttaCentral omits a subsection marker (e.g. `pts-cs-kd4:13` for `Mv.IV.13.2+`, `pts-cs-kd1:61` for `Mv.I.61.2`).
3. **PTS Pāli volume-page IDs (`pts-vp-pli:<vol>.<page>`)** — Stored in `plain` from SuttaCentral's `pts-vp-pli` markers across both the Khandhakas and Vibhaṅga, pointing to the first rendered note on each PTS *Vinaya Piṭaka* page (falling forward within the same page if the page-start marker lands on an unrendered header segment):
   - Vol. `1` (`pts-vp-pli:1.1`–`1.360`): Mahāvagga (`kd1`–`kd10`)
   - Vol. `2` (`pts-vp-pli:2.1`–`2.308`): Cullavagga (`kd11`–`kd22`)
   - Vol. `3` (`pts-vp-pli:3.11`–`3.266`): Bhikkhu Vibhaṅga I (Pārājika–Nissaggiya Pācittiya)
   - Vol. `4` (`pts-vp-pli:4.1`–`4.351`): Bhikkhu Vibhaṅga II & Bhikkhunī Vibhaṅga (Pācittiya–Adhikaraṇasamatha)
   - Pages wholly inside unrendered Vibhaṅga sections (such as the Verañja intro and *Vinītavatthu* case studies) are omitted.

The `khandhakas` and `utils` packages have unit tests, which need neither the
network nor the files from `downloaddeps.sh`:
```sh
pip install pytest
pytest
```
