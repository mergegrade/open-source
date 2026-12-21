Add a `feed` input type so a subject can point at an RSS 2.0 or Atom feed.

Input shape: `{ type: "feed", url: string, label?: string, tags?: string[], limit?: number }` (`limit` defaults to 20). Ingesting it fetches the URL (use the ingest options' `fetch` and timeout, like the other network inputs) and produces one evidence block whose text lists the first `limit` entries, one per line, as `- <title> (<link>)`. The evidence label defaults to the feed's own title. Accept the new type everywhere `Input` is accepted (schema, and the docs that list input types). Add tests.
