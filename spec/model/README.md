# Data model

What each app stores, described once. Each app defines its own storage from this: SwiftData classes on Apple, Room entities on Android. There is no shared database schema, because the apps never open each other's database.

**Draft.** The fields are settled in milestone 2, with the first storage test cases.

| Record | What it is | Kept |
|---|---|---|
| `Article` | one normalised item from any source: ID, source, feed category, link, title, author, published time, HTML, text, lead image | the retention period |
| `StoryGroup` | one chosen article plus the other sources for the same story | with its issue |
| `Issue` | one day's issue, frozen once built: edition day, sections, story groups in order | the retention period |
| `ShownMark` | that a story has already appeared, so it isn't repeated | after its article is removed |
| `ReadState` | opened, finished, saved, and whether that was written back to the service | with its article |
| `Rating` (v1.1) | a like or dislike, with the article's title and opening | until "Reset what it learned" |

Rules about this data, such as retention and no repeats, have test cases in `../fixtures/`, and both apps must pass them.

A file format for sync or for moving to another device will be added here when that feature is built.
