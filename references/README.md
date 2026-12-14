# Reference material

The course textbook is **not** vendored. It is a large scanned PDF, so copying it into the
repository would slow every clone and make the repository mostly book.

Citation:

> Mohammed J. Zaki and Wagner Meira, Jr. *Data Mining and Machine Learning: Fundamental
> Concepts and Algorithms*, 2nd edition. Cambridge University Press, March 2020.
> ISBN 978-1108473989.

The committed vault notes cite the book by chapter, section, equation, and page. They never
depend on a path being present.

## Local copy

If this checkout has `references/LOCAL_PATHS.md`, that file records where the book lives on
this machine. It is gitignored and is not part of the published repository. To create one
from scratch, copy `LOCAL_PATHS.example.md` to `LOCAL_PATHS.md` and edit the path.

Forkers without a local copy can read the same second edition online at
<https://dataminingbook.info/book_html/>, or use their own copy of the book. Most pages of
the scanned PDF are images, so `pdftotext` extracts little; read online and cite the
printed location.

The project's math lives in the vaults, not in this folder:

- `doc/04 Textbook.md` -- the full table of contents and technique map.
- `ml/implementations/<name>/doc/01 Math.md` -- the math for one method, with citations.

If a technique is not covered by the book, stop and ask before using another source.
