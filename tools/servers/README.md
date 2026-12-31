# Test servers

Real feed and read-later servers with made-up content, so the apps' service clients can be tested without touching anyone's account.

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
| Readeck | http://localhost:8483 | its own: `/api/` |
| Wallabag | http://localhost:8484 | its own: `/api/` |
| Karakeep | http://localhost:8485 | its own: `/api/v1/` |

- **Sign-in** for each: user `test`, password `test-password`. Karakeep asks for an email: `test@example.com`. The ports are open to this computer only.
- **API access:** Wallabag's client ID is `1_test`, its secret `test-secret`. Readeck and Karakeep make a new token on every `up`; both are written to `tools/.cache/servers/tokens.json`.
- **Content** is written in `src/mbtools/site.py`: four feeds in English and Spanish, as RSS and Atom, with excerpts and full text. One article appears in two feeds, through different links. The read-later servers each hold three of the articles: one long, one short and one in Spanish.
- **Wallabag** never fetches from private addresses, so `up` sends it the title and text along with the link. The other two fetch the pages themselves.
- **`up` always starts again from nothing,** so a test can change anything. Dates in the content are fixed.
- **Article links** start with `http://site.test`, a name that works only between the servers. From this computer, use http://localhost:8480 instead.
- **Versions** are pinned in `compose.yaml`; Renovate proposes updates.
