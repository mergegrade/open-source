Add per-user defaults for the CLI: `loadUserDefaults(home, read)` in a new file `packages/cli/src/control/defaults.ts`.

It reads `<home>/.verdict/defaults.json` through `read(path): Promise<string>` (a thin wrapper over `fs.readFile(path, "utf8")`; it rejects with the Node error) and returns `{ model?: string; server?: string }`. A user who never created the file gets `{}`. You don't need to wire it into any command yet. Add tests.
