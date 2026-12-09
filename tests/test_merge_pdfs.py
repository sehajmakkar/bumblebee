import asyncio
from pathlib import Path

import pytest
from Foundation import NSURL
from Quartz import (
    CGPDFContextBeginPage,
    CGPDFContextClose,
    CGPDFContextCreateWithURL,
    CGPDFContextEndPage,
    CGRectMake,
    PDFDocument,
)

from bumblebee.agent.tools import _merge_done, merge_pdfs, pdf_order


def make_pdf(path: Path, pages: int) -> Path:
    ctx = CGPDFContextCreateWithURL(
        NSURL.fileURLWithPath_(str(path)), CGRectMake(0, 0, 200, 200), None
    )
    for _ in range(pages):
        CGPDFContextBeginPage(ctx, None)
        CGPDFContextEndPage(ctx)
    CGPDFContextClose(ctx)
    return path


def pages(path: Path) -> int:
    return PDFDocument.alloc().initWithURL_(NSURL.fileURLWithPath_(str(path))).pageCount()


def test_merge_two_keeps_originals_and_counts_pages(tmp_path):
    a, b = make_pdf(tmp_path / "b.pdf", 1), make_pdf(tmp_path / "a.pdf", 2)
    before = a.read_bytes(), b.read_bytes()
    r = asyncio.run(merge_pdfs({"paths": [str(a), str(b)]}))
    assert "(a.pdf, b.pdf)" in r and "'merged.pdf'" in r
    assert pages(tmp_path / "merged.pdf") == 3
    assert (a.read_bytes(), b.read_bytes()) == before


def test_never_overwrites(tmp_path):
    a, b = make_pdf(tmp_path / "a.pdf", 1), make_pdf(tmp_path / "b.pdf", 1)
    (tmp_path / "merged.pdf").write_bytes(b"keep me")
    r = asyncio.run(merge_pdfs({"paths": [str(a), str(b)]}))
    assert "'merged 2.pdf'" in r
    assert (tmp_path / "merged.pdf").read_bytes() == b"keep me"


def test_needs_two_pdfs_and_skips_others(tmp_path):
    a = make_pdf(tmp_path / "a.pdf", 1)
    (tmp_path / "notes.txt").write_text("x")
    with pytest.raises(RuntimeError, match="at least 2 PDFs"):
        asyncio.run(merge_pdfs({"paths": [str(a), str(tmp_path / "notes.txt")]}))


def test_natural_order_and_done_line():
    order = pdf_order(["/x/10.pdf", "/x/2.pdf", "/x/img.png", "/x/1.PDF"])
    assert [p.name for p in order] == ["1.PDF", "2.pdf", "10.pdf"]
    line = _merge_done({"paths": ["/x/b.pdf", "/x/a.pdf"]}, "… into 'merged.pdf', 3 pages")
    assert line == "'a', फिर 'b' जोड़ के 'merged' बना दी, उसी folder में।"
