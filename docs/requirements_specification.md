# Requirements Specification

## Purpose and scope

A guest uses a browser chat to discover films. The system asks for a genre when needed, keeps exclusions for the active session, and explains recommendations with MovieLens catalog evidence. A project team member supplies the MovieLens CSV, builds the index, and starts the application. User accounts and profiles shared across sessions are outside the project scope.

| ID | Requirement | Acceptance criterion |
|---|---|---|
| F1 | Prepare the MovieLens catalog | A CSV with movieId, title, and genres can be imported into an empty index directory. Each film becomes one document with a stable MovieLens ID. |
| F2 | Ground recommendations in the catalog | The agent searches Chroma, filters results by preferences, and publishes only unique IDs from the filtered results. It asks for an adjustment when no films match. |
| F3 | Elicit preferences | Given “Recommend a movie” without a known genre, the agent asks a genre question and offers selectable options. An answer such as “Comedy” starts a search. |
| F4 | Retain feedback in a session | After “Comedy without horror,” horror remains excluded when the genre changes. A previously recommended title stays excluded after explicit rejection. A new chat has its own preferences. |
| F5 | Present and explain recommendations | Each card shows the title, catalog genres, and an explanation referring to preferences and catalog evidence. The default is up to ten matching films. |
| F6 | Validate input and output | Empty input and recognized off-topic or manipulative requests stop before retrieval. Drafts with unknown or duplicate IDs are rejected. Recommendation text is rendered as plain text. |
| F7 | Support chat interaction | The user can send messages, select clarification options, and view film cards. Subsequent messages in the same chat use the same session ID. |
| T1 | Use the required agent stack | LangGraph runs the workflow and stores checkpoints through MemorySaver per thread_id. LangChain integrates vector search and structured model output. |
| T2 | Support testing without chat-model calls | Mock mode produces recommendations from catalog results without invoking a chat model. Model mode uses the configured OpenAI-compatible endpoint. |

Genre and exclusion parsing primarily supports English phrasing. Mood, complex free-text preferences, and explicit requests to include titles are not modeled as general structured preferences. The team should record the selected MovieLens release and the results of a full catalog run before submission.
