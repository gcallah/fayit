# Site content

`pages/<title>.md` holds the Markdown text of a page; `make seed` loads
every file into the journal's text store under that title. The titles the
site shows, and their URLs, are listed in `PAGES` in `server/site.py`:

| File               | URL            |
|--------------------|----------------|
| `home.md`          | `/`            |
| `about.md`         | `/about`       |
| `submissions.md`   | `/submissions` |

The masthead page lists the people in the journal's people store who hold
masthead roles (Editor, Editorial Board, ...).
