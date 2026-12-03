# external/: open corpora, referenced and not copied

Other projects publish excellent test files for the formats Nodalia's apps read. Rule 3 of this
repository says never to copy a corpus out of another organisation's repository, so nothing in
`external/` is a copy. `SOURCES.toml` pins each source: its repository, the commit, the folders
the apps use, its licence, the apps that use it and the SHA-256 digest of those folders.
`tools/fetch-external.py` clones the folders (sparse, no history) into a directory you name and
fails when the digest does not match, so a moved branch or a changed file is caught.

```sh
tools/fetch-external.py --list
tools/fetch-external.py /tmp/corpora matroska mail      # or `all` (several GB)
tools/fetch-external.py /tmp/corpora resvg --digest-only  # check a folder already there
```

Downloaded files are untrusted data. Keep the destination away from anything you run, open the
files with the app under test, and never run code that came with them. Each source keeps its own
licence; `kicad` is for local checks only and is never redistributed.

## Results

The first pass was made on 2026-12-03 against the commits in `SOURCES.toml`, with each app built
from its default branch. "Fixed" links the pull request; "open" is recorded in the app's own gap list.

| Source | App | Outcome |
|---|---|---|
| `resvg` (SVG) | Pluma | Nine files made the importer recurse or hang (loops through clip paths, masks, filters, gradient chains and patterns that `usvg` 0.48 does not catch). Fixed: Pluma refuses them with an error ([pluma#70](https://github.com/getnodalia/pluma/pull/70)). Open: a visible difference from the reference PNG in image, `feImage`, filter, `feConvolveMatrix`, mask, gradient and pattern cases; three files still fail to import (negative size, zero size, not UTF-8). |
| `resvg` (SVG) | Trama | Moved to `usvg` 0.50, which fixes the loops; kept slice images and the new blend mode working ([trama#32](https://github.com/getnodalia/trama/pull/32)). |
| `resvg` (SVG) | Ánima | Open: SVG 2 `fr` and `miter-clip` are not read. |
| `resvg` (SVG) | Pliego | Nine files made `usvg` 0.47 recurse or hang (loops through clip paths, masks, filters, gradient chains and patterns). Fixed: Pliego refuses them before `usvg` runs ([pliego#54](https://github.com/getnodalia/pliego/pull/54), released in 0.3.2). Open: a huge `feMorphology` radius hangs; two `usvg`/`resvg` panics (`feComposite` arithmetic over a huge region, kerning of Arabic script); loops that exist only through `<style>` rules are not caught by the guard. |
| `resvg` (SVG) | Lámina | Not tested yet. Lámina uses `usvg` 0.48, so it probably shares the loops until `nodalia-svg` moves its pin. |
| `kicad` (boards) | Circuito | Fixed: negative widths, multi-line text and blind vias ([circuito#18](https://github.com/getnodalia/circuito/pull/18)). Open: buses, bottom-side footprints, footprint arcs, `gr_curve`, zone fills and custom pads are not imported; two boards over 64 MiB are refused on purpose. |
| `ngspice` (netlists) | Circuito | Run; the failures that remain are unsupported directives (`.include`, `.param` forms, `.subckt` parameters). Open. |
| `lottie` | Pulso | Run; see the app's gap list. |
| `calamine`, `poi` (spreadsheets) | Celdas | Of 441 files checked, 420 open. Open: XLSB with `iTabID` 0, some `TEXT` elapsed-time and General-precision cases, the error values `#BLOCKED!`, `#BUSY!` and `#PYTHON!`, and tables over the cell limit. |
| `poi`, `python-docx` | Letra | Run; see the app's gap list. |
| `poi`, `python-pptx` | Lámina | Open: animations lose fidelity on a PPTX round trip. |
| `pdfjs` | Papel | 1,088 of 1,105 files open; 17 are refused (9 unreadable, 8 password protected, as expected). Open: a few outlier pages differ from pdfium, and some rare colour spaces, JBIG2 and JPX streams. |
| `cpython` (encodings) | Código | Open: files in legacy encodings are refused (17 of 751), and the README overstates how encodings are kept. UTF-8 files round trip. |
| `mail` | Buzón | The message reader was exercised on a headless harness; the GTK interface could not be built here and was not checked. |
| `matroska`, `mp4parse` | Toma | No crash or hang on 117 files. All 8 Matroska files probe; 3 are not decoded (two use Microsoft MPEG-4 v2, one Theora), with a clear error. MP4 files with video decode. Refused: AVIF stills, init-only segments, and two damaged files (`zero_empty_stsc.mp4`, `test_case_1185230.mp4`), all with errors. Open: Theora, and AVIF stills. |
| `assimp` (OBJ, STL) | Vortia | 32 files, no crashes. Refused with a clear message: UTF-16 OBJ (`box_UTF16BE.obj`), a number written `3.1+e2`, and OBJ files with only points or lines. The rest read, and `vortia repair` reports the open or over-shared edges of the ones that are not watertight. IFC files are not read by any app yet. |
| STEP | Torno, Vortia | No STEP files in `assimp` at this commit; a STEP source is still to be found. |

Not covered: pictures of each app in light and dark themes. The checks above run the apps'
importers and renderers headless, which shows whether a file opens and how it renders, not how the
window looks.
