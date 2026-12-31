# Morning Brief app: plan

Native iOS, iPadOS, macOS and Android apps built from [morning-brief](https://github.com/TheurgicDuke771/morning-brief). The Python version makes a newspaper-style PDF from FreshRSS and Readeck on a server. The app builds the same kind of daily issue on the device: it gathers stories from your feeds and read-later service, removes duplicates, and picks a short, finite issue using rules or a small on-device embedding model.

## Decisions so far

| Topic | Decision |
|---|---|
| Delivery time | No fixed time. The issue is built when the app is opened. |
| LLM | None. No generated summaries. Every word shown comes from the source. |
| Picking | The user chooses **Rules** (no model) or **Smart** (on-device embeddings), and in Smart mode which model. |
| Setup | Three screens: connect feeds, topics and languages, Rules or Smart. Everything else has a default, offered later through setup cards in the issue and in Settings. |
| Learning from feedback | In v1.1, in both picker modes: like/dislike as an opt-in, off by default. v1 has no ratings and no learning. |
| Write back to services | Yes, where the service allows it: mark stories read in the feed service, archive finished saved articles in the read-later service. |
| Repeats | A story is never repeated on a later day, unless it has moved on, in which case it comes back marked "Update". |
| Retention | User choice: keep the last 7, 30 or 90 days, or forever. |
| Credentials | Keychain on Apple devices, Android Keystore on Android. |
| PDF export | Kept as an export option, saved to Downloads by default (see platform notes). |
| Languages | A main language plus an optional second language. Second-language stories are mixed into the issue with a small language tag, not put in a section of their own. |
| Sync between devices | After v1. |
| Home-screen widget (top 3 headlines) | After v1. |
| "On the nightstand" books box (Kavita) | Dropped for now. Can come back after v1. |
| Platform design style | Native chrome on each platform: Liquid Glass on iOS and macOS (required when building with Xcode 27), Material 3 Expressive on Android. The content keeps the paper's own look on every platform: masthead, headline and body fonts, paper and ink colours. Material You dynamic colour is off. |
| Article font | **Paper** (default) or **System**. See "Article font". |
| Model runtime | ONNX Runtime on all three platforms. Every model on the lists ships as ONNX (int8 or int4). |
| Edition boundary | A new day's issue starts at 4:00 local time, changeable in settings. |
| Custom models | Only the curated list. No free-form Hugging Face model ID in v1. |
| Code structure | Two fully native apps: Swift and SwiftUI for iOS, iPadOS and macOS, Kotlin and Jetpack Compose for Android. No shared runtime code. The shared test cases in `spec/fixtures/` are the spec both apps must pass (see "Repo layout and the shared spec"). |
| Licence and repo | Public repo, MIT licence (same as morning-brief). Dependencies and models must be permissively licensed; CI blocks GPL, AGPL, LGPL and unknown licences (see ENGINEERING.md). |
| Distribution | Release files on GitHub, no app stores (no Apple or Google developer account): a signed APK for Android, a disk image (`.dmg`) for macOS (opened once with "Open Anyway"), and an `.ipa` for iPhone and iPad that users sideload with SideStore or AltStore. Every release has a checksum file and a build attestation. Details in ENGINEERING.md, "Releases". |
| Where the issue is built | On the device. No server component: the existing Python morning-brief already covers the self-hosted server case. |

The libraries and tools on each platform are in ENGINEERING.md, "Tech stack".

## Open decisions

None blocking. Small ones are noted where they come up.

## Repo layout and the shared spec

One repo:

```
apple/     one Xcode project with iOS and macOS targets; Swift, SwiftUI
android/   Kotlin, Jetpack Compose
tools/     Python, development only; never ships in the apps
spec/      the shared source of truth: test cases, constants, flags, data model, UI copy
```

How the two apps are kept in step (feature registry, generated files, CI, releases) is in [ENGINEERING.md](ENGINEERING.md).

Each app has its own code for everything: service clients, storage, dedup, ranking, learning, running the model, PDF export. Each stores data its platform's way (SwiftData on Apple, Room on Android), and both run models with ONNX Runtime (its Swift package on Apple, `onnxruntime-android` on Android).

**Keeping the two apps in step.** The logic exists twice, so the tests are the spec:
- Every rule has a test case in `spec/fixtures/`: feeds in, expected issue out. Both apps' CI runs every case, and a change can't merge unless both pass.
- A behaviour change starts as a new or changed test case, then both apps are updated.
- Behaviour is fully predictable: a fixed tie-break order, fixed rounding, and the 4:00 boundary tested across time zones and daylight-saving changes.
- Learning (v1.1) has test cases too: a sequence of ratings in, expected weights out, within a small tolerance.
- Data the apps share is a file, never code: model description files, cut-offs, topic vectors.

**What `tools/` covers:**
1. **Preparing the models.** Convert each model to ONNX, shrink it (int8, or int4 for EmbeddingGemma 2), check it still matches the original, write its description file, upload it to the download host, and produce the credits for About & privacy.
2. **Tuning "same story" matching.** Build labelled story pairs from real feeds (same story, related, unrelated, English–Español), then set each model's cut-offs. The same run confirms bge-small-en-v1.5 beats all-MiniLM-L6-v2 before it becomes Light.
3. **Topic and ad vectors.** One reference vector per topic for each model, and reference vectors for ads and for news, shipped with the model.
4. **Test cases.** Run the original `daily.py`'s rules on made-up feeds and record its picks for the Rules picker. Real feeds stay out of the repo, because they show what someone reads. Add cases for link cleanup, near-duplicates, "no repeats except Update", issue length and per-topic limits, plus reference model outputs so each app's ONNX setup can be checked.
5. **Offline replay.** Replay a month of saved feeds to tune the weights (source weight, how fast older stories lose priority, variety, surprise picks). For v1.1, add simulated ratings and check that learning settles.
6. **Test servers.** A Docker setup with FreshRSS, Miniflux, Readeck, Wallabag and Karakeep filled with sample data, so the apps can be tested against real APIs without touching real accounts.

The original Python app is not run on the device. A Python engine on the device was ruled out: ONNX Runtime has no Python package for iOS or Android, and each app would carry about 20 MB of Python runtime.

## v1 scope

### Sources

| Kind | v1 |
|---|---|
| Feed services | FreshRSS, Miniflux and Inoreader (Google Reader API), Miniflux's own API, Feedbin |
| Local feeds | RSS, Atom and JSON Feed URLs, OPML import and export |
| Read-later | Readeck (OAuth device flow or PKCE; API token on servers older than 0.21), Wallabag (OAuth2), Karakeep (API key), Instapaper (API v2, OAuth 2), Raindrop.io (OAuth 2) |
| Weather | Open-Meteo, coordinates only, no key |

Notes:
- Instapaper approves third-party apps by hand. Until it does, only the app owner's account can log in, so send the review request early.
- Pocket and Omnivore have shut down.
- **Link posts.** Feeds of social posts already work through the feed service: Mastodon accounts and hashtags have RSS, Bluesky profiles have RSS, and FreshRSS can follow subreddits. When a feed item is a short post whose main content is a link to an article, the story is the linked article, and the post counts as one more source for it, the same as a second feed carrying the story. Short posts with no link are kept only if the feed is marked "Show posts".

Writing back to services:
- **Feed service:** stories read in the app are marked read (Google Reader API `edit-tag`, Miniflux and Feedbin entry status). Optional, on by default.
- **Read-later:** a saved article that has been read in full in the app is archived. Optional, on by default. A cut article (its opening only, with a link to the rest) is not archived. This matches today's `--publish`.
- Local-only feeds have nothing to write back.

### Issue lifecycle

1. **Background:** fetch new articles when the OS allows it (BGAppRefreshTask or BGProcessingTask on Apple, WorkManager on Android). In Smart mode, also compute embeddings then. The app must never depend on a background run happening.
2. **On open:** if there is no issue for the current edition day, build one. If the stored articles are stale, fetch first, showing a short progress bar, with the previous issue visible in the meantime.
3. **Snapshot:** a built issue is frozen and does not reshuffle while it's being read.
4. **New edition:** a button builds another issue, using only stories that have not appeared yet.
5. **Offline:** while the issue is built, download the full text and images of the chosen articles.

### Issue structure

Each section maps to a setting from the Python version:

| Section | From `settings.py` / `daily.py` |
|---|---|
| Masthead: date, issue number, weather, reading time | front page |
| Top stories: a lead plus N | `pick_top`, `TOP_STORIES`, `TOP_WEIGHT`, `TOP_CATEGORIES` |
| One section per chosen topic | `TOP_CATEGORIES` |
| Tech in brief (headlines) | `tech_brief`, `BRIEF_FEEDS` |
| From your read-later list | `pick_full` (saved articles first, oldest first) |
| Long reads | `pick_full`, `READ_MINUTES`, `FULL_ARTICLES`, `LONG_WORDS`, `OPENING_WORDS`, `MAX_WORDS` |
| "You're all caught up", Export PDF, New edition | (new) |

The Python version's separate second-language section (`REGIONAL_*`) is gone. Its rules could only compare stories within one language, and it printed the section in its own font. In the app, second-language stories are ranked with everything else and appear in whichever section fits, marked with a language tag (for example "ES").

### Processing pipeline

1. **Ingest** from each source and normalise to one article record: id, source, feed category, link, title, author, published time, HTML, text and lead image.
   - FreshRSS's API replaces `&`, `<` and `>` in titles with the look-alikes `＆`, `＜` and `＞`. The FreshRSS client changes them back, so the same title matches across services.
2. **Full text.** Use the first of these that exists:
   - a read-later copy of the article;
   - the feed's full content;
   - the article page, with only the article kept (Readability.js in a hidden web view, on both platforms).
3. **Dedup, cheapest first:**
   - L0, same link: compare links after stripping tracking parameters (`utm_*`, `fbclid`, `gclid` …), AMP versions and trailing slashes; also compare GUIDs.
   - L1, near-identical text: MinHash or SimHash on the normalised title and opening, to catch wire copies.
   - L2, same story (Smart mode only): cosine similarity of embeddings within a ~36-hour window, using the cut-off set for each model. In Rules mode, the overlap of proper names and rare words from `daily.py` does this job.
   - **Across languages:** the Multilingual model places the same story in English and in the second language close together, so they form one group. Cross-language pairs score lower than same-language pairs, so each model description file has its own cross-language cut-off, set by testing. In Rules mode and with the English-only Light model, stories are not matched across languages, and the same story can appear twice.
   - **Which version is shown:** the user's setting decides: the main-language version (default), the second-language version, or whichever source ranks higher. The other versions are listed under "+ sources".
   - The result is a story group: one chosen article plus the other sources, in any language. The group's size is the "how many feeds cover this" signal.
4. **Topic labels.**
   - Smart mode: compare the embedding with a short description of each topic.
   - Rules mode: the feed's category plus keyword lists.
   - Opinion pieces: link patterns such as `/opinion/` and feed categories.
5. **Filters.** "Never show" removes the article (word, source or topic). "Show less" penalises it.
   - **Ads, in both modes:** titles with a default "Never show" word (`never_show_words`), or that read like an ad, such as "$20 off" or "Save 30%" (`ad_patterns`). One "Hide ads" switch, on by default, controls the patterns.
   - **Ads, in Smart mode as well:** compare the embedding with reference examples of ads and of news, to catch ads the rules miss. The cut-off is set per model and tested so that real news is kept: a missed ad costs less than a missing story.
   - Puzzles are not filtered by default. A user can add "Wordle" or "crossword" to "Never show".
6. **Score:**
   ```
   score = source weight
         + log(group size)
         − age penalty
         + topic preference (favourite > included)
         + "always show" boost
         + learned adjustment (v1.1, only when learning is on; capped)
   ```
7. **Select.**
   - Apply per-topic limits.
   - Pick for variety (MMR), so one story cannot fill the issue.
   - Fit long reads into the reading-time budget.
   - Reserve 1–2 exploration slots.
   - Skip stories already shown, except updates.
8. **Lay out** the sections, then **prefetch** text and images.

### Pickers and models

Two interfaces from day one in each app, so changing the picker or model is a setting, not a code change:

```
Picker    → RulesPicker | EmbeddingPicker
Embedder  → one implementation per catalogue model, all on one runtime
```

**Rules picker.** A port of `daily.py`'s rules. It is also the automatic fallback when no model is downloaded, the device is too old, or the model fails to load.

**Model catalogue (v1).** Short, and the same on every platform:

| Name in the app | Model | Languages | Download |
|---|---|---|---|
| Light | bge-small-en-v1.5, int8 | English | ~34 MB |
| Multilingual | EmbeddingGemma 2 text 270M, int4 | 100+ | ~165 MB |

bge-small-en-v1.5 is MIT. EmbeddingGemma 2 is Apache-2.0 (since its October 2026 release; the first EmbeddingGemma used the Gemma Terms of Use, so don't swap in that version). Credit every model the app offers in About & privacy. bge-small-en-v1.5 replaces all-MiniLM-L6-v2 as Light because it scores higher on retrieval for little extra size. Confirm with the same-story test set before shipping it.

**Pick your own model.** A further list for people who want a different trade-off. It is one list, sorted by size, with each model tagged English only or Multilingual, and filter chips for All, English only and Multilingual. It is not a free text box: every model on it is tested by us and ships with its own description file and cut-offs, so "same story" grouping keeps working.

| Model | Languages | Download | Licence | Why pick it |
|---|---|---|---|---|
| all-MiniLM-L6-v2 | English | ~22 MB | Apache-2.0 | Small and widely used; a bit less accurate |
| snowflake-arctic-embed-xs | English | ~23 MB | Apache-2.0 | Same size, better retrieval |
| potion-base-8M | English | ~30 MB | MIT | Static (Model2Vec) model: a lookup table, no neural network to run. Fastest by far, lower accuracy |
| multilingual-e5-small | ~100 | ~118 MB | MIT | Multilingual, lighter than EmbeddingGemma 2 |
| paraphrase-multilingual-MiniLM-L12-v2 | 50+ | ~118 MB | Apache-2.0 | Trained for matching translations of the same text |
| Qwen3-Embedding-0.6B | 100+ | ~610 MB | Apache-2.0 | Best quality; recent phones and Macs only, hidden on low-memory devices |

Each extra model costs testing time and storage on our model host, not code: they all go through the same Embedder interface. potion-base-8M is the exception and needs its own small Embedder (look up and average token vectors). The same switching costs apply and are restated on this screen. Letting users load any model by Hugging Face ID is left out of v1: the file format, tokenizer and cut-offs would all be unknown.

Each model ships with a small description file: id, dimensions, similarity cut-off for "same story", topic-match cut-off, ad cut-off, languages. Models are downloaded by the app after install, over HTTPS from the model host, and each file is checked against the checksum in the model list. They are not bundled with the app. (Background Assets and Play Asset Delivery need the app stores, so they are not used.) Matching the same story across languages needs the Multilingual model. Without it, second-language stories still appear in the issue, but they are not grouped with their English counterparts.

**Switching models.** The model screen must state these costs before the user confirms (Settings › Picker & model, and Pick your own model):
1. **Stored articles are re-read.** Vectors from different models can't be compared, so every stored article is embedded again: a few hundred articles, under a minute, once.
2. **"Same story" grouping changes a little,** because each model has its own cut-offs.

### Reading history and feedback (v1)

**Recorded on the device, in both modes:** which stories were shown, opened and finished, and which were saved to read-later. No repeats, past issues and write-back depend on this. It never changes the ranking.

**Controls that act directly, with no learning:**
- mute source and mute topic, which add a "Never show" rule;
- save to read-later;
- "Not the same story", which keeps that pair from being grouped again;
- "Why was this picked?", which explains each story's place in the issue.

Like, dislike and learning come in v1.1 (see "After v1").

### Preferences (onboarding, then Settings)

Setup is three screens. Everything on them except the feed source is prefilled, and every choice can be changed later in Settings.

1. **Connect your feeds.** Enter a server address and the app detects the service, or pick a service from a list. Sign-in is on the same screen. Or add feed URLs or import an OPML file, with no account.
2. **Topics and languages.** Common topics are already on: tap to include or leave out, or mark a favourite (★). Region and main language come from the device. "Add a second language" is optional; adding one also asks which version to show when a story is in both.
3. **Rules or Smart.** Smart is recommended. The app picks its model: Multilingual (EmbeddingGemma 2, 270M text) when a second language is set, otherwise Light (bge-small-en-v1.5). The screen shows the model's name, download size and languages, with a link to Pick your own model. Then "Build my first issue".

**The first issue doesn't wait for a model.** If Smart was chosen, the first issue is built with Rules while the model downloads. That issue stays as it is; Smart takes over from the next one.

**Everything else starts with a default.** The first issues show a few setup cards for these. Each can be dismissed, and all of them are in Settings too:

| Setting | Default | Setup card |
|---|---|---|
| Read-later service | none | "Connect your read-later service" |
| **Always show / Show less / Never show** for words, sources and topics | Never show: words that mark ads, plus horoscopes (`never_show_words`) | "Hide what you don't want" |
| Reading time | 20 minutes | "How long is your morning?" (also sets when a new issue starts) |
| When a new issue starts | 4:00 | (same card) |

### Storage and housekeeping

- Keep articles, images and past issues for **7, 30 or 90 days, or forever**. Proposed default: 30. Clean up on launch and in background tasks.
- Clean-up keeps the "already shown" mark of a removed article, so the story doesn't come back.
- Show the storage used in settings.

### Article font

A setting for the text of the issue and the reader:

| | Headlines | Body and labels |
|---|---|---|
| **Paper** (default) | Playfair Display | Source Serif 4, Libre Franklin |
| **System**, Apple | New York | San Francisco |
| **System**, Android | the device's default font, including one the user or phone maker has set | same |

- **The masthead always keeps its own font** (UnifrakturCook): it's the paper's logo.
- **Text size** follows Dynamic Type on Apple and the font size setting on Android, with either choice.
- **Missing characters:** the Paper fonts don't cover every script. Where one lacks a character, the platform's own font fills in.
- **PDF export** uses the same choice.

### PDF export

Page-size presets come from the Python version's screen list (6", 6.8", 7", 8", 10.2", 10.3", 11.8" readers) or a custom size in mm. The layout is built as HTML and printed to PDF (WKWebView `createPDF` on Apple, `PrintDocumentAdapter` / `PdfDocument` on Android).

"Downloads by default" differs by platform:
- **Android:** `MediaStore.Downloads` (Android 10+), no permission needed.
- **macOS:** `~/Downloads`. Needs the sandbox entitlement `com.apple.security.files.downloads.read-write`. That entitlement works without an Apple developer account; check it with the self-signed certificate early.
- **iOS:** there is no system-wide Downloads folder an app can write to directly. The default is the app's own folder in the Files app ("On My iPhone › Morning Brief"). The user can pick another folder once (for example iCloud Drive › Downloads), and the app remembers it. The share sheet also offers "Send to Kindle" and similar.

### Security and privacy

- Credentials only in the Keychain or the Android Keystore, never in preferences or the database.
- No analytics and no remote ranking. Network calls go only to:
  - the user's own services;
  - article sites (full text and images);
  - Open-Meteo;
  - the model download host;
  - GitHub, for the "new version available" check (Android and macOS), which the user can turn off.

### Screens

- iPhone:
  - Today, top of the issue
  - Today, further down (tech in brief with a second-language story mixed in, read-later, long read, caught up)
  - Same-story sheet: other sources, near-copies hidden, "Not the same story", "Follow this story"
  - Article reader with Save, and a menu with Mute topic, Mute source, Why was this picked?
  - Past issues
- Setup: the three screens under Preferences, then setup cards in the first issues. The model-switching costs appear in Settings › Picker & model, where a switch can happen, not during setup.
- Settings: a home list in three groups, each row showing its current value and opening its own page:
  - Your issue: Issue (reading time, when a new issue starts, article font), Topics & languages, Always / never show
  - Picking: Picker & model, then Pick your own model (one combined list, English only and Multilingual)
  - Sources & data: Connected services (sync status and the write-back switch for each service), Storage (space used, how long to keep), PDF export (folder, page size)
- Android: Today (Material 3 navigation bar and cards, same type and colours)
- macOS: Today in three columns (sidebar, story list, reader with a toolbar)
- iPad: the same app as iPhone. It shows the Mac's three columns when the window is wide and the iPhone layout when it is narrow

"Not the same story" on the same-story sheet is feedback for the dedup step: that pair is never grouped again.

## Milestones

1. **Spec and test harness.** In `tools/`: turn the picks of `pick_top`, `pick_full` and `tech_brief` on made-up feeds into test cases, and set up the Docker test servers. In each app: a test runner for `fixtures/`, wired into CI.
2. **Core, in both apps.** Sources, normalising, full text, dedup L0–L1, the Rules picker, the reading history, storage and retention. A feature is done when both apps pass its test cases.
3. **Apps.** Onboarding, Today, reader, same-story sheet, past issues, settings, write-back, PDF export. iOS and Android first, then macOS.
4. **Smart mode.** ONNX Runtime benchmark on real devices, the model catalogue and download, L2 dedup, topic labels, the model-switch flow.
5. **Hardening.** Older devices and the fallback path, offline, accessibility (Dynamic Type, TalkBack/VoiceOver, contrast), the release pipeline (signed APK, Mac download, sideload `.ipa`, checksums, attestations), the in-app update check, Instapaper app review.

## After v1

### v1.1: like, dislike and learning (opt-in)

A "Learn from my ratings" switch in Settings › Picker & model, **off by default**. While it is off, the rating buttons are hidden and nothing is learned.

**Signals, when it is on:**
- like and dislike;
- more like this and fewer like this;
- opened, read time and finished;
- saved to read-later;
- skipped (shown, scrolled past, not opened).

Each rated article keeps its title and opening, so the learning can be rebuilt after a model switch or a clean-up. Clean-up never removes ratings; only "Reset what it learned" does.

**What learns:**
- **Rules mode:** like/dislike counts per source, topic and keyword, as NewsBlur's trainer does. No model.
- **Smart mode:**
  - an interest vector: articles you liked minus articles you disliked;
  - plus a small model trained on the embedding (cut to 128 dimensions), source, topic, group size and age. It is written in plain Kotlin or Swift and trains in milliseconds.
- **Cold start:** use the plain formula, and blend in the learned score as ratings build up.

**Guardrails:**
- a cap on how much learning can move the score;
- the exploration slots from v1;
- "Why was this picked?" also names what was learned;
- "Reset what it learned" in settings.

**Switching models** gains one more cost on the model screen when learning is on: learning is rebuilt from the saved ratings, so picks may shift for a few days.

### v1.2: social sources

Native clients for networks with open APIs, in both apps:

| Network | How | Notes |
|---|---|---|
| Mastodon (and other fediverse servers) | Mastodon API: home timeline, lists, hashtags, accounts | OAuth per server; public hashtags need no login |
| Bluesky | AT Protocol public API: followed feeds, custom feeds, accounts | App password or OAuth; public feeds need no login |
| Lemmy | Lemmy API: subscribed communities | Optional login |
| Hacker News | Official Firebase API: front page, best | No login |

How social items fit the issue:
- **Link posts** follow the v1 rule: the story is the linked article, and the post adds to its source count.
- **Discussion:** a story that is widely shared, boosted or discussed ranks higher. The same-story sheet shows "Discussed on…" links to the threads. Comments are never pulled into the issue.
- **Text-only posts** from feeds marked "Show posts" go into a short "From your follows" section, quoted as written, with the author's name.
- **Filters:** never-show rules and content warnings apply. Posts marked sensitive are left out unless allowed.
- **Network allowlist:** each service is added only when the user connects it.

**Reddit is not getting a native client.** Since November 2025 new Reddit API apps need Reddit's approval, new requests closed on 31 October 2026, and the remaining public access ends in March 2027. Subreddits can still be followed through the feed service's RSS, for as long as Reddit serves it. X is left out: its API is paid.

### v1.3: sync and widget

- Sync between devices (settings, read state, and ratings where learning is on)
- Home-screen widget with the top 3 headlines

### v2: Windows and Linux

One desktop app for both, built with Compose Multiplatform for desktop. It reuses the Android app's Kotlin `core`, `data` and `ml` modules on the JVM. ONNX Runtime has a Java package for desktop.
- **Windows:** MSIX through the Microsoft Store. Registration is free for individuals, and the Store signs MSIX packages at no cost. Outside the Store, Windows code signing costs money.
- **Linux:** Flatpak on Flathub, which is free.
- **Platform services:** credentials in Windows Credential Manager and the Secret Service on Linux (through libsecret). PDF export to the Downloads folder.

The cost of this approach is the look: Compose doesn't use WinUI 3's Fluent controls or GNOME's libadwaita, so it is styled to match them. A true WinUI 3 app would be written in C#, making a third copy of all the logic, and a GTK app a fourth. That only makes sense if a desktop version proves popular.

To keep this cheap, the Android app's `core`, `data` and `ml` modules are plain Kotlin/JVM modules from day one, with no Android imports (see ENGINEERING.md).

### Later

- "On the nightstand" books box (Kavita)
- More services, as people ask for them

## Risks

| Risk | Mitigation |
|---|---|
| Background fetch on iOS is not guaranteed | Build on open; background runs only make opening faster |
| Truncated or paywalled feeds | Read-later copy first, then page extraction, then excerpt plus "Open original" |
| Older or low-memory devices | Rules picker as automatic fallback; the small Light model |
| The two apps drift apart | `spec/` is the source of truth and both CIs must pass it; behaviour changes start as test cases; fixed tie-breaks, rounding and time-zone tests |
| Twice the logic code to write and maintain | Keep the logic small and well covered by test cases; land each feature in both apps in the same milestone |
| Learning narrows the picks into a bubble (v1.1) | Off by default, cap, exploration slots, reset, "Why was this picked?" |
| Licences | Borrow code only from permissively licensed projects (FeedFlow Apache-2.0, NewsBlur, NetNewsWire, Kite MIT). GPL or AGPL code (Read You, Readrops, Capy Reader, Folo) would change this app's licence. |
