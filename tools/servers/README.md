# Test servers

Real feed servers with made-up content, so the apps' service clients can be tested without touching anyone's account.

```sh
cd tools
uv run mb servers up      # start from scratch and fill; needs Docker
uv run mb servers check   # read each server through its API and compare
uv run mb servers down    # stop and delete everything
```

| Server | Address | API |
|---|---|---|
| Made-up news sites | http://localhost:8480 | feeds under `/feeds/`, articles under `/articles/` |
| FreshRSS | http://localhost:8481 | Google Reader: `/api/greader.php` |
| Miniflux | http://localhost:8482 | its own: `/v1/` |

- **Sign-in** for each: user `test`, password `test-password`. The ports are open to this computer only.
- **Content** is written in `src/mbtools/site.py`: four feeds in English and Spanish, as RSS and Atom, with excerpts and full text. One article appears in two feeds, through different links.
- **`up` always starts again from nothing,** so a test can change anything. Dates in the content are fixed.
- **Article links** start with `http://site.test`, a name that works only between the servers. From this computer, use http://localhost:8480 instead.
- **Versions** are pinned in `compose.yaml`; Renovate proposes updates.
