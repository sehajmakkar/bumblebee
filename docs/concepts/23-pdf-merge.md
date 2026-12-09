# 23 · What a PDF is, and how merging works
*Taught: Day 8 · Used in: `src/bumblebee/agent/tools.py` (`merge_pdfs`)*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
A PDF is not a stream of text like a `.txt` file. It's a small **database of numbered objects** (pages, fonts, images, content streams) with an index at the end that says where each object starts. "Merging" two PDFs means building a new document whose page list points at copies of the pages from both, plus every font and image those pages use.

Doing that by hand is easy to get wrong (shared fonts, object numbers that clash), so we let a library do it. macOS ships one: **PDFKit**, the same engine Preview uses, reachable from Python through pyobjc (`from Quartz import PDFDocument`). No new dependency, no subprocess.

## Under the hood
```mermaid
flowchart LR
    subgraph a.pdf
      a1[page 1] --- a2[page 2]
    end
    subgraph b.pdf
      b1[page 1]
    end
    a1 --> m1
    a2 --> m2
    b1 --> m3
    subgraph merged.pdf
      m1[page 1] --- m2[page 2] --- m3[page 3]
    end
```
- **Structure:** header `%PDF-1.7` → objects (`12 0 obj << /Type /Page /Contents 13 0 R … >> endobj`) → **xref table** (byte offset of every object) → trailer (where the root `/Catalog` is). The catalog points at the **page tree**; the order of that tree is the page order.
- **Merge with PDFKit:** open the first file as a `PDFDocument`, then for each other file `insertPage:atIndex:` each of its pages at the end, then `writeToFile:`. PDFKit copies each page's resources and writes a fresh xref table.
- **Encrypted PDFs** can't be read without the password: we refuse them (and never ask for a password: safety rule).

## Numbers to remember
- In-process PDFKit: a few ms per page for normal documents; the cost is reading and writing the bytes.
- The output is about the sum of the inputs (shared fonts aren't deduplicated across files).

## In Bumblebee
- Task 2: select or point at 2+ PDFs in Finder, say "इन दोनों को merge करो", get `merged.pdf` next to the first one. D-037.
- **Reversible, no confirmation:** the originals are never touched, and the output never overwrites anything (`merged 2.pdf`, `merged 3.pdf`, … if the name is taken). The worst case is an extra file you can delete.
- **Only files you chose:** it uses the same `files_arg` gate as trash (C-029): the Finder selection or what you point at, never a path the model makes up.
- **Order:** by file name, natural order ("2.pdf" before "10.pdf"), and the done line says the order so you can hear it.

## Code pointers
- `src/bumblebee/agent/tools.py`: `merge_pdfs`, `_free_name`.
- `tests/test_merge_pdfs.py`: builds real PDFs, merges, counts pages.

## Interview questions
**Q:** Why isn't merging PDFs just concatenating the files?
**A:** Each PDF has its own object numbers and an xref table of byte offsets at the end. Concatenating gives two trailers and clashing object numbers. A merge has to rebuild the page tree and the xref table.

**Q:** Why no confirmation for a file operation?
**A:** It only adds a new file and never overwrites; the originals are untouched. Risk classes are about whether it can be undone, not whether it touches files.

## Gotchas
- Finder's selection order is not the order you clicked: sort explicitly and say the order back.
- A non-PDF in the selection is skipped, not an error; fewer than 2 PDFs is an error.
