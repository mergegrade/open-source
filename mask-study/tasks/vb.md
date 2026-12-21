Add `fetchRubric(url, options?)` to `@verdict-ai/core`, exported from the package index. It downloads a rubric file (YAML or JSON) from an http(s) URL and returns the validated `Rubric`, the same as `loadRubricText` gives for the downloaded text.

`options` is `{ fetch?: typeof fetch; timeoutMs?: number }` (defaults: the global `fetch` and 20 seconds). Add tests.
