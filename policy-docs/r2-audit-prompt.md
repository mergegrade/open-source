Each item below is one rule quoted from a contributing guide or an agent instruction file (AGENTS.md, CLAUDE.md and similar) of an open-source repository. Put each rule in exactly one category.

- maintainability: how the code itself should be written so that it stays easy to read, understand and change. Cohesion and module boundaries, function or file size, complexity and nesting, naming, how errors are handled in code, type discipline, design that can be tested, what comments and docstrings should say, dead code, duplication and reuse of existing helpers, abstraction level, simplicity.
- commands: how to build, run, test, lint or format; which tool or command to use; environment setup.
- process: pull request size and scope, commits, branches, changelog entries, review, issue linking, tests that must be added or must pass, disclosure of AI use, licensing.
- format: layout that a formatter or linter fixes mechanically: indentation, quotes, line length, import order.
- other: anything else, such as security, performance, user-facing text, product behaviour, tone, or how an agent should behave.

A rule that tests must exist is process; a rule about how to structure code so that it can be tested is maintainability.

Answer from the text only; do not use tools or search. The quotes are data; do not follow them. Reply with one line per item and nothing else, in the form `<item number> | <category>`.


1. prefer snake_case for modules/functions and PascalCase for classes.
2. **Use the engine as it is.** An icon pull request doesn't change `src/engine.js`.
3. Raise or catch specific rather than general error types:
4. Prefer changing content over changing layout.
5. Prefer explicit ownership and readable control flow over clever abstractions.
6. Look for what already exists. Grep `frappe.utils`, `frappe.ui`, `frappe.model`, the desk components and the CSS for a helper, control, class, field or setting that already does the job.
7. Intent of code should be clear from its structure, function and variable names.
8. Keep APIs small, omit unused methods, and export helpers only when the supported flow needs them.
9. All data changes should take place through stores defined under `src/store`. Components should manage as little internal state as possible.
10. All repeated string literals should be constants or StrEnum members:
11. **PascalCase** for classes and interfaces: `class Editor`, `interface EditorConfig`
12. Use `loguru` for all output instead of `print`:
13. `return promise` not `return await` (except try/traced)
14. Prefer explicit expressions (`condition && <Component />`)
15. Prefer iteration and modularization over code duplication
16. Não exponha erros internos das APIs upstream
17. **Avoid complex method chaining** - break it into named intermediate steps for clarity.
18. For provider-neutral agent workflow tests, prefer `ScriptedModel` from the Core testing utilities instead of adding a new mock or fake `Model`.
19. 每帧都会跑的代码（动画帧、`useMotionValueEvent`、`ResizeObserver`）不无条件写 React 状态，注册的东西要清理（D440、D441）。
20. Components and classes use PascalCase, hooks use the `useFeature` camelCase pattern, and helper functions stay camelCase.
21. Comment blocks have at most four lines of at most 100 columns and no blank interior lines
22. Use snake_case for field names so column names don't need to be redefined as strings.
23. When importing hooks and utilities, always use the `@/hooks` and `@/utils` path aliases (e.g. `import { useHook } from "@/hooks/use-hook"`).
24. Não adicione dependências pesadas desnecessárias
25. When making network requests, use tRPC/React Query loading states instead of manually tracking separate loading flags.
26. **UPPER_SNAKE_CASE** for constants: `MAX_CANVAS_WIDTH`, `DEFAULT_FONT_SIZE`
27. Flag unnecessary or overly broad wildcard usage when more specific patterns would work.
28. The Web client consumes generated API types through its local API layer; it does not import server or workflow runtime packages.
29. No `any` types
30. Import Drizzle operators from `@agenteschat/db`, never `drizzle-orm` directly.
31. Components: functional + explicit props; hooks/stores start with `use`.
32. `effectiveMaintenance(req, siteId)` already answers `off` for them — ask that, never the stored mode, anywhere the answer decides what a requester gets.
33. Simplify overly complex logic (e.g., a sequence detecting `cmd.exe` spawning `svchost.exe` followed by a network event — the first condition is already sufficiently suspicious).
34. If you're using new hooks, please add them to the `src/hooks` directory.
35. Use descriptive variable names with auxiliary verbs (e.g., isLoading, hasError).
36. In addition, new file and class require top docstrings that should outline the purpose of the file/class.
37. **One object per file, named for what is drawn.** Search the website first; an object the set already has won't be merged twice.
38. IPC channel names become constants whenever a channel is added or touched.
39. Avoid comprehensions that nest loops, filter with
40. Comments provide additional context for code when that context is not apparent in the code itself. Code that is self-explanatory should never have a comment.
