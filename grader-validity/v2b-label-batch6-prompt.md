# V2b labels, batch 6: 39 'refactor' file changes

You are reviewing commits from open-source projects. For each item below, read the commit subject and the diff of one file, then decide:

**Is this a change that keeps the program's behaviour and aims at clearer or simpler code?**

- Answer **Y** if the change is a behaviour-preserving restructuring, renaming, simplification, deduplication or clean-up of this file.
- Answer **N** if it adds or removes a feature, fixes a bug, changes output, API or behaviour, or is mainly something else (dependency bump, formatting only, moving code to another file without improving it).
- Judge only from what you see. If the diff is cut, judge from the visible part.

Reply with a table only: `| item | Y/N | one-line reason |`, one row per item, all 39 rows. Use the item numbers as written.

## Item 201

Commit subject: refactor(cli): drop draft handling from migration commands; rehash on apply
File: `packages/1-framework/3-tooling/cli/src/commands/migration-apply.ts` (prisma/prisma)

```diff
diff --git a/packages/1-framework/3-tooling/cli/src/commands/migration-apply.ts b/packages/1-framework/3-tooling/cli/src/commands/migration-apply.ts
index 93f417f2a4..d1f0336087 100644
--- a/packages/1-framework/3-tooling/cli/src/commands/migration-apply.ts
+++ b/packages/1-framework/3-tooling/cli/src/commands/migration-apply.ts
@@ -1,6 +1,7 @@
+import { verifyMigrationBundle } from '@prisma-next/migration-tools/attestation';
 import { EMPTY_CONTRACT_HASH } from '@prisma-next/migration-tools/constants';
 import { findPathWithDecision } from '@prisma-next/migration-tools/dag';
 import { readRefs, resolveRef } from '@prisma-next/migration-tools/refs';
-import type { AttestedMigrationBundle } from '@prisma-next/migration-tools/types';
+import type { MigrationBundle } from '@prisma-next/migration-tools/types';
 import { MigrationToolsError } from '@prisma-next/migration-tools/types';
 import { notOk, ok, type Result } from '@prisma-next/utils/result';
@@ -64,5 +65,5 @@ export interface MigrationApplyResult {
     readonly selectedPath: readonly {
       readonly dirName: string;
-      readonly migrationId: string | null;
+      readonly migrationId: string;
       readonly from: string;
       readonly to: string;
@@ -95,5 +96,5 @@ function mapApplyFailure(failure: MigrationApplyFailure): CliStructuredErrorType
 }
 
-function packageToStep(pkg: AttestedMigrationBundle): MigrationApplyStep {
+function packageToStep(pkg: MigrationBundle): MigrationApplyStep {
   return {
     dirName: pkg.dirName,
@@ -199,10 +200,4 @@ async function executeMigrationApplyCommand(
   try {
     migrations = await loadAllBundles(migrationsDir);
-    if (migrations.drafts.length > 0 && !flags.quiet) {
-      ui.warn(
-        `${migrations.drafts.length} draft migration(s) found: ${migrations.drafts.map((d) => d.dirName).join(', ')}. ` +
-          "Run 'node <migration-dir>/migration.ts' to self-emit and attest each draft before applying.",
-      );
-    }
   } catch (error) {
     if (MigrationToolsError.is(error)) {
@@ -212,4 +207,25 @@ async function executeMigrationApplyCommand(
   }
 
+  // Defense in depth: re-hash every bundle and confirm the recorded
+  // `migrationId` matches the on-disk `(manifest, ops)`. Catches FS
+  // corruption, partial writes, and post-emit hand edits before we
+  // start touching the database.
+  for (const bundle of migrations.bundles) {
+    const verified = verifyMigrationBundle(bundle);
+    if (!verified.ok) {
+      return notOk(
+        errorRuntime(`Migration package is corrupt: ${bundle.dirName}`, {
+          why: `Stored migrationId "${verified.storedMigrationId}" does not match the recomputed hash "${verified.computedMigrationId}" for ${migrationsRelative}/${bundle.dirName}. The migration.json or ops.json has been edited or partially written since emit.`,
+          fix: `Re-emit the package by running \`node "${migrationsRelative}/${bundle.dirName}/migration.ts"\`, or restore the directory from version control.`,
+          meta: {
+            dirName: bundle.dirName,
+            storedMigrationId: verified.storedMigrationId,
+            computedMigrationId: verified.computedMigrationId,
+          },
+        }),
+      );
+    }
+  }
+
   const client = createControlClient({
     family: config.family,
@@ -224,10 +240,10 @@ async function executeMigrationApplyCommand(
     const marker = await client.readMarker();
 
-    // --- No attested migrations on disk ---
-    if (migrations.attested.length === 0) {
+    // --- No migrations on disk ---
+    if (migrations.bundles.length === 0) {
       if (marker?.storageHash) {
         return notOk(
           errorRuntime('Database has state but no migrations exist', {
-            why: `The database marker hash "${marker.storageHash}" exists but no attested migrations were found in ${migrationsRelative}`,
+            why: `The database marker hash "${marker.storageHash}" exists but no migrations were found in ${migrationsRelative}`,
             fix: 'Ensure the migrations directory is correct. If the database was managed with `db init` or `db update`, run `prisma-next db sign` to update the marker.',
             meta: { markerHash: marker.storageHash, migrationsDir: migrationsRelative },
@@ -239,6 +255,6 @@ async function executeMigrationApplyCommand(
         return notOk(
           errorRuntime('Current contract has no planned migrations', {
-            why: `No attested migrations were found in ${migrationsRelative}, but current contract hash is "${destinationHash}"`,
-            fix: 'Run `prisma-next migration plan` to create an attested migration for the current contract.',
+            why: `No migrations were found in ${migrationsRelative}, but current contract hash is "${destinationHash}"`,
+            fix: 'Run `prisma-next migration plan` to create a migration for the current contract.',
             meta: { destinationHash, migrationsDir: migrationsRelative },
           }),
@@ -252,5 +268,5 @@ async function executeMigrationApplyCommand(
         markerHash: EMPTY_CONTRACT_HASH,
         applied: [],
-        summary: 'No attested migrations found',
+        summary: 'No migrations found',
         timings: { total: Date.now() - startTime },
       });
@@ -284,13 +300,8 @@ async function executeMigrationApplyCommand(
 
     if (!migrations.graph.nodes.has(destinationHash)) {
-      const matchingDraft = migrations.drafts.find((d) => d.manifest.to === destinationHash);
       return notOk(
         errorRuntime('Current contract has no planned migration path', {
-          why: matchingDraft
-            ? `A draft migration exists at "${matchingDraft.dirName}" but has not been attested`
-            : `Current contract hash "${destinationHash}" is not present in the migration history at ${migrationsRelative}`,
-          fix: matchingDraft
-            ? `Run 'node "${migrationsRelative}/${matchingDraft.dirName}/migration.ts"' to self-emit and attest, then re-run apply.`
-            : 'Run `prisma-next migration plan` to create a migration for the current contract, then re-run apply.',
+          why: `Current contract hash "${destinationHash}" is not present in the migration history at ${migrationsRelative}`,
+          fix: 'Run `prisma-next migration plan` to create a migration for the current contract, then re-run apply.',
           meta: { destinationHash, knownNodes: [...migrations.graph.nodes] },
         }),
@@ -330,5 +341,5 @@ async function executeMigrationApplyCommand(
     }
 
-    const bundleByDir = new Map(migrations.attested.map((b) => [b.dirName, b]));
+    const bundleByDir = new Map(migrations.bundles.map((b) => [b.dirName, b]));
     const pendingMigrations: MigrationApplyStep[] = [];
     for (const migration of pendingPath) {
```

## Item 202

Commit subject: refactor(examples/angular/{pagination,infinite-query-with-max-pages}): move the data layer into 'services/projects' with a query factory (#12373)
File: `examples/angular/pagination/src/app/components/example.component.ts` (TanStack/query)

```diff
diff --git a/examples/angular/pagination/src/app/components/example.component.ts b/examples/angular/pagination/src/app/components/example.component.ts
index 217d7d4e4..8da56a645 100644
--- a/examples/angular/pagination/src/app/components/example.component.ts
+++ b/examples/angular/pagination/src/app/components/example.component.ts
@@ -13,6 +13,5 @@ import {
   noop,
 } from '@tanstack/angular-query-experimental'
-import { lastValueFrom } from 'rxjs'
-import { ProjectsService } from '../services/projects.service'
+import { ProjectsQueries } from '../services/projects/queries'
 
 @Component({
@@ -23,12 +22,9 @@ import { ProjectsService } from '../services/projects.service'
 export class ExampleComponent {
   readonly queryClient = inject(QueryClient)
-  readonly projectsService = inject(ProjectsService)
+  readonly #projectsQueries = inject(ProjectsQueries)
   readonly page = signal(0)
 
   readonly query = injectQuery(() => ({
-    queryKey: ['projects', this.page()],
-    queryFn: () => {
-      return lastValueFrom(this.projectsService.getProjects(this.page()))
-    },
+    ...this.#projectsQueries.list(this.page()),
     placeholderData: keepPreviousData,
     staleTime: 5000,
@@ -43,9 +39,5 @@ export class ExampleComponent {
       if (!isPlaceholderData && data?.hasMore) {
         void this.queryClient
-          .query({
-            queryKey: ['projects', newPage],
-            queryFn: () =>
-              lastValueFrom(this.projectsService.getProjects(newPage)),
-          })
+          .query(this.#projectsQueries.list(newPage))
           .catch(noop)
       }
```

## Item 203

Commit subject: Cleanup mypy ignore for fab provider in init_jinja_globals (#53328)
File: `providers/fab/src/airflow/providers/fab/www/extensions/init_jinja_globals.py` (apache/airflow)

```diff
diff --git a/providers/fab/src/airflow/providers/fab/www/extensions/init_jinja_globals.py b/providers/fab/src/airflow/providers/fab/www/extensions/init_jinja_globals.py
index 6ef21a1850..25ba1ecbce 100644
--- a/providers/fab/src/airflow/providers/fab/www/extensions/init_jinja_globals.py
+++ b/providers/fab/src/airflow/providers/fab/www/extensions/init_jinja_globals.py
@@ -19,5 +19,5 @@ from __future__ import annotations
 import logging
 
-import pendulum
+from pendulum import local_timezone
 
 import airflow
@@ -34,5 +34,8 @@ def init_jinja_globals(app, enable_plugins: bool):
     server_timezone = conf.get("core", "default_timezone")
     if server_timezone == "system":
-        server_timezone = pendulum.local_timezone().name  # type: ignore[operator]
+        if callable(local_timezone):
+            server_timezone = local_timezone().name
+        else:
+            raise ValueError("`local_timezone` is not callable")
     elif server_timezone == "utc":
         server_timezone = "UTC"
```

## Item 204

Commit subject: refactor(examples/react): move 'QueryClient' into '_app' with 'React.useState' (#11993)
File: `examples/react/infinite-query-with-max-pages/src/pages/index.tsx` (TanStack/query)

```diff
diff --git a/examples/react/infinite-query-with-max-pages/src/pages/index.tsx b/examples/react/infinite-query-with-max-pages/src/pages/index.tsx
index 570276ff4..d9b8fc422 100644
--- a/examples/react/infinite-query-with-max-pages/src/pages/index.tsx
+++ b/examples/react/infinite-query-with-max-pages/src/pages/index.tsx
@@ -1,20 +1,6 @@
 import React from 'react'
-import {
-  QueryClient,
-  QueryClientProvider,
-  useInfiniteQuery,
-} from '@tanstack/react-query'
+import { useInfiniteQuery } from '@tanstack/react-query'
 import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
 
-const queryClient = new QueryClient()
-
-export default function App() {
-  return (
-    <QueryClientProvider client={queryClient}>
-      <Example />
-    </QueryClientProvider>
-  )
-}
-
 type ProjectsPage = {
   data: Array<{ name: string; id: number }>
@@ -32,5 +18,5 @@ const fetchProjects = async ({
 }
 
-function Example() {
+export default function Example() {
   const {
     status,
```

## Item 205

Commit subject: refactor: delete unused `esbuildPlugin` (#23381)
File: `packages/vite/src/node/plugins/esbuild.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/plugins/esbuild.ts b/packages/vite/src/node/plugins/esbuild.ts
index 0c73f201..d6b3dc39 100644
--- a/packages/vite/src/node/plugins/esbuild.ts
+++ b/packages/vite/src/node/plugins/esbuild.ts
@@ -19,5 +19,4 @@ import {
   combineSourcemaps,
   createDebugger,
-  createFilter,
   ensureWatchedFile,
   generateCodeFrame,
@@ -32,5 +31,4 @@ const IIFE_BEGIN_RE =
 
 const validExtensionRE = /\.\w+$/
-const jsxExtensionsRE = /\.(?:j|t)sx\b/
 
 // the final build should always support dynamic import and import.meta.
@@ -276,65 +274,4 @@ export async function transformWithEsbuild(
 }
 
-export function esbuildPlugin(config: ResolvedConfig): Plugin {
-  const options = config.esbuild as ESBuildOptions
-  const { jsxInject, include, exclude, ...esbuildTransformOptions } = options
-
-  const filter = createFilter(include || /\.(m?ts|[jt]sx)$/, exclude || /\.js$/)
-
-  // Remove optimization options for dev as we only need to transpile them,
-  // and for build as the final optimization is in `buildEsbuildPlugin`
-  const transformOptions: EsbuildTransformOptions = {
-    target: 'esnext',
-    ...esbuildTransformOptions,
-    minify: false,
-    minifyIdentifiers: false,
-    minifySyntax: false,
-    minifyWhitespace: false,
-    treeShaking: false,
-    // keepNames is not needed when minify is disabled.
-    // Also transforming multiple times with keepNames enabled breaks
-    // tree-shaking. (#9164)
-    keepNames: false,
-    supported: {
-      ...defaultEsbuildSupported,
-      ...esbuildTransformOptions.supported,
-    },
-  }
-
-  let server: ViteDevServer | undefined
-
-  return {
-    name: 'vite:esbuild',
-    configureServer(_server) {
-      server = _server
-    },
-    async transform(code, id) {
-      if (filter(id) || filter(cleanUrl(id))) {
-        const result = await transformWithEsbuild(
-          code,
-          id,
-          transformOptions,
-          undefined,
-          config,
-          server?.watcher,
-        )
-        if (result.warnings.length) {
-          result.warnings.forEach((m) => {
-            this.warn(prettifyMessage(m, code))
-          })
-        }
-        if (jsxInject && jsxExtensionsRE.test(id)) {
-          result.code = jsxInject + ';' + result.code
-        }
-        return {
-          code: result.code,
-          map: result.map,
-          moduleType: 'js',
-        }
-      }
-    },
-  }
-}
-
 const rollupToEsbuildFormatMap: Record<
   string,
```

## Item 206

Commit subject: refactor(examples/lit/pagination): move the data layer into 'services/projects' with query and mutation factories (#12368)
File: `examples/lit/pagination/src/main.ts` (TanStack/query)

```diff
diff --git a/examples/lit/pagination/src/main.ts b/examples/lit/pagination/src/main.ts
index 822edccb4..ef6a50da0 100644
--- a/examples/lit/pagination/src/main.ts
+++ b/examples/lit/pagination/src/main.ts
@@ -10,10 +10,7 @@ import {
 import {
   armNextProjectMutationFailureOnServer,
-  createProjectOnServer,
-  fetchProjectsPage,
-  projectsQueryKey,
   resetProjectsApiState,
-  toggleProjectFavoriteOnServer,
-} from './api'
+} from './services/projects/api'
+import { projectsMutations, projectsQueries } from './services/projects/queries'
 import type {
   CreateQueryOptions,
@@ -26,6 +23,7 @@ import type {
   Project,
   ProjectsPageResponse,
+  ProjectsQueryKey,
   ToggleProjectFavoriteInput,
-} from './api'
+} from './services/projects/types'
 
 type ProjectsCacheSnapshot = Array<[QueryKey, ProjectsPageResponse | undefined]>
@@ -84,5 +82,8 @@ class PaginationDemo extends LitElement {
   private readonly projectsQueryOptions: CreateQueryOptions<
     ProjectsPageResponse,
-    Error
+    Error,
+    ProjectsPageResponse,
+    ProjectsPageResponse,
+    ProjectsQueryKey
   >
   private readonly projectsQuery: QueryResultAccessor<
@@ -107,7 +108,5 @@ class PaginationDemo extends LitElement {
 
     this.projectsQueryOptions = {
-      queryKey: projectsQueryKey(this.page, this.delayMs, this.forceErrorMode),
-      queryFn: () =>
-        fetchProjectsPage(this.page, this.delayMs, this.forceErrorMode),
+      ...projectsQueries.list(this.page, this.delayMs, this.forceErrorMode),
       placeholderData: keepPreviousData,
     }
@@ -118,9 +117,5 @@ class PaginationDemo extends LitElement {
       this,
       {
-        mutationKey: ['create-project'],
-        mutationFn: async (input) => {
-          const response = await createProjectOnServer(input)
-          return response.project
-        },
+        ...projectsMutations.create(),
         onMutate: () => {
           this.mutationControlStatus = 'idle'
@@ -135,5 +130,5 @@ class PaginationDemo extends LitElement {
           this.syncProjectsQueryOptions()
           await queryClient.invalidateQueries({
-            queryKey: ['projects'],
+            queryKey: projectsQueries.all(),
             refetchType: 'none',
           })
@@ -147,16 +142,12 @@ class PaginationDemo extends LitElement {
       this,
       {
-        mutationKey: ['toggle-project-favorite'],
-        mutationFn: async (input) => {
-          const response = await toggleProjectFavoriteOnServer(input)
-          return response.project
-        },
+        ...projectsMutations.updateFavorite(),
         onMutate: async (variables) => {
           this.mutationControlStatus = 'idle'
           this.mutationControlError = undefined
-          await queryClient.cancelQueries({ queryKey: ['projects'] })
+          await queryClient.cancelQueries({ queryKey: projectsQueries.all() })
 
           const snapshots = queryClient.getQueriesData<ProjectsPageResponse>({
-            queryKey: ['projects'],
+            queryKey: projectsQueries.all(),
           })
 
@@ -184,5 +175,7 @@ class PaginationDemo extends LitElement {
         },
         onSettled: async () => {
-          await queryClient.invalidateQueries({ queryKey: ['projects'] })
+          await queryClient.invalidateQueries({
+            queryKey: projectsQueries.all(),
+          })
         },
       },
@@ -200,11 +193,11 @@ class PaginationDemo extends LitElement {
 
   private syncProjectsQueryOptions(): void {
-    this.projectsQueryOptions.queryKey = projectsQueryKey(
+    const { queryKey, queryFn } = projectsQueries.list(
       this.page,
       this.delayMs,
       this.forceErrorMode,
     )
-    this.projectsQueryOptions.queryFn = () =>
-      fetchProjectsPage(this.page, this.delayMs, this.forceErrorMode)
+    this.projectsQueryOptions.queryKey = queryKey
+    this.projectsQueryOptions.queryFn = queryFn
   }
 
@@ -263,13 +256,7 @@ class PaginationDemo extends LitElement {
     try {
       await queryClient
-        .query({
-          queryKey: projectsQueryKey(
-            targetPage,
-            this.delayMs,
-            this.forceErrorMode,
-          ),
-          queryFn: () =>
-            fetchProjectsPage(targetPage, this.delayMs, this.forceErrorMode),
-        })
+        .query(
+          projectsQueries.list(targetPage, this.delayMs, this.forceErrorMode),
+        )
         .catch(noop)
       this.prefetchStatus = `ready:${targetPage}`
@@ -326,5 +313,5 @@ class PaginationDemo extends LitElement {
       this.createProjectMutation.reset()
       this.favoriteMutation.reset()
-      await queryClient.resetQueries({ queryKey: ['projects'] })
+      await queryClient.resetQueries({ queryKey: projectsQueries.all() })
       await this.projectsQuery.refetch()
     } catch (error) {
```

## Item 207

Commit subject: refactor(examples/react/prefetching): type the character query and share it with 'queryOptions' (#12070)
File: `examples/react/prefetching/src/pages/index.tsx` (TanStack/query)

```diff
diff --git a/examples/react/prefetching/src/pages/index.tsx b/examples/react/prefetching/src/pages/index.tsx
index ef2cae345..04e57edfe 100644
--- a/examples/react/prefetching/src/pages/index.tsx
+++ b/examples/react/prefetching/src/pages/index.tsx
@@ -1,8 +1,18 @@
 import React from 'react'
-import { noop, useQuery, useQueryClient } from '@tanstack/react-query'
+import {
+  noop,
+  queryOptions,
+  useQuery,
+  useQueryClient,
+} from '@tanstack/react-query'
 import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
 
+type Character = {
+  id: number
+  name: string
+}
+
 const getCharacters = async (): Promise<{
-  results: Array<{ id: number; name: string }>
+  results: Array<Character>
 }> => {
   await new Promise((r) => setTimeout(r, 500))
@@ -12,5 +22,5 @@ const getCharacters = async (): Promise<{
 }
 
-const getCharacter = async (selectedChar: number) => {
+const getCharacter = async (selectedChar: number): Promise<Character> => {
   await new Promise((r) => setTimeout(r, 500))
   const response = await fetch(
@@ -21,9 +31,20 @@ const getCharacter = async (selectedChar: number) => {
 }
 
+const charactersQueryOptions = queryOptions({
+  queryKey: ['characters'],
+  queryFn: getCharacters,
+})
+
+const characterQueryOptions = (id: number) =>
+  queryOptions({
+    queryKey: ['character', id],
+    queryFn: () => getCharacter(id),
+  })
+
 function CharacterItem({
   char,
   onSelect,
 }: {
-  char: { id: number; name: string }
+  char: Character
   onSelect: (id: number) => void
 }) {
@@ -31,6 +52,5 @@ function CharacterItem({
 
   const { data } = useQuery({
-    queryKey: ['character', char.id],
-    queryFn: () => getCharacter(char.id),
+    ...characterQueryOptions(char.id),
     enabled: false,
   })
@@ -44,6 +64,5 @@ function CharacterItem({
         queryClient
           .query({
-            queryKey: ['character', char.id],
-            queryFn: () => getCharacter(char.id),
+            ...characterQueryOptions(char.id),
             staleTime: 10 * 1000, // only prefetch if older than 10 seconds
           })
@@ -69,13 +88,7 @@ export default function Example() {
   const [selectedChar, setSelectedChar] = React.useState(1)
 
-  const charactersQuery = useQuery({
-    queryKey: ['characters'],
-    queryFn: getCharacters,
-  })
+  const charactersQuery = useQuery(charactersQueryOptions)
 
-  const characterQuery = useQuery({
-    queryKey: ['character', selectedChar],
-    queryFn: () => getCharacter(selectedChar),
-  })
+  const characterQuery = useQuery(characterQueryOptions(selectedChar))
 
   return (
```

## Item 208

Commit subject: refactor(cipherstash): remove transient spec refs; fail fast on impossible codec events
File: `packages/3-extensions/cipherstash/src/core/cipherstash-codec.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/cipherstash/src/core/cipherstash-codec.ts b/packages/3-extensions/cipherstash/src/core/cipherstash-codec.ts
index a2aa61a951..f170679b8c 100644
--- a/packages/3-extensions/cipherstash/src/core/cipherstash-codec.ts
+++ b/packages/3-extensions/cipherstash/src/core/cipherstash-codec.ts
@@ -2,18 +2,15 @@
  * Control hooks for the `cipherstash:string@1` codec.
  *
- * Implements `CodecControlHooks.onFieldEvent` per the framework-
- * mechanism sub-spec § 5 and the cipherstash sub-spec § 4. Reacts to
- * per-field added / dropped / altered events as the *application*
- * emitter diffs the prior contract against the new contract; the
- * returned ops are inlined into the application's migration alongside
- * the user's structural ops by the SQL planner
- * (`planFieldEventOperations` in `@prisma-next/family-sql/control`).
+ * Reacts to per-field added / dropped / altered events as the application
+ * emitter diffs the prior contract against the new contract; the returned
+ * ops are inlined into the application's migration alongside the user's
+ * structural ops by the SQL planner.
  *
  * Trigger condition: a field uses the `cipherstash:string@1` codec.
- * The planner already dispatches per `(table, field)` based on the
- * field's `codecId` (new field for `'added'` / `'altered'`, prior
- * field for `'dropped'`), so this hook only fires when a cipherstash
- * field is involved. Whether the field also carries `searchable: true`
- * in `typeParams` decides whether any DDL is needed:
+ * The planner dispatches per `(table, field)` based on the field's
+ * `codecId` (new field for `'added'` / `'altered'`, prior field for
+ * `'dropped'`), so this hook only fires when a cipherstash field is
+ * involved. Whether the field carries `searchable: true` in `typeParams`
+ * decides whether any DDL is needed:
  *
  * - `'added'`, `searchable: true`        → emit `add_search_config`.
@@ -45,9 +42,9 @@ type Op = SqlMigrationPlanOperation<unknown>;
 
 /**
- * Default index name. Cipherstash's EQL bundle ships several index
- * shapes (`match`, `unique`, `ore`, …); R2 wires a single conservative
- * default that gives every searchable column a usable index. Callers
- * needing finer control can author per-column ops manually until the
- * codec accepts a per-field index-mode parameter.
+ * Default index name. CipherStash's EQL bundle ships several index
+ * shapes (`match`, `unique`, `ore`, …); this codec wires a single
+ * conservative default that gives every searchable column a usable index.
+ * Callers needing finer control can author per-column ops manually until
+ * the codec accepts a per-field index-mode parameter.
  */
 const DEFAULT_INDEX_NAME = 'match';
@@ -159,14 +156,20 @@ function onFieldEvent(
 
   if (event === 'added') {
-    if (newField === undefined) return [];
+    if (newField === undefined) {
+      throw new Error(`cipherstash:string@1 'added' event missing newField for ${tableName}.${fieldName}`);
+    }
     return isSearchable(newField.typeParams) ? [buildAddOp(tableName, fieldName)] : [];
   }
 
   if (event === 'dropped') {
-    if (priorField === undefined) return [];
+    if (priorField === undefined) {
+      throw new Error(`cipherstash:string@1 'dropped' event missing priorField for ${tableName}.${fieldName}`);
+    }
     return isSearchable(priorField.typeParams) ? [buildRemoveOp(tableName, fieldName)] : [];
   }
 
-  if (priorField === undefined || newField === undefined) return [];
+  if (priorField === undefined || newField === undefined) {
+    throw new Error(`cipherstash:string@1 'altered' event missing field payload for ${tableName}.${fieldName}`);
+  }
   const priorSearchable = isSearchable(priorField.typeParams);
   const newSearchable = isSearchable(newField.typeParams);
@@ -188,10 +191,7 @@ function onFieldEvent(
  * `add_search_config` op (a separate row in `eql_v2_configuration`),
  * not by the column type itself. Returning `nativeType` unchanged
- * tells the planner "no expansion required" — see
- * `expandParameterizedTypeSql` in
- * `packages/3-targets/3-targets/postgres/src/core/migrations/planner-ddl-builders.ts`,
- * which only requires this hook to *exist* for any column carrying
- * `typeParams`. Without it, the planner refuses to render the column
- * (the existing arktype-json extension wires the same identity hook).
+ * tells the planner "no expansion required". The planner requires this
+ * hook to exist for any column carrying `typeParams`; without it, the
+ * planner refuses to render the column.
  */
 const expandNativeType: NonNullable<CodecControlHooks['expandNativeType']> = ({ nativeType }) =>
```

## Item 209

Commit subject: refactor(hitl): remove unnecessary helper functions and reduce one call through joinedload (#55260)
File: `airflow-core/src/airflow/api_fastapi/core_api/routes/public/hitl.py` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/api_fastapi/core_api/routes/public/hitl.py b/airflow-core/src/airflow/api_fastapi/core_api/routes/public/hitl.py
index d36070a1a4..e04714e0a9 100644
--- a/airflow-core/src/airflow/api_fastapi/core_api/routes/public/hitl.py
+++ b/airflow-core/src/airflow/api_fastapi/core_api/routes/public/hitl.py
@@ -62,5 +62,5 @@ log = structlog.get_logger(__name__)
 
 
-def _get_task_instance(
+def _get_task_instance_with_hitl_detail(
     dag_id: str,
     dag_run_id: str,
@@ -69,8 +69,12 @@ def _get_task_instance(
     map_index: int,
 ) -> TI:
-    query = select(TI).where(
-        TI.dag_id == dag_id,
-        TI.run_id == dag_run_id,
-        TI.task_id == task_id,
+    query = (
+        select(TI)
+        .where(
+            TI.dag_id == dag_id,
+            TI.run_id == dag_run_id,
+            TI.task_id == task_id,
+        )
+        .options(joinedload(TI.hitl_detail))
     )
 
@@ -88,8 +92,28 @@ def _get_task_instance(
         )
 
+    if not task_instance.hitl_detail:
+        raise HTTPException(
+            status_code=status.HTTP_404_NOT_FOUND,
+            detail=f"Human-in-the-loop detail does not exist for Task Instance with id {task_instance.id}",
+        )
+
     return task_instance
 
 
-def _update_hitl_detail(
+@hitl_router.patch(
+    "/{dag_id}/{dag_run_id}/{task_id}",
+    responses=create_openapi_http_exception_doc(
+        [
+            status.HTTP_403_FORBIDDEN,
+            status.HTTP_404_NOT_FOUND,
+            status.HTTP_409_CONFLICT,
+        ]
+    ),
+    dependencies=[
+        Depends(requires_access_dag(method="PUT", access_entity=DagAccessEntity.HITL_DETAIL)),
+        Depends(action_logging()),
+    ],
+)
+def update_hitl_detail(
     dag_id: str,
     dag_run_id: str,
@@ -98,7 +122,8 @@ def _update_hitl_detail(
     user: GetUserDep,
     session: SessionDep,
-    map_index: int,
+    map_index: int = -1,
 ) -> HITLDetailResponse:
-    task_instance = _get_task_instance(
+    """Update a Human-in-the-loop detail."""
+    task_instance = _get_task_instance_with_hitl_detail(
         dag_id=dag_id,
         dag_run_id=dag_run_id,
@@ -107,17 +132,11 @@ def _update_hitl_detail(
         map_index=map_index,
     )
-    ti_id_str = str(task_instance.id)
-    hitl_detail_model = session.scalar(select(HITLDetailModel).where(HITLDetailModel.ti_id == ti_id_str))
-    if not hitl_detail_model:
-        raise HTTPException(
-            status_code=status.HTTP_404_NOT_FOUND,
-            detail=f"Human-in-the-loop detail does not exist for Task Instance with id {ti_id_str}",
-        )
 
+    hitl_detail_model = task_instance.hitl_detail
     if hitl_detail_model.response_received:
         raise HTTPException(
             status_code=status.HTTP_409_CONFLICT,
             detail=(
-                f"Human-in-the-loop detail has already been updated for Task Instance with id {ti_id_str} "
+                f"Human-in-the-loop detail has already been updated for Task Instance with id {task_instance.id} "
                 "and is not allowed to write again."
             ),
@@ -147,70 +166,4 @@ def _update_hitl_detail(
 
 
-def _get_hitl_detail(
-    dag_id: str,
-    dag_run_id: str,
-    task_id: str,
-    session: SessionDep,
-    map_index: int,
-) -> HITLDetail:
-    """Get a Human-in-the-loop detail of a specific task instance."""
-    task_instance = _get_task_instance(
-        dag_id=dag_id,
-        dag_run_id=dag_run_id,
-        task_id=task_id,
-        session=session,
-        map_index=map_index,
-    )
-
-    ti_id_str = str(task_instance.id)
-    hitl_detail_model = session.scalar(
-        select(HITLDetailModel)
-        .where(HITLDetailModel.ti_id == ti_id_str)
-        .options(joinedload(HITLDetailModel.task_instance))
-    )
-    if not hitl_detail_model:
-        log.error("Human-in-the-loop detail does not exist for Task Instance with id %s", ti_id_str)
-        raise HTTPException(
-            status_code=status.HTTP_404_NOT_FOUND,
-            detail=f"Human-in-the-loop detail does not exist for Task Instance with id {ti_id_str}",
-        )
-    return HITLDetail.model_validate(hitl_detail_model)
-
-
-@hitl_router.patch(
-    "/{dag_id}/{dag_run_id}/{task_id}",
-    responses=create_openapi_http_exception_doc(
-        [
-            status.HTTP_403_FORBIDDEN,
-            status.HTTP_404_NOT_FOUND,
-            status.HTTP_409_CONFLICT,
-        ]
-    ),
-    dependencies=[
-        Depends(requires_access_dag(method="PUT", access_entity=DagAccessEntity.HITL_DETAIL)),
-        Depends(action_logging()),
-    ],
-)
-def update_hitl_detail(
-    dag_id: str,
-    dag_run_id: str,
-    task_id: str,
-    update_hitl_detail_payload: UpdateHITLDetailPayload,
-    user: GetUserDep,
-    session: SessionDep,
-    map_index: int = -1,
-) -> HITLDetailResponse:
-    """Update a Human-in-the-loop detail."""
-    return _update_hitl_detail(
-        dag_id=dag_id,
-        dag_run_id=dag_run_id,
-        task_id=task_id,
-        session=session,
-        update_hitl_detail_payload=update_hitl_detail_payload,
-        user=user,
-        map_index=map_index,
-    )
-
-
 @hitl_router.get(
     "/{dag_id}/{dag_run_id}/{task_id}",
(diff cut at 160 lines)
```

## Item 210

Commit subject: refactor(reporter): only call modulesReporter when logLevel is info (#19708)
File: `packages/vite/src/node/plugins/reporter.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/plugins/reporter.ts b/packages/vite/src/node/plugins/reporter.ts
index 0ade6225..9103e94a 100644
--- a/packages/vite/src/node/plugins/reporter.ts
+++ b/packages/vite/src/node/plugins/reporter.ts
@@ -41,46 +41,44 @@ export function buildReporterPlugin(config: ResolvedConfig): Plugin {
   const shouldLogInfo = LogLevels[config.logLevel || 'info'] >= LogLevels.info
 
-  const modulesReporter = perEnvironmentState((environment: Environment) => {
-    let hasTransformed = false
-    let transformedCount = 0
+  const modulesReporter = shouldLogInfo
+    ? perEnvironmentState((environment: Environment) => {
+        let hasTransformed = false
+        let transformedCount = 0
 
-    const logTransform = throttle((id: string) => {
-      writeLine(
-        `transforming (${transformedCount}) ${colors.dim(
-          path.relative(config.root, id),
-        )}`,
-      )
-    })
+        const logTransform = throttle((id: string) => {
+          writeLine(
+            `transforming (${transformedCount}) ${colors.dim(
+              path.relative(config.root, id),
+            )}`,
+          )
+        })
 
-    return {
-      reset() {
-        transformedCount = 0
-      },
-      register(id: string) {
-        transformedCount++
-        if (shouldLogInfo) {
-          if (!tty) {
-            if (!hasTransformed) {
-              config.logger.info(`transforming...`)
+        return {
+          reset() {
+            transformedCount = 0
+          },
+          register(id: string) {
+            transformedCount++
+            if (!tty) {
+              if (!hasTransformed) {
+                config.logger.info(`transforming...`)
+              }
+            } else {
+              if (id.includes(`?`)) return
+              logTransform(id)
             }
-          } else {
-            if (id.includes(`?`)) return
-            logTransform(id)
-          }
-          hasTransformed = true
-        }
-      },
-      log() {
-        if (shouldLogInfo) {
-          if (tty) {
-            clearLine()
-          }
-          environment.logger.info(
-            `${colors.green(`✓`)} ${transformedCount} modules transformed.`,
-          )
+            hasTransformed = true
+          },
+          log() {
+            if (tty) {
+              clearLine()
+            }
+            environment.logger.info(
+              `${colors.green(`✓`)} ${transformedCount} modules transformed.`,
+            )
+          },
         }
-      },
-    }
-  })
+      })
+    : undefined
 
   const chunksReporter = perEnvironmentState((environment: Environment) => {
@@ -278,15 +276,19 @@ export function buildReporterPlugin(config: ResolvedConfig): Plugin {
     perEnvironmentStartEndDuringDev: true,
 
-    transform(_, id) {
-      modulesReporter(this).register(id)
-    },
+    ...(modulesReporter
+      ? {
+          transform(_, id) {
+            modulesReporter(this).register(id)
+          },
 
-    buildStart() {
-      modulesReporter(this).reset()
-    },
+          buildStart() {
+            modulesReporter(this).reset()
+          },
 
-    buildEnd() {
-      modulesReporter(this).log()
-    },
+          buildEnd() {
+            modulesReporter(this).log()
+          },
+        }
+      : {}),
 
     renderStart() {
```

## Item 211

Commit subject: refactor: change TTD persistence to iDB (#10662)
File: `packages/excalidraw/components/TTDDialog/hooks/useChatManagement.ts` (excalidraw/excalidraw)

```diff
diff --git a/packages/excalidraw/components/TTDDialog/hooks/useChatManagement.ts b/packages/excalidraw/components/TTDDialog/hooks/useChatManagement.ts
index fb563ce..beba3e3 100644
--- a/packages/excalidraw/components/TTDDialog/hooks/useChatManagement.ts
+++ b/packages/excalidraw/components/TTDDialog/hooks/useChatManagement.ts
@@ -1,3 +1,3 @@
-import { useState } from "react";
+import { useCallback, useState } from "react";
 
 import { useAtom, useSetAtom } from "../../../editor-jotai";
@@ -9,15 +9,49 @@ import { useTTDChatStorage } from "../useTTDChatStorage";
 import { getLastAssistantMessage } from "../utils/chat";
 
-import type { SavedChat } from "../types";
+import type { SavedChat, TTDPersistenceAdapter } from "../types";
 
-export const useChatManagement = () => {
+interface UseChatManagementProps {
+  persistenceAdapter: TTDPersistenceAdapter;
+}
+
+export const useChatManagement = ({
+  persistenceAdapter,
+}: UseChatManagementProps) => {
   const setError = useSetAtom(errorAtom);
   const [chatHistory, setChatHistory] = useAtom(chatHistoryAtom);
   const [isMenuOpen, setIsMenuOpen] = useState(false);
 
-  const { restoreChat, deleteChat, createNewChatId } = useTTDChatStorage();
-
-  const resetChatState = () => {
-    const newSessionId = createNewChatId();
+  const { restoreChat, deleteChat, createNewChatId } = useTTDChatStorage({
+    persistenceAdapter,
+  });
+
+  const applyChatToState = useCallback(
+    (chat: SavedChat) => {
+      const restoredMessages = chat.messages.map((msg) => ({
+        ...msg,
+        timestamp:
+          msg.timestamp instanceof Date
+            ? msg.timestamp
+            : new Date(msg.timestamp),
+      }));
+
+      const history = {
+        id: chat.id,
+        messages: restoredMessages,
+        currentPrompt: "",
+      };
+
+      const lastAssistantMsg = getLastAssistantMessage(history);
+
+      setError(
+        lastAssistantMsg?.error ? new Error(lastAssistantMsg?.error) : null,
+      );
+      setChatHistory(history);
+    },
+    [setError, setChatHistory],
+  );
+
+  const resetChatState = useCallback(async () => {
+    const newSessionId = await createNewChatId();
     setChatHistory({
       id: newSessionId,
@@ -26,62 +60,47 @@ export const useChatManagement = () => {
     });
     setError(null);
-  };
-
-  const applyChatToState = (chat: SavedChat) => {
-    const restoredMessages = chat.messages.map((msg) => ({
-      ...msg,
-      timestamp:
-        msg.timestamp instanceof Date ? msg.timestamp : new Date(msg.timestamp),
-    }));
-
-    const history = {
-      id: chat.id,
-      messages: restoredMessages,
-      currentPrompt: "",
-    };
-
-    const lastAssistantMsg = getLastAssistantMessage(history);
-
-    setError(
-      lastAssistantMsg?.error ? new Error(lastAssistantMsg?.error) : null,
-    );
-    setChatHistory(history);
-  };
-
-  const onRestoreChat = (chat: SavedChat) => {
-    const restoredChat = restoreChat(chat);
-    applyChatToState(restoredChat);
-
-    setIsMenuOpen(false);
-  };
-
-  const handleDeleteChat = (chatId: string, event: React.MouseEvent) => {
-    event.stopPropagation();
-
-    const isDeletingActiveChat = chatId === chatHistory.id;
-    const updatedChats = deleteChat(chatId);
-
-    if (isDeletingActiveChat) {
-      if (updatedChats.length > 0) {
-        const nextChat = updatedChats[0];
-        applyChatToState(nextChat);
-      } else {
-        resetChatState();
+  }, [createNewChatId, setChatHistory, setError]);
+
+  const onRestoreChat = useCallback(
+    (chat: SavedChat) => {
+      const restoredChat = restoreChat(chat);
+      applyChatToState(restoredChat);
+
+      setIsMenuOpen(false);
+    },
+    [restoreChat, applyChatToState],
+  );
+
+  const handleDeleteChat = useCallback(
+    async (chatId: string, event: React.MouseEvent) => {
+      event.stopPropagation();
+
+      const isDeletingActiveChat = chatId === chatHistory.id;
+      const updatedChats = await deleteChat(chatId);
+
+      if (isDeletingActiveChat) {
+        if (updatedChats.length > 0) {
+          const nextChat = updatedChats[0];
+          applyChatToState(nextChat);
+        } else {
+          await resetChatState();
+        }
       }
-    }
-  };
+    },
+    [chatHistory.id, deleteChat, applyChatToState, resetChatState],
+  );
 
-  const handleNewChat = () => {
-    resetChatState();
+  const handleNewChat = useCallback(async () => {
+    await resetChatState();
     setIsMenuOpen(false);
-  };
+  }, [resetChatState]);
 
-  const handleMenuToggle = () => {
+  const handleMenuToggle = useCallback(() => {
     setIsMenuOpen((prev) => !prev);
-  };
+  }, []);
 
-  const handleMenuClose = () => {
+  const handleMenuClose = useCallback(() => {
     setIsMenuOpen(false);
(diff cut at 160 lines)
```

## Item 212

Commit subject: refactor(sql-orm-client): stream the mutation include read-back
File: `packages/3-extensions/sql-orm-client/src/collection-dispatch.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/sql-orm-client/src/collection-dispatch.ts b/packages/3-extensions/sql-orm-client/src/collection-dispatch.ts
index 77e9c207ee..5827dc7d3d 100644
--- a/packages/3-extensions/sql-orm-client/src/collection-dispatch.ts
+++ b/packages/3-extensions/sql-orm-client/src/collection-dispatch.ts
@@ -171,5 +171,5 @@ function dispatchWithIncludes<Row>(options: {
  * its snapshot before issuing the DELETE (see `collection.ts`).
  */
-export async function reloadMutationRowsByIdentities<Row>(options: {
+export function reloadMutationRowsByIdentities<Row>(options: {
   contract: Contract<SqlStorage>;
   runtime: CollectionContext<Contract<SqlStorage>>['runtime'];
@@ -179,9 +179,9 @@ export async function reloadMutationRowsByIdentities<Row>(options: {
   selectedFields: readonly string[] | undefined;
   includes: readonly IncludeExpr[];
-}): Promise<Row[]> {
+}): AsyncIterableResult<Row> {
   const { contract, runtime, tableName, modelName, identityRows, selectedFields, includes } =
     options;
   if (identityRows.length === 0) {
-    return [];
+    return emptyResult<Row>();
   }
 
@@ -195,5 +195,5 @@ export async function reloadMutationRowsByIdentities<Row>(options: {
   const identityFilter = buildIdentityInFilter(contract, tableName, identityColumns, identityRows);
   if (!identityFilter) {
-    return [];
+    return emptyResult<Row>();
   }
 
@@ -209,7 +209,14 @@ export async function reloadMutationRowsByIdentities<Row>(options: {
     tableName,
     modelName,
-  }).toArray();
+  });
+}
+
+function emptyResult<Row>(): AsyncIterableResult<Row> {
+  return new AsyncIterableResult((async function* (): AsyncGenerator<Row, void, unknown> {})());
 }
 
+// Identity values come straight from the mutation's `RETURNING`, so they
+// are unique by construction — no JS-side dedup; the database evaluates
+// the `IN` list (or the composite-key `OR` of equality tuples) directly.
 function buildIdentityInFilter(
   contract: Contract<SqlStorage>,
@@ -218,10 +225,9 @@ function buildIdentityInFilter(
   identityRows: readonly Record<string, unknown>[],
 ): AnyExpression | undefined {
-  if (identityColumns.length === 1) {
-    const column = identityColumns[0]!;
-    const values = uniqueByKey(
-      identityRows.map((row) => row[column]).filter((value) => value !== undefined),
-      (value) => identityValueKey(value),
-    );
+  const [singleColumn, ...rest] = identityColumns;
+  if (singleColumn !== undefined && rest.length === 0) {
+    const values = identityRows
+      .map((row) => row[singleColumn])
+      .filter((value) => value !== undefined);
     if (values.length === 0) {
       return undefined;
@@ -229,52 +235,21 @@ function buildIdentityInFilter(
     return bindWhereExpr(
       contract,
-      BinaryExpr.in(ColumnRef.of(tableName, column), ListExpression.fromValues(values)),
+      BinaryExpr.in(ColumnRef.of(tableName, singleColumn), ListExpression.fromValues(values)),
     );
   }
 
-  const tuples: AnyExpression[] = [];
-  const seen = new Set<string>();
-  for (const row of identityRows) {
-    const key = identityKey(row, identityColumns);
-    if (seen.has(key)) {
-      continue;
-    }
-    seen.add(key);
-    tuples.push(
-      AndExpr.of(
-        identityColumns.map((column) =>
-          BinaryExpr.eq(ColumnRef.of(tableName, column), LiteralExpr.of(row[column])),
-        ),
-      ),
-    );
-  }
-  if (tuples.length === 0) {
+  if (identityRows.length === 0) {
     return undefined;
   }
+  const tuples = identityRows.map((row) =>
+    AndExpr.of(
+      identityColumns.map((column) =>
+        BinaryExpr.eq(ColumnRef.of(tableName, column), LiteralExpr.of(row[column])),
+      ),
+    ),
+  );
   return bindWhereExpr(contract, OrExpr.of(tuples));
 }
 
-function uniqueByKey<T>(values: readonly T[], keyOf: (value: T) => string): T[] {
-  const seen = new Set<string>();
-  const result: T[] = [];
-  for (const value of values) {
-    const key = keyOf(value);
-    if (seen.has(key)) {
-      continue;
-    }
-    seen.add(key);
-    result.push(value);
-  }
-  return result;
-}
-
-function identityKey(row: Record<string, unknown>, identityColumns: readonly string[]): string {
-  return JSON.stringify(identityColumns.map((column) => identityValueKey(row[column])));
-}
-
-function identityValueKey(value: unknown): string {
-  return typeof value === 'bigint' ? `bigint:${value.toString()}` : JSON.stringify(value ?? null);
-}
-
 /**
  * Decode a single-query include payload from a parent row's raw cell
```

## Item 213

Commit subject: Refactor GTM implementation to support google tag gateway (#81011)
File: `packages/third-parties/src/types/google.ts` (vercel/next.js)

```diff
diff --git a/packages/third-parties/src/types/google.ts b/packages/third-parties/src/types/google.ts
index 808d60cc63..31d600c12d 100644
--- a/packages/third-parties/src/types/google.ts
+++ b/packages/third-parties/src/types/google.ts
@@ -13,7 +13,5 @@ type JSONValue =
   | { [key: string]: JSONValue }
 
-export type GTMParams = {
-  gtmId: string
-  gtmScriptUrl?: string
+type GTMParamsBaseParams = {
   dataLayer?: { [key: string]: JSONValue }
   dataLayerName?: string
@@ -23,4 +21,16 @@ export type GTMParams = {
 }
 
+type GTMParamsWithId = GTMParamsBaseParams & {
+  gtmId: string
+  gtmScriptUrl?: string
+}
+
+type GTMParamsWithScriptUrl = GTMParamsBaseParams & {
+  gtmId?: string
+  gtmScriptUrl: string
+}
+
+export type GTMParams = GTMParamsWithId | GTMParamsWithScriptUrl
+
 export type GAParams = {
   gaId: string
```

## Item 214

Commit subject: refactor(ui): consolidate project config metadata derivation (#10943)
File: `packages/ui/client/utils/task.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/ui/client/utils/task.ts b/packages/ui/client/utils/task.ts
index ac23e6e1..c91b46d3 100644
--- a/packages/ui/client/utils/task.ts
+++ b/packages/ui/client/utils/task.ts
@@ -1,3 +1,3 @@
-import type { RunnerTask, RunnerTestSuite } from 'vitest'
+import type { RunnerTask, RunnerTestSuite, SerializedRootConfig } from 'vitest'
 import { isDark } from '~/composables'
 
@@ -146,5 +146,5 @@ export function getBadgeNameColor(name: string | undefined, transparent = false)
 }
 
-export function getBadgeTextColor(color: string) {
+function getBadgeTextColor(color: string) {
   switch (color) {
     case 'blue':
@@ -162,2 +162,23 @@ export function getBadgeTextColor(color: string) {
   }
 }
+
+export function getProjectConfigByName(
+  // TODO: config shouldn't be partial in valid app lifetime. rework later.
+  config: Partial<SerializedRootConfig>,
+  projectName: string | undefined,
+) {
+  return config.projects?.find(project => project.name === projectName)
+}
+
+export function getProjectBadgeStyle(
+  config: Partial<SerializedRootConfig>,
+  projectName: string | undefined,
+) {
+  const backgroundColor = getProjectConfigByName(config, projectName)?.color
+    ?? getBadgeNameColor(projectName)
+
+  return {
+    backgroundColor,
+    color: getBadgeTextColor(backgroundColor),
+  }
+}
```

## Item 215

Commit subject: refactor(retail-store): replace objectIdEq and db.raw with ORM ergonomics
File: `examples/retail-store/src/data/orders.ts` (prisma/prisma)

```diff
diff --git a/examples/retail-store/src/data/orders.ts b/examples/retail-store/src/data/orders.ts
index a05d93d535..f0b00bb7af 100644
--- a/examples/retail-store/src/data/orders.ts
+++ b/examples/retail-store/src/data/orders.ts
@@ -1,16 +1,14 @@
 import type { Db } from '../db';
-import { collectFirstResult } from './execute-raw';
-import { objectIdEq, rawObjectIdFilter } from './object-id-filter';
 
 export function getUserOrders(db: Db, userId: string) {
-  return db.orm.orders.where(objectIdEq('userId', userId)).all();
+  return db.orm.orders.where({ userId }).all();
 }
 
 export function getOrderById(db: Db, id: string) {
-  return db.orm.orders.where(objectIdEq('_id', id)).first();
+  return db.orm.orders.where({ _id: id }).first();
 }
 
 export function getOrderWithUser(db: Db, id: string) {
-  return db.orm.orders.include('user').where(objectIdEq('_id', id)).first();
+  return db.orm.orders.include('user').where({ _id: id }).first();
 }
 
@@ -42,16 +40,12 @@ export function createOrder(
 
 export function deleteOrder(db: Db, id: string) {
-  return db.orm.orders.where(objectIdEq('_id', id)).delete();
+  return db.orm.orders.where({ _id: id }).delete();
 }
 
-export async function updateOrderStatus(
+export function updateOrderStatus(
   db: Db,
   orderId: string,
   entry: { status: string; timestamp: Date },
 ) {
-  const plan = db.raw
-    .collection('orders')
-    .findOneAndUpdate(rawObjectIdFilter('_id', orderId), { $push: { statusHistory: entry } })
-    .build();
-  return collectFirstResult<Record<string, unknown>>(db, plan);
+  return db.orm.orders.where({ _id: orderId }).update((u) => [u.statusHistory.push(entry)]);
 }
```

## Item 216

Commit subject: Benchmark simplification (#42408)
File: `benchmark_v2/framework/benchmark_runner.py` (huggingface/transformers)

```diff
diff --git a/benchmark_v2/framework/benchmark_runner.py b/benchmark_v2/framework/benchmark_runner.py
index 10db95635..ed47d0b25 100644
--- a/benchmark_v2/framework/benchmark_runner.py
+++ b/benchmark_v2/framework/benchmark_runner.py
@@ -11,4 +11,5 @@ from queue import Queue
 from typing import Any
 
+import numpy as np
 import torch
 from datasets import Dataset
@@ -209,8 +210,9 @@ class BenchmarkRunner:
 
             # Quick validation: try one measurement first to see if this scenario works
-            generate_fn = self.time_generate_batch if config.continuous_batching else self.time_generate
             flush_memory()
-            e2e_latency, token_generation_times, shape_and_decoded_output, gpu_metrics = generate_fn(
-                max_new_tokens=1, gpu_monitor=None
+            e2e_latency, timestamps, shape_and_decoded_output, gpu_metrics = self.time_generate(
+                max_new_tokens=config.num_tokens_to_generate,
+                use_continuous_batching=config.continuous_batching,
+                gpu_monitor=None,
             )
             if e2e_latency < 0:
@@ -221,5 +223,9 @@ class BenchmarkRunner:
             self.logger.info(f"Warming up with {config.warmup_iterations} iterations...")
             for _ in trange(config.warmup_iterations, desc="Warmup"):
-                _ = generate_fn(max_new_tokens=config.num_tokens_to_generate)
+                _ = self.time_generate(
+                    max_new_tokens=config.num_tokens_to_generate,
+                    use_continuous_batching=config.continuous_batching,
+                    gpu_monitor=None,
+                )
             self.logger.info("Warmup over.")
 
@@ -228,9 +234,10 @@ class BenchmarkRunner:
             self.logger.info(f"Benchmarking with {config.measurement_iterations} iterations.")
             for _ in trange(config.measurement_iterations, desc="Benchmarking"):
-                e2e_latency, token_generation_times, shape_and_decoded_output, gpu_metrics = generate_fn(
+                e2e_latency, timestamps, shape_and_decoded_output, gpu_metrics = self.time_generate(
                     max_new_tokens=config.num_tokens_to_generate,
+                    use_continuous_batching=config.continuous_batching,
                     gpu_monitor=(GPUMonitor(logger=self.logger) if config.gpu_monitoring else None),
                 )
-                result.accumulate(e2e_latency, token_generation_times, shape_and_decoded_output, gpu_metrics)
+                result.accumulate(e2e_latency, timestamps, shape_and_decoded_output, gpu_metrics)
             self.logger.info("Benchmarking done. Cleaning up.")
 
@@ -250,73 +257,48 @@ class BenchmarkRunner:
             }
 
-    # TODO: refactor `generate_batch` to handle streaming so we can use it here
-    def time_generate_batch(
-        self,
-        max_new_tokens: int,
-        gpu_monitor: GPUMonitor | None = None,
-    ) -> tuple[float, list[float], str, GPURawMetrics | None]:
-        if gpu_monitor is not None:
-            gpu_monitor.start()
-        # Prepare inputs
-        inputs = self.inputs["input_ids"].tolist()
-        timestamps = []
-        last_result_generated_tokens = None
-        wall_time_0 = time.perf_counter()
-        # We disable prefix sharing because all prompts are the same
-        with self.model.continuous_batching_context_manager(allow_prefix_sharing=False) as manager:
-            manager.add_requests(inputs, max_new_tokens=max_new_tokens, streaming=True)
-            unfinished_requests = len(inputs)
-            while unfinished_requests > 0:
-                # NOTE: I don't like having the extra if stmt here, but hopefully won't degrade perf too much
-                result = manager.get_result()
-                if result is not None:
-                    timestamps.append(time.perf_counter() - wall_time_0)  # FIXME: the timestamps are wrong
-                    if result.is_finished():
-                        last_result_generated_tokens = result.generated_tokens
-                        unfinished_requests -= 1
-                elif not manager.is_running():
-                    raise RuntimeError("Generation thread exited unexpectedly")
-        # Post-processing
-        wall_time_1 = time.perf_counter()
-        e2e_latency = wall_time_1 - wall_time_0
-        gpu_metrics = gpu_monitor.stop_and_collect() if gpu_monitor is not None else None
-        decoded_output = self.tokenizer.decode(last_result_generated_tokens, skip_special_tokens=True)
-        shape_and_decoded_output = f"{(1, len(last_result_generated_tokens))} | {decoded_output}"
-        return e2e_latency, timestamps, shape_and_decoded_output, gpu_metrics
-
     def time_generate(
         self,
         max_new_tokens: int,
+        use_continuous_batching: bool = False,
         gpu_monitor: GPUMonitor | None = None,
     ) -> tuple[float, list[float], str, GPURawMetrics | None]:
-        """Time the latency of a call to model.generate() with the given (inputs) and (max_new_tokens)."""
         # Prepare gpu monitoring if needed
         if gpu_monitor is not None:
             gpu_monitor.start()
-        # Prepare streamer
-        streamer = BenchmarkStreamer()
+
         # Generate and time
-        wall_time_0 = time.perf_counter()
-        outputs = self.model.generate(
-            **self.inputs,
-            max_new_tokens=max_new_tokens,
-            streamer=streamer,
-        )
+        if use_continuous_batching:
+            inputs = self.inputs["input_ids"].tolist()
+            wall_time_0 = time.perf_counter()
+            results = self.model.generate_batch(inputs, allow_prefix_sharing=False, record_timestamps=True)
+        else:
+            streamer = BenchmarkStreamer()
+            wall_time_0 = time.perf_counter()
+            results = self.model.generate(**self.inputs, streamer=streamer)
+
         wall_time_1 = time.perf_counter()
-        # Stop gpu monitoring if needed
         gpu_metrics = gpu_monitor.stop_and_collect() if gpu_monitor is not None else None
-        # Check if generation had the right number of tokens
+
+        # Retrieve timestamps and results in a way that allows similar post-processing
         input_tokens = self.inputs["input_ids"].size(-1)
-        batch_size, output_tokens = outputs.shape
-        new_tokens = output_tokens - input_tokens
-        if new_tokens != max_new_tokens:
-            raise RuntimeError(f"Generated {new_tokens} tokens, expected {max_new_tokens}")
+        if use_continuous_batching:
+            timestamps = [result.timestamps for result in results.values()]
+            results = torch.tensor([result.generated_tokens for result in results.values()])
+        else:
+            timestamps = [streamer.timestamps[1:]]  # skip the first timestamp because it's the input tokens
+            results = results[:, input_tokens:]
+
+        # Check if generation had the right number of tokens
+        if results.size(-1) != max_new_tokens:
+            raise RuntimeError(f"Generated {results.size(-1)} tokens, expected {max_new_tokens}")
+
         # Decode outputs
-        decoded_output = self.tokenizer.decode(outputs[0, input_tokens:], skip_special_tokens=True)
-        shape_and_decoded_output = f"{tuple(outputs.shape)} | {decoded_output}"
-        # Compute intermediate quantities
+        decoded_output = self.tokenizer.decode(results[0], skip_special_tokens=True)
+        shape_and_decoded_output = f"{tuple(results.shape)} | {decoded_output}"
+
+        # Compute metrics
         e2e_latency = wall_time_1 - wall_time_0
-        token_generation_times = [t - wall_time_0 for t in streamer.timestamps[1:]]
-        return e2e_latency, token_generation_times, shape_and_decoded_output, gpu_metrics
+        timestamps = torch.tensor(timestamps).sub(wall_time_0).tolist()
+        return e2e_latency, timestamps, shape_and_decoded_output, gpu_metrics
 
     def profile_generate(self, num_tokens_to_profile: int, config_name: str) -> None:
@@ -432,35 +414,37 @@ class BenchmarkRunner:
             )
 
+        api = HfApi()
         n_results = len(results)
-        self.logger.info(f"Pushing {n_results} results to: {dataset_id}")
-        rows = []
-        for cfg_hash, entry in results.items():
-            row = {
(diff cut at 160 lines)
```

## Item 217

Commit subject: refactor(codec-registry): tighten descriptor-registry typesafety and dispatch fallback
File: `packages/1-framework/1-core/framework-components/src/shared/codec-types.ts` (prisma/prisma)

```diff
diff --git a/packages/1-framework/1-core/framework-components/src/shared/codec-types.ts b/packages/1-framework/1-core/framework-components/src/shared/codec-types.ts
index de9182d6cc..e21bbd9605 100644
--- a/packages/1-framework/1-core/framework-components/src/shared/codec-types.ts
+++ b/packages/1-framework/1-core/framework-components/src/shared/codec-types.ts
@@ -14,4 +14,10 @@ export type CodecTrait =
    * trait gates the `extractValidator` cast from structurally-typed
    * `unknown` to a typed validator view.
+   *
+   * Retirement target. The unified `CodecDescriptor` model moves
+   * validation into the resolved codec's `decode` body; the parallel
+   * `JsonSchemaValidatorRegistry` (and this trait alongside it) retires
+   * under TML-2357 (T3.5.12). Per-library JSON extensions like
+   * `@prisma-next/extension-arktype-json` already follow the new pattern.
    */
   | 'json-validator';
@@ -197,7 +203,9 @@ export interface CodecDescriptor<P = void> {
 
 /**
- * Standard Schema validator for `void` params. Accepts any input and
- * returns `undefined`. Used by the framework-supplied non-parameterized
- * descriptor synthesizer.
+ * Standard Schema validator for `void` params. Accepts only `undefined`
+ * (or absent input); rejects any other value so a contract that tries to
+ * thread `typeParams` through a non-parameterized codec id fails fast at
+ * the JSON boundary instead of silently coercing the value away. Used by
+ * the framework-supplied non-parameterized descriptor synthesizer.
  */
 export const voidParamsSchema: StandardSchemaV1<void> = {
@@ -205,5 +213,14 @@ export const voidParamsSchema: StandardSchemaV1<void> = {
     version: 1,
     vendor: 'prisma-next',
-    validate: () => ({ value: undefined }),
+    validate: (input) =>
+      input === undefined
+        ? { value: undefined }
+        : {
+            issues: [
+              {
+                message: 'unexpected typeParams for non-parameterized codec (void params expected)',
+              },
+            ],
+          },
   },
 };
```

## Item 218

Commit subject: refactor: merge `src/node/publicUtils.ts` to `src/node/index.ts` (#20086)
File: `packages/vite/src/node/index.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/index.ts b/packages/vite/src/node/index.ts
index c9752c22..e45d4c81 100644
--- a/packages/vite/src/node/index.ts
+++ b/packages/vite/src/node/index.ts
@@ -50,5 +50,30 @@ export { ssrTransform as moduleRunnerTransform } from './ssr/ssrTransform'
 export type { ModuleRunnerTransformOptions } from './ssr/ssrTransform'
 
-export * from './publicUtils'
+export {
+  VERSION as version,
+  DEFAULT_CLIENT_CONDITIONS as defaultClientConditions,
+  DEFAULT_CLIENT_MAIN_FIELDS as defaultClientMainFields,
+  DEFAULT_SERVER_CONDITIONS as defaultServerConditions,
+  DEFAULT_SERVER_MAIN_FIELDS as defaultServerMainFields,
+  defaultAllowedOrigins,
+} from './constants'
+export { version as esbuildVersion } from 'esbuild'
+export {
+  normalizePath,
+  mergeConfig,
+  mergeAlias,
+  createFilter,
+  isCSSRequest,
+  rollupVersion,
+} from './utils'
+export { send } from './server/send'
+export { createLogger } from './logger'
+export { searchForWorkspaceRoot } from './server/searchRoot'
+
+export {
+  isFileServingAllowed,
+  isFileLoadingAllowed,
+} from './server/middlewares/static'
+export { loadEnv, resolveEnvPrefix } from './env'
 
 // additional types
```

## Item 219

Commit subject: refactor: remove `experimental.enableNativePlugin: 'resolver'` (#21510)
File: `packages/vite/src/node/plugins/index.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/plugins/index.ts b/packages/vite/src/node/plugins/index.ts
index b3948df9..8cc6d89d 100644
--- a/packages/vite/src/node/plugins/index.ts
+++ b/packages/vite/src/node/plugins/index.ts
@@ -10,5 +10,5 @@ import {
 import { watchPackageDataPlugin } from '../packages'
 import { jsonPlugin } from './json'
-import { oxcResolvePlugin, resolvePlugin } from './resolve'
+import { oxcResolvePlugin } from './resolve'
 import { optimizedDepsPlugin } from './optimizedDeps'
 import { importAnalysisPlugin } from './importAnalysis'
@@ -48,5 +48,4 @@ export async function resolvePlugins(
     : { pre: [], post: [] }
   const { modulePreload } = config.build
-  const enableNativePlugin = config.nativePluginEnabledLevel >= 0
   const enableNativePluginV1 = config.nativePluginEnabledLevel >= 1
 
@@ -77,31 +76,19 @@ export async function resolvePlugins(
       ? modulePreloadPolyfillPlugin(config)
       : null,
-    ...(enableNativePlugin
-      ? oxcResolvePlugin(
-          {
-            root: config.root,
-            isProduction: config.isProduction,
-            isBuild,
-            packageCache: config.packageCache,
-            asSrc: true,
-            optimizeDeps: true,
-            externalize: true,
-            legacyInconsistentCjsInterop: config.legacy?.inconsistentCjsInterop,
-          },
-          isWorker
-            ? { ...config, consumer: 'client', optimizeDepsPluginNames: [] }
-            : undefined,
-        )
-      : [
-          resolvePlugin({
-            root: config.root,
-            isProduction: config.isProduction,
-            isBuild,
-            packageCache: config.packageCache,
-            asSrc: true,
-            optimizeDeps: true,
-            externalize: true,
-          }),
-        ]),
+    ...oxcResolvePlugin(
+      {
+        root: config.root,
+        isProduction: config.isProduction,
+        isBuild,
+        packageCache: config.packageCache,
+        asSrc: true,
+        optimizeDeps: true,
+        externalize: true,
+        legacyInconsistentCjsInterop: config.legacy?.inconsistentCjsInterop,
+      },
+      isWorker
+        ? { ...config, consumer: 'client', optimizeDepsPluginNames: [] }
+        : undefined,
+    ),
     htmlInlineProxyPlugin(config),
     cssPlugin(config),
```

## Item 220

Commit subject: Refactor: Navigate and refresh simultaneously (#86747)
File: `packages/next/src/client/components/router-reducer/reducers/navigate-reducer.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/client/components/router-reducer/reducers/navigate-reducer.ts b/packages/next/src/client/components/router-reducer/reducers/navigate-reducer.ts
index 3dd2239d62..8afaa1c40a 100644
--- a/packages/next/src/client/components/router-reducer/reducers/navigate-reducer.ts
+++ b/packages/next/src/client/components/router-reducer/reducers/navigate-reducer.ts
@@ -81,9 +81,19 @@ export function handleNavigationResult(
       return handleExternalUrl(state, mutable, newUrl, pendingPush)
     }
-    case NavigationResultTag.NoOp: {
-      // The server responded with no change to the current page. However, if
-      // the URL changed, we still need to update that.
-      const newCanonicalUrl = result.data.canonicalUrl
-      mutable.canonicalUrl = newCanonicalUrl
+    case NavigationResultTag.Success: {
+      // Received a new result.
+      mutable.cache = result.data.cacheNode
+      mutable.patchedTree = result.data.flightRouterState
+      mutable.renderedSearch = result.data.renderedSearch
+      mutable.canonicalUrl = result.data.canonicalUrl
+      // TODO: During a refresh, we don't set the `scrollableSegments`. There's
+      // some confusing and subtle logic in `handleMutable` that decides what
+      // to do when `shouldScroll` is set but `scrollableSegments` is not. I'm
+      // not convinced it's totally coherent but the tests assert on this
+      // particular behavior so I've ported the logic as-is from the previous
+      // router implementation, for now.
+      mutable.scrollableSegments = result.data.scrollableSegments ?? undefined
+      mutable.shouldScroll = result.data.shouldScroll
+      mutable.hashFragment = result.data.hash
 
       // Check if the only thing that changed was the hash fragment.
@@ -107,21 +117,4 @@ export function handleNavigationResult(
       return handleMutable(state, mutable)
     }
-    case NavigationResultTag.Success: {
-      // Received a new result.
-      mutable.cache = result.data.cacheNode
-      mutable.patchedTree = result.data.flightRouterState
-      mutable.renderedSearch = result.data.renderedSearch
-      mutable.canonicalUrl = result.data.canonicalUrl
-      // TODO: During a refresh, we don't set the `scrollableSegments`. There's
-      // some confusing and subtle logic in `handleMutable` that decides what
-      // to do when `shouldScroll` is set but `scrollableSegments` is not. I'm
-      // not convinced it's totally coherent but the tests assert on this
-      // particular behavior so I've ported the logic as-is from the previous
-      // router implementation, for now.
-      mutable.scrollableSegments = result.data.scrollableSegments ?? undefined
-      mutable.shouldScroll = result.data.shouldScroll
-      mutable.hashFragment = result.data.hash
-      return handleMutable(state, mutable)
-    }
     case NavigationResultTag.Async: {
       return result.data.then(
```

## Item 221

Commit subject: refactor({examples,integrations}): replace the deprecated 'prefetchQuery' with 'query' (#12425)
File: `integrations/react-next-16/app/page.tsx` (TanStack/query)

```diff
diff --git a/integrations/react-next-16/app/page.tsx b/integrations/react-next-16/app/page.tsx
index 6752ff737..72626bf76 100644
--- a/integrations/react-next-16/app/page.tsx
+++ b/integrations/react-next-16/app/page.tsx
@@ -1,5 +1,5 @@
 import { headers } from 'next/headers'
 import React from 'react'
-import { HydrationBoundary, dehydrate } from '@tanstack/react-query'
+import { HydrationBoundary, dehydrate, noop } from '@tanstack/react-query'
 import { Temporal } from '@js-temporal/polyfill'
 import { ClientComponent } from './client-component'
@@ -10,20 +10,22 @@ export default function Home() {
   const queryClient = makeQueryClient()
 
-  queryClient.prefetchQuery({
-    queryKey: ['data'],
-    queryFn: async () => {
-      const { count } = await (
-        await fetch('http://localhost:3000/count', {
-          headers: await headers(),
-        })
-      ).json()
+  queryClient
+    .query({
+      queryKey: ['data'],
+      queryFn: async () => {
+        const { count } = await (
+          await fetch('http://localhost:3000/count', {
+            headers: await headers(),
+          })
+        ).json()
 
-      return {
-        text: 'data from server',
-        date: Temporal.PlainDate.from('2024-01-01'),
-        count,
-      }
-    },
-  })
+        return {
+          text: 'data from server',
+          date: Temporal.PlainDate.from('2024-01-01'),
+          count,
+        }
+      },
+    })
+    .catch(noop)
 
   const state = dehydrate(queryClient)
```

## Item 222

Commit subject: [CB] Refactor: extract common scheduling logic into Scheduler base class (#43237)
File: `src/transformers/generation/continuous_batching/scheduler.py` (huggingface/transformers)

```diff
diff --git a/src/transformers/generation/continuous_batching/scheduler.py b/src/transformers/generation/continuous_batching/scheduler.py
index 189e3b487..ed0ab5305 100644
--- a/src/transformers/generation/continuous_batching/scheduler.py
+++ b/src/transformers/generation/continuous_batching/scheduler.py
@@ -56,5 +56,5 @@ class Scheduler(ABC):
 
     @abstractmethod
-    def schedule_batch(self, token_budget: int, cache_budget: int) -> list[RequestState]:
+    def schedule_batch(self, token_budget: int, cache_budget: int) -> list[RequestState] | None:
         """Schedules requests for the next batch based on available token and cache budgets. This method selects which
         requests should be processed in the current batch, considering the budgets and the scheduler's prioritization
@@ -190,46 +190,25 @@ class Scheduler(ABC):
             state.tokens_to_process = request_tokens[:token_budget]
 
+    def _process_candidates(
+        self,
+        candidates: list[RequestState],
+        token_budget: int,
+        cache_budget: int,
+        request_ids_to_remove_from_waiting: set[str],
+        safety_margin: float = 0.0,
+    ) -> tuple[list[RequestState], bool]:
+        """Schedules candidate requests for the current batch.
 
-# TODO: further common-ize the two classes
-@attach_tracer()
-class FIFOScheduler(Scheduler):
-    """This scheduler processes requests in the order they arrive, meaning decoding requests has priority over
-    prefilling requests. Additionally, it includes a safety margin mechanism to prevent cache exhaustion. By default,
-    when 80% of the cache is full, new requests will not be scheduled to prioritize decoding active requests."""
-
-    def __init__(self, cache: PagedAttentionCache, retain_cache_on_finish: bool = False, safety_margin: float = 0.2):
-        """Initializes the FIFO scheduler. The safety margin is the percentage of free blocks under which we stop
-        scheduling new prefill requests, so safety_margin = 0.1 means that when there is less than 10% of free blocks,
-        or equivalently when more than 90% of blocks are already allocated, we stop scheduling new prefill requests.
+        This method contains the common logic shared by all schedulers: it checks token and cache budgets, allocates
+        cache blocks if needed, updates request states, and tracks which waiting requests should be removed from the
+        waiting queue.
         """
-        super().__init__(cache, retain_cache_on_finish)
-        self.safety_margin = safety_margin
-
-    @traced
-    def schedule_batch(self, token_budget: int, cache_budget: int) -> list[RequestState] | None:
-        priority_states: list[RequestState] = []
-        second_priority_states: list[RequestState] = []
         scheduled_requests = []
-
-        for state in self.active_requests.values():
-            if state.status == RequestStatus.DECODING:
-                priority_states.append(state)
-            if state.status in [RequestStatus.SPLIT_PENDING_REMAINDER, RequestStatus.PREFILLING_SPLIT]:
-                second_priority_states.append(state)
-
-        # Add waiting requests to second priority
-        if not self.block_new_requests:
-            for req_id in self.waiting_requests_order:
-                second_priority_states.append(self.waiting_requests[req_id])
-
-        candidates = priority_states + second_priority_states
-        request_ids_to_remove_from_waiting = set()
-        safety_margins = self.safety_margin * self.cache.num_blocks
-
         one_allocation_failed = False
+        safety_margins = safety_margin * self.cache.num_blocks
 
         for state in candidates:
-            # If we are out the safety margin, we only accept decoding requests or the first prefill request
             num_free_blocks = self.cache.get_num_free_blocks()
+            # If we are out the safety margin, we only accept decoding requests or the first prefill request
             outside_safety_margin = num_free_blocks < safety_margins
             if outside_safety_margin and scheduled_requests and state.status != RequestStatus.DECODING:
@@ -257,6 +236,6 @@ class FIFOScheduler(Scheduler):
             if not allocation_successful:
                 one_allocation_failed = True
-                # If we have reached a request that was waiting, all subsequent requests are also waiting, and will need
-                # allocation as well. So if there is no more free blocks, we can safely break out of the loop.
+                # If we reached a waiting request and the cache is full, all subsequent waiting requests will need
+                # allocation as well, so we can safely break out of the scheduling loop.
                 if num_free_blocks == 0 and state.request_id in self.waiting_requests:
                     logger.info(f"Breaking mid-loop for request {state.request_id} because the cache is full")
@@ -290,9 +269,57 @@ class FIFOScheduler(Scheduler):
                 break
 
-        # We remove waiting requests before checking requests were scheduled, because there might have been prefill matches
+        return scheduled_requests, one_allocation_failed
+
+    def _cleanup_waiting_queue(self, request_ids_to_remove_from_waiting: set[str]) -> None:
+        """Removes processed requests from the waiting queue order."""
         self.waiting_requests_order = deque(
             [req_id for req_id in self.waiting_requests_order if req_id not in request_ids_to_remove_from_waiting]
         )
 
+
+# TODO: further common-ize the two classes
+@attach_tracer()
+class FIFOScheduler(Scheduler):
+    """This scheduler processes requests in the order they arrive, meaning decoding requests has priority over
+    prefilling requests. Additionally, it includes a safety margin mechanism to prevent cache exhaustion. By default,
+    when 80% of the cache is full, new requests will not be scheduled to prioritize decoding active requests."""
+
+    def __init__(self, cache: PagedAttentionCache, retain_cache_on_finish: bool = False, safety_margin: float = 0.2):
+        """Initializes the FIFO scheduler. The safety margin is the percentage of free blocks under which we stop
+        scheduling new prefill requests, so safety_margin = 0.1 means that when there is less than 10% of free blocks,
+        or equivalently when more than 90% of blocks are already allocated, we stop scheduling new prefill requests.
+        """
+        super().__init__(cache, retain_cache_on_finish)
+        self.safety_margin = safety_margin
+
+    @traced
+    def schedule_batch(self, token_budget: int, cache_budget: int) -> list[RequestState] | None:
+        priority_states: list[RequestState] = []
+        second_priority_states: list[RequestState] = []
+
+        for state in self.active_requests.values():
+            if state.status == RequestStatus.DECODING:
+                priority_states.append(state)
+            if state.status in [RequestStatus.SPLIT_PENDING_REMAINDER, RequestStatus.PREFILLING_SPLIT]:
+                second_priority_states.append(state)
+
+        # Add waiting requests to second priority
+        if not self.block_new_requests:
+            for req_id in self.waiting_requests_order:
+                second_priority_states.append(self.waiting_requests[req_id])
+
+        candidates = priority_states + second_priority_states
+        request_ids_to_remove_from_waiting = set()
+        scheduled_requests, one_allocation_failed = self._process_candidates(
+            candidates,
+            token_budget,
+            cache_budget,
+            request_ids_to_remove_from_waiting,
+            safety_margin=self.safety_margin,
+        )
+
+        # We remove waiting requests before checking requests were scheduled, because there might have been prefill matches
+        self._cleanup_waiting_queue(request_ids_to_remove_from_waiting)
+
         # If no requests were scheduled and the cache is full, we signal it by returning None
         if not scheduled_requests and one_allocation_failed:
@@ -314,5 +341,4 @@ class PrefillFirstScheduler(Scheduler):
         priority_states: list[RequestState] = []
         second_priority_states: list[RequestState] = []
-        scheduled_requests = []
 
         for state in self.active_requests.values():
@@ -330,60 +356,14 @@ class PrefillFirstScheduler(Scheduler):
         candidates = priority_states + second_priority_states
         request_ids_to_remove_from_waiting = set()
-        one_allocation_failed = False
-
-        for state in candidates:
-            # Check cache budget
-            cache_needed = state.current_len()
-            cache_needed = (
-                cache_needed if self.cache_budget_module is None else cache_needed % self.cache_budget_module
-            )
-            if cache_budget < cache_needed:
-                continue
-
(diff cut at 160 lines)
```

## Item 223

Commit subject: refactor: eliminate silent no-op writes in cart and order data layer
File: `examples/retail-store/src/data/orders.ts` (prisma/prisma)

```diff
diff --git a/examples/retail-store/src/data/orders.ts b/examples/retail-store/src/data/orders.ts
index 398f5d69ce..0116ac2bc7 100644
--- a/examples/retail-store/src/data/orders.ts
+++ b/examples/retail-store/src/data/orders.ts
@@ -1,5 +1,5 @@
 import { ObjectId } from 'mongodb';
 import type { Db } from '../db';
-import { executeRaw } from './execute-raw';
+import { collectFirstResult } from './execute-raw';
 import { objectIdEq } from './object-id-filter';
 
@@ -53,6 +53,6 @@ export async function updateOrderStatus(
   const plan = db.raw
     .collection('orders')
-    .updateOne({ _id: new ObjectId(orderId) }, { $push: { statusHistory: entry } })
+    .findOneAndUpdate({ _id: new ObjectId(orderId) }, { $push: { statusHistory: entry } })
     .build();
-  await executeRaw(db, plan);
+  return collectFirstResult<Record<string, unknown>>(db, plan);
 }
```

## Item 224

Commit subject: refactor: replace Accessor<T> wth FunctionedParams<T> (#8535)
File: `packages/solid-query/src/queryOptions.ts` (TanStack/query)

```diff
diff --git a/packages/solid-query/src/queryOptions.ts b/packages/solid-query/src/queryOptions.ts
index 8663883b7..06ee764f9 100644
--- a/packages/solid-query/src/queryOptions.ts
+++ b/packages/solid-query/src/queryOptions.ts
@@ -1,4 +1,5 @@
 import type { DataTag, DefaultError, QueryKey } from '@tanstack/query-core'
-import type { FunctionedParams, SolidQueryOptions } from './types'
+import type { SolidQueryOptions } from './types'
+import type { Accessor } from 'solid-js'
 
 export type UndefinedInitialDataOptions<
@@ -7,5 +8,5 @@ export type UndefinedInitialDataOptions<
   TData = TQueryFnData,
   TQueryKey extends QueryKey = QueryKey,
-> = FunctionedParams<
+> = Accessor<
   SolidQueryOptions<TQueryFnData, TError, TData, TQueryKey> & {
     initialData?: undefined
@@ -18,5 +19,5 @@ export type DefinedInitialDataOptions<
   TData = TQueryFnData,
   TQueryKey extends QueryKey = QueryKey,
-> = FunctionedParams<
+> = Accessor<
   SolidQueryOptions<TQueryFnData, TError, TData, TQueryKey> & {
     initialData: TQueryFnData | (() => TQueryFnData)
```

## Item 225

Commit subject: refactor(examples/react/{basic,basic-graphql-request,eslint-legacy,nextjs,nextjs-suspense-streaming}): inline custom hooks that only wrap 'useQuery' or 'useSuspenseQuery' (#12377)
File: `examples/react/basic-graphql-request/src/index.tsx` (TanStack/query)

```diff
diff --git a/examples/react/basic-graphql-request/src/index.tsx b/examples/react/basic-graphql-request/src/index.tsx
index 9f24de0b4..5da61e93b 100644
--- a/examples/react/basic-graphql-request/src/index.tsx
+++ b/examples/react/basic-graphql-request/src/index.tsx
@@ -37,8 +37,4 @@ function App() {
 }
 
-function usePosts() {
-  return useQuery(postsQueries.list())
-}
-
 function Posts({
   setPostId,
@@ -47,5 +43,5 @@ function Posts({
 }) {
   const queryClient = useQueryClient()
-  const { status, data, error, isFetching } = usePosts()
+  const { status, data, error, isFetching } = useQuery(postsQueries.list())
 
   return (
@@ -91,8 +87,4 @@ function Posts({
 }
 
-function usePost(postId: string) {
-  return useQuery(postsQueries.detail(postId))
-}
-
 function Post({
   postId,
@@ -102,5 +94,7 @@ function Post({
   setPostId: React.Dispatch<React.SetStateAction<string | null>>
 }) {
-  const { status, data, error, isFetching } = usePost(postId)
+  const { status, data, error, isFetching } = useQuery(
+    postsQueries.detail(postId),
+  )
 
   return (
```

## Item 226

Commit subject: refactor(snapshot): unify review update with `SnapshotState` update (#11790)
File: `packages/vitest/src/node/snapshot-review.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/vitest/src/node/snapshot-review.ts b/packages/vitest/src/node/snapshot-review.ts
index 6f6bf08b..1d3677b4 100644
--- a/packages/vitest/src/node/snapshot-review.ts
+++ b/packages/vitest/src/node/snapshot-review.ts
@@ -12,22 +12,15 @@ import { relative } from 'pathe'
 import c from 'tinyrainbow'
 import { isCancelAction } from '../utils/stdin'
-import { getTests, isSnapshotMatchError } from '../utils/tasks'
+import { getTests } from '../utils/tasks'
 import { formatProjectName, getCols } from './reporters/renderers/utils'
 
 type Frame = NonNullable<TestError['stacks']>[number]
-interface ReviewableSnapshotBase {
-  error: Required<Pick<TestError, 'actual' | 'diff'>>
+interface ReviewableSnapshot {
+  error: Required<Pick<TestError, 'diff'>>
+  errorMeta: MatchMeta
   test: Test
   project: TestProject
   frame: Frame | null
 }
-interface ReviewableSnapshotInline extends ReviewableSnapshotBase {
-  errorMeta: Extract<MatchMeta, { kind: 'inline' }>
-  frame: Frame
-}
-interface ReviewableSnapshotExternal extends ReviewableSnapshotBase {
-  errorMeta: Extract<MatchMeta, { kind: 'file' | 'raw' }>
-}
-type ReviewableSnapshot = ReviewableSnapshotInline | ReviewableSnapshotExternal
 type UpdateTypes = 'approved' | 'rejected'
 type Update = SnapshotUpdate & {
@@ -105,50 +98,5 @@ abstract class SnapshotReviewer {
   #review: Review = async (render) => {
     for (const [index, snapshot] of this.snapshots.entries()) {
-      const { error, errorMeta, test } = snapshot
-      const snapshotContent =
-        errorMeta.kind === 'raw'
-          ? error.actual
-          : (errorMeta.renderedContent ??
-            (error.actual!.includes('\n') ? `\n${error.actual}\n` : error.actual))
-      let update: Update
-
-      switch (errorMeta.kind) {
-        case 'inline': {
-          const { frame } = snapshot as ReviewableSnapshotInline
-
-          update = {
-            type: 'inline',
-            file: frame.file,
-            line: frame.line,
-            column: frame.column - 1,
-            testId: test.id,
-            assertionName: errorMeta.assertionName,
-            snapshot: snapshotContent,
-            meta: { test },
-          }
-          break
-        }
-
-        case 'file': {
-          update = {
-            type: 'file',
-            file: errorMeta.file,
-            key: errorMeta.key,
-            snapshot: snapshotContent,
-            meta: { test },
-          }
-          break
-        }
-
-        case 'raw': {
-          update = {
-            type: 'raw',
-            file: errorMeta.file,
-            snapshot: snapshotContent,
-            meta: { test },
-          }
-          break
-        }
-      }
+      const update: Update = { ...snapshot.errorMeta.update, meta: { test: snapshot.test } }
 
       await render(
@@ -223,33 +171,20 @@ abstract class SnapshotReviewer {
 function getReviewableSnapshot(
   error: TestError,
-):
-  | Omit<ReviewableSnapshotInline, 'project' | 'test'>
-  | Omit<ReviewableSnapshotExternal, 'project' | 'test'>
-  | null {
-  const frame = error.stacks?.[0] ?? null
+): Omit<ReviewableSnapshot, 'project' | 'test'> | null {
   const errorMeta = error.__vitest_error_context__?.meta
 
-  if (
-    isSnapshotMatchError(error) &&
-    typeof error.actual === 'string' &&
-    typeof error.diff === 'string' &&
-    errorMeta &&
-    Reflect.get(errorMeta, 'type') === 'snapshot'
-  ) {
-    const matchMeta = errorMeta as ReviewableSnapshot['errorMeta']
-
-    if (matchMeta.kind === 'inline' && frame === null) {
-      return null
-    }
+  if (typeof error.diff !== 'string' || !isMatchMeta(errorMeta)) {
+    return null
+  }
 
-    // TS cannot narrow down the type even tho we guard inline snapshots with `null` frames
-    return {
-      error: error as ReviewableSnapshot['error'],
-      errorMeta: matchMeta,
-      frame,
-    } as ReturnType<typeof getReviewableSnapshot>
+  return {
+    error: { diff: error.diff },
+    errorMeta,
+    frame: error.stacks?.[0] ?? null,
   }
+}
 
-  return null
+function isMatchMeta(meta: object | undefined): meta is MatchMeta {
+  return meta !== undefined && Reflect.get(meta, 'type') === 'snapshot' && 'update' in meta
 }
 
@@ -312,4 +247,8 @@ export class NodeSnapshotReviewer extends SnapshotReviewer {
           reject,
         ) => {
+          const { update } = errorMeta
+          // undo `column--` from `SnapshotState` to match the error's stack frame
+          const source = update.type === 'inline' ? { ...update, column: update.column + 1 } : frame
+
           this.ctx.logger.clearFullScreen()
 
@@ -318,11 +257,11 @@ export class NodeSnapshotReviewer extends SnapshotReviewer {
               c.bold(`Reviewing [${c.yellow(`${stats.index + 1}/${stats.length}`)}]`) +
                 (project.name ? ` ${formatProjectName(project, ':')}` : ':'),
-              frame &&
+              source &&
                 `Source: ${c.cyan(
-                  `${relative(project.config.root, frame.file)}${c.dim(`:${frame.line}:${frame.column}`)}`,
+                  `${relative(project.config.root, source.file)}${c.dim(`:${source.line}:${source.column}`)}`,
                 )} ${c.dim(`(${test.fullTestName})`)}`,
               `Snapshot: ${c.yellow(errorMeta.key)}`,
-              errorMeta.kind !== 'inline' &&
-                `Snapshot file: ${c.cyan(relative(project.config.root, errorMeta.file))}`,
+              update.type !== 'inline' &&
+                `Snapshot file: ${c.cyan(relative(project.config.root, update.file))}`,
               formatDiff(error.diff),
               REVIEW_KEYS_HELP,
```

## Item 227

Commit subject: refactor(postgres): delegate enum hydration via discriminator-keyed registry
File: `packages/3-targets/3-targets/postgres/src/core/postgres-contract-serializer.ts` (prisma/prisma)

```diff
diff --git a/packages/3-targets/3-targets/postgres/src/core/postgres-contract-serializer.ts b/packages/3-targets/3-targets/postgres/src/core/postgres-contract-serializer.ts
index 26da4f67ae..14d8e5f75c 100644
--- a/packages/3-targets/3-targets/postgres/src/core/postgres-contract-serializer.ts
+++ b/packages/3-targets/3-targets/postgres/src/core/postgres-contract-serializer.ts
@@ -2,5 +2,5 @@ import type { Contract } from '@prisma-next/contract/types';
 import {
   SqlContractSerializerBase,
-  type SqlNamespaceSlotHydrationFactory,
+  type SqlEntityHydrationFactory,
 } from '@prisma-next/family-sql/ir';
 import {
@@ -13,9 +13,8 @@ import {
   UNBOUND_NAMESPACE_ID,
 } from '@prisma-next/framework-components/ir';
-import {
-  type SqlNamespaceTablesInput,
-  type SqlStorage,
+import type {
+  SqlNamespaceTablesInput,
+  SqlStorage,
   StorageTable,
-  type StorageTableInput,
 } from '@prisma-next/sql-contract/types';
 import type { JsonObject } from '@prisma-next/utils/json';
@@ -26,24 +25,22 @@ import { isPostgresSchema, PostgresSchema } from './postgres-schema';
 
 /**
- * Walks a pack's entity-type namespace tree and emits the
- * `storageSlotKey`-keyed maps the family base consumes — one map of
- * hydrators, one map of validator-schema fragments. Only descriptors
- * that declared a `storageSlotKey` participate in either map; the
- * corresponding `hydrate` / `validatorSchema` field is the seam.
+ * Walks a pack's entity-type namespace tree and emits the maps the
+ * family base consumes — hydrators and validator-schema fragments, both
+ * keyed by the descriptor's `discriminator`.
  */
 function collectEntityRegistryContributions(namespace: AuthoringEntityTypeNamespace): {
-  readonly slotRegistry: ReadonlyMap<string, SqlNamespaceSlotHydrationFactory>;
+  readonly entityTypeRegistry: ReadonlyMap<string, SqlEntityHydrationFactory>;
   readonly validatorFragments: ReadonlyMap<string, Type<unknown>>;
 } {
-  const slotRegistry = new Map<string, SqlNamespaceSlotHydrationFactory>();
+  const entityTypeRegistry = new Map<string, SqlEntityHydrationFactory>();
   const validatorFragments = new Map<string, Type<unknown>>();
   const walk = (node: AuthoringEntityTypeNamespace): void => {
     for (const value of Object.values(node)) {
       if (isAuthoringEntityTypeDescriptor(value)) {
-        if (value.storageSlotKey !== undefined && value.hydrate !== undefined) {
-          slotRegistry.set(value.storageSlotKey, value.hydrate);
+        if (value.hydrate !== undefined) {
+          entityTypeRegistry.set(value.discriminator, value.hydrate as SqlEntityHydrationFactory);
         }
-        if (value.storageSlotKey !== undefined && value.validatorSchema !== undefined) {
-          validatorFragments.set(value.storageSlotKey, value.validatorSchema);
+        if (value.validatorSchema !== undefined) {
+          validatorFragments.set(value.discriminator, value.validatorSchema);
         }
         continue;
@@ -55,23 +52,13 @@ function collectEntityRegistryContributions(namespace: AuthoringEntityTypeNamesp
   };
   walk(namespace);
-  return { slotRegistry, validatorFragments };
+  return { entityTypeRegistry, validatorFragments };
 }
 
 export class PostgresContractSerializer extends SqlContractSerializerBase<Contract<SqlStorage>> {
   constructor() {
-    // Postgres has no storage-level codec-alias entities — the
-    // `storage.types` codec-triple slot is empty for Postgres
-    // contracts — so the kind-keyed entity registry stays empty.
-    // Per-namespace entity hydration and validation are derived from
-    // the pack's authoring contributions: every descriptor that
-    // declared a `storageSlotKey` + `hydrate` / `validatorSchema`
-    // wires its slot through the family-base registry. Slot key
-    // currently `'types'` (matches the slot enum entries flow through
-    // today); renames to `'postgresEnums'` when the storage shape
-    // migration lands — the registry surface stays identical.
-    const { slotRegistry, validatorFragments } = collectEntityRegistryContributions(
+    const { entityTypeRegistry, validatorFragments } = collectEntityRegistryContributions(
       postgresAuthoringEntityTypes,
     );
-    super(new Map(), slotRegistry, validatorFragments);
+    super(entityTypeRegistry, validatorFragments);
   }
 
@@ -83,19 +70,10 @@ export class PostgresContractSerializer extends SqlContractSerializerBase<Contra
       return raw;
     }
-    const obj = raw as {
-      id?: string;
-      tables?: Record<string, unknown>;
-      types?: Record<string, unknown>;
+    const hydrated = super.hydrateSqlNamespaceEntry(nsId, raw) as {
+      id: string;
+      tables: Readonly<Record<string, StorageTable>>;
+      types?: Readonly<Record<string, PostgresEnumType>>;
     };
-    const id = obj.id ?? nsId;
-    const tables = Object.fromEntries(
-      Object.entries(obj.tables ?? {}).map(([tableName, table]) => [
-        tableName,
-        table instanceof StorageTable ? table : new StorageTable(table as StorageTableInput),
-      ]),
-    );
-    const hydratedNsTypes = this.hydrateNamespaceSlot('types', obj) as
-      | Record<string, PostgresEnumType>
-      | undefined;
+    const { id, tables, types: hydratedNsTypes } = hydrated;
 
     const emptyTables = Object.keys(tables).length === 0;
```

## Item 228

Commit subject: refactor(examples/lit/ssr): replace the 'satisfies CreateQueryOptions' annotation with 'queryOptions' (#11987)
File: `examples/lit/ssr/src/api.ts` (TanStack/query)

```diff
diff --git a/examples/lit/ssr/src/api.ts b/examples/lit/ssr/src/api.ts
index 513cb871a..60391f887 100644
--- a/examples/lit/ssr/src/api.ts
+++ b/examples/lit/ssr/src/api.ts
@@ -1,3 +1,3 @@
-import type { CreateQueryOptions } from '@tanstack/lit-query'
+import { queryOptions } from '@tanstack/lit-query'
 
 export const DATA_QUERY_KEY = ['ssr-example-data'] as const
@@ -50,5 +50,5 @@ async function readJson<TResponse>(response: Response): Promise<TResponse> {
 
 export function createDataQueryOptions(apiBaseUrl = '') {
-  return {
+  return queryOptions({
     queryKey: [...DATA_QUERY_KEY, apiBaseUrl] as const,
     queryFn: async ({ signal }) => {
@@ -60,10 +60,4 @@ export function createDataQueryOptions(apiBaseUrl = '') {
     retry: false,
     staleTime: QUERY_STALE_TIME,
-  } satisfies CreateQueryOptions<
-    DataResponse,
-    Error,
-    DataResponse,
-    DataResponse,
-    readonly [...typeof DATA_QUERY_KEY, string]
-  >
+  })
 }
```

## Item 229

Commit subject: chore(infra): further docs build cleanup (#33057)
File: `docs/api_reference/conf.py` (langchain-ai/langchain)

```diff
diff --git a/docs/api_reference/conf.py b/docs/api_reference/conf.py
index 1c50d89da..995c20223 100644
--- a/docs/api_reference/conf.py
+++ b/docs/api_reference/conf.py
@@ -1,6 +1,4 @@
 """Configuration file for the Sphinx documentation builder."""
 
-# Configuration file for the Sphinx documentation builder.
-#
 # This file only contains a selection of the most common options. For a full
 # list see the documentation:
@@ -21,14 +19,16 @@ from docutils.statemachine import StringList
 from sphinx.util.docutils import SphinxDirective
 
-# If extensions (or modules to document with autodoc) are in another directory,
-# add these directories to sys.path here. If the directory is relative to the
-# documentation root, use os.path.abspath to make it absolute, like shown here.
-
+# Add paths to Python import system so Sphinx can import LangChain modules
+# This allows autodoc to introspect and document the actual code
 _DIR = Path(__file__).parent.absolute()
-sys.path.insert(0, os.path.abspath("."))
-sys.path.insert(0, os.path.abspath("../../libs/langchain"))
+sys.path.insert(0, os.path.abspath("."))  # Current directory
+sys.path.insert(0, os.path.abspath("../../libs/langchain"))  # LangChain main package
 
+# Load package metadata from pyproject.toml (for version info, etc.)
 with (_DIR.parents[1] / "libs" / "langchain" / "pyproject.toml").open("r") as f:
     data = toml.load(f)
+
+# Load mapping of classes to example notebooks for backlinking
+# This file is generated by scripts that scan our tutorial/example notebooks
 with (_DIR / "guide_imports.json").open("r") as f:
     imported_classes = json.load(f)
@@ -87,4 +87,5 @@ class Beta(BaseAdmonition):
 
 def setup(app):
+    """Register custom directives and hooks with Sphinx."""
     app.add_directive("example_links", ExampleLinksDirective)
     app.add_directive("beta", Beta)
@@ -259,5 +260,18 @@ html_css_files = ["css/custom.css"]
 html_use_index = False
 
-myst_enable_extensions = ["colon_fence"]
+myst_enable_extensions = [
+    "colon_fence",  # ::: directive blocks (existing prior to LangGraph support)
+    # LangGraph compatibility extensions added for consolidation
+    # TODO: check for presence of each in LangGraph and only enable if needed
+    # "deflist",  # Definition lists
+    # "tasklist",  # - [ ] checkboxes (common in examples)
+    # "attrs_inline",  # {.class} inline attributes (MkDocs style)
+    # "attrs_block",  # Block-level attributes
+    # "substitution",  # Variable substitution
+    # "linkify",  # Auto-link URLs in text
+    # Math extensions (uncomment if LangGraph uses mathematical notation)
+    # "dollarmath",     # $ math $ inline math
+    # "amsmath",        # Advanced math environments
+]
 
 # generate autosummary even if no references
@@ -269,9 +283,9 @@ html_copy_source = False
 html_show_sourcelink = False
 
+googleanalytics_id = "G-9B66JQQH2F"
+
 # Set canonical URL from the Read the Docs Domain
 html_baseurl = os.environ.get("READTHEDOCS_CANONICAL_URL", "")
 
-googleanalytics_id = "G-9B66JQQH2F"
-
 # Tell Jinja2 templates the build is running on Read the Docs
 if os.environ.get("READTHEDOCS", "") == "True":
```

## Item 230

Commit subject: refactor: word changed from DAG to Dag in airflow-core/src/airflow/api (#66200)
File: `airflow-core/src/airflow/api/common/delete_dag.py` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/api/common/delete_dag.py b/airflow-core/src/airflow/api/common/delete_dag.py
index cf72aac4c3..91cd387e3a 100644
--- a/airflow-core/src/airflow/api/common/delete_dag.py
+++ b/airflow-core/src/airflow/api/common/delete_dag.py
@@ -16,5 +16,5 @@
 # specific language governing permissions and limitations
 # under the License.
-"""Delete DAGs APIs."""
+"""Delete Dags APIs."""
 
 from __future__ import annotations
@@ -44,7 +44,7 @@ log = logging.getLogger(__name__)
 def delete_dag(dag_id: str, keep_records_in_log: bool = True, session: Session = NEW_SESSION) -> int:
     """
-    Delete a DAG by a dag_id.
+    Delete a Dag by a dag_id.
 
-    :param dag_id: the dag_id of the DAG to delete
+    :param dag_id: the dag_id of the Dag to delete
     :param keep_records_in_log: whether keep records of the given dag_id
         in the Log table in the backend database (for reasons like auditing).
@@ -53,5 +53,5 @@ def delete_dag(dag_id: str, keep_records_in_log: bool = True, session: Session =
     :return count of deleted dags
     """
-    log.info("Deleting DAG: %s", dag_id)
+    log.info("Deleting Dag: %s", dag_id)
     running_tis = session.scalar(
         select(models.TaskInstance.state)
@@ -81,5 +81,5 @@ def delete_dag(dag_id: str, keep_records_in_log: bool = True, session: Session =
             count += cursor_result.rowcount
 
-    # Delete entries in Import Errors table for a deleted DAG
+    # Delete entries in Import Errors table for a deleted Dag
     # This handles the case when the dag_id is changed in the file
     session.execute(
```

## Item 231

Commit subject: refactor(extension-pgvector,extension-postgis): migrate contract.ts to postgres facade
File: `packages/3-extensions/pgvector/src/contract.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/pgvector/src/contract.ts b/packages/3-extensions/pgvector/src/contract.ts
index a9752c08bf..a4992452a8 100644
--- a/packages/3-extensions/pgvector/src/contract.ts
+++ b/packages/3-extensions/pgvector/src/contract.ts
@@ -42,27 +42,19 @@
  */
 
-import sqlFamily from '@prisma-next/family-sql/pack';
-import { defineContract } from '@prisma-next/sql-contract-ts/contract-builder';
-import postgresPack from '@prisma-next/target-postgres/pack';
+import { defineContract } from '@prisma-next/postgres/contract-builder';
 import { VECTOR_CODEC_ID } from './core/constants';
 import { PGVECTOR_NATIVE_TYPE } from './core/contract-space-constants';
 
-export const contract = defineContract(
-  {
-    family: sqlFamily,
-    target: postgresPack,
-  },
-  () => ({
-    types: {
-      [PGVECTOR_NATIVE_TYPE]: {
-        kind: 'codec-instance',
-        codecId: VECTOR_CODEC_ID,
-        nativeType: PGVECTOR_NATIVE_TYPE,
-        typeParams: {},
-      },
+export const contract = defineContract({}, () => ({
+  types: {
+    [PGVECTOR_NATIVE_TYPE]: {
+      kind: 'codec-instance',
+      codecId: VECTOR_CODEC_ID,
+      nativeType: PGVECTOR_NATIVE_TYPE,
+      typeParams: {},
     },
-    models: {},
-  }),
-);
+  },
+  models: {},
+}));
 
 export default contract;
```

## Item 232

Commit subject: refactor(examples/angular/{pagination,infinite-query-with-max-pages}): move the data layer into 'services/projects' with a query factory (#12373)
File: `examples/angular/infinite-query-with-max-pages/src/app/components/example.component.ts` (TanStack/query)

```diff
diff --git a/examples/angular/infinite-query-with-max-pages/src/app/components/example.component.ts b/examples/angular/infinite-query-with-max-pages/src/app/components/example.component.ts
index e52aa27fb..711dc97bb 100644
--- a/examples/angular/infinite-query-with-max-pages/src/app/components/example.component.ts
+++ b/examples/angular/infinite-query-with-max-pages/src/app/components/example.component.ts
@@ -6,7 +6,6 @@ import {
 } from '@angular/core'
 import { injectInfiniteQuery } from '@tanstack/angular-query-experimental'
-import { lastValueFrom } from 'rxjs'
 import { ProjectStyleDirective } from '../directives/project-style.directive'
-import { ProjectsService } from '../services/projects.service'
+import { ProjectsQueries } from '../services/projects/queries'
 
 @Component({
@@ -17,14 +16,8 @@ import { ProjectsService } from '../services/projects.service'
 })
 export class ExampleComponent {
-  readonly projectsService = inject(ProjectsService)
+  readonly #projectsQueries = inject(ProjectsQueries)
 
   readonly query = injectInfiniteQuery(() => ({
-    queryKey: ['projects'],
-    queryFn: ({ pageParam }) => {
-      return lastValueFrom(this.projectsService.getProjects(pageParam))
-    },
-    initialPageParam: 0,
-    getPreviousPageParam: (firstPage) => firstPage.previousId ?? undefined,
-    getNextPageParam: (lastPage) => lastPage.nextId ?? undefined,
+    ...this.#projectsQueries.list(),
     maxPages: 3,
   }))
```

## Item 233

Commit subject: refactor(examples/react/{basic,basic-graphql-request,eslint-legacy,nextjs,nextjs-suspense-streaming}): inline custom hooks that only wrap 'useQuery' or 'useSuspenseQuery' (#12377)
File: `examples/react/eslint-legacy/src/index.tsx` (TanStack/query)

```diff
diff --git a/examples/react/eslint-legacy/src/index.tsx b/examples/react/eslint-legacy/src/index.tsx
index 9ddea366c..062a7fc9c 100644
--- a/examples/react/eslint-legacy/src/index.tsx
+++ b/examples/react/eslint-legacy/src/index.tsx
@@ -24,14 +24,4 @@ type Post = {
 }
 
-function usePosts() {
-  return useQuery({
-    queryKey: ['posts'],
-    queryFn: async (): Promise<Array<Post>> => {
-      const response = await fetch('https://jsonplaceholder.typicode.com/posts')
-      return await response.json()
-    },
-  })
-}
-
 function Posts({
   setPostId,
@@ -40,5 +30,11 @@ function Posts({
 }) {
   const queryClient = useQueryClient()
-  const { status, data, error, isFetching } = usePosts()
+  const { status, data, error, isFetching } = useQuery({
+    queryKey: ['posts'],
+    queryFn: async (): Promise<Array<Post>> => {
+      const response = await fetch('https://jsonplaceholder.typicode.com/posts')
+      return await response.json()
+    },
+  })
 
   return (
@@ -89,12 +85,4 @@ const getPostById = async (id: number): Promise<Post> => {
 }
 
-function usePost(postId: number) {
-  return useQuery({
-    queryKey: ['post', postId],
-    queryFn: () => getPostById(postId),
-    enabled: !!postId,
-  })
-}
-
 function Post({
   postId,
@@ -104,5 +92,9 @@ function Post({
   setPostId: React.Dispatch<React.SetStateAction<number>>
 }) {
-  const { status, data, error, isFetching } = usePost(postId)
+  const { status, data, error, isFetching } = useQuery({
+    queryKey: ['post', postId],
+    queryFn: () => getPostById(postId),
+    enabled: !!postId,
+  })
 
   return (
```

## Item 234

Commit subject: refactor: extract getPositionalArgument and parseQuotedStringLiteral to psl-parser
File: `packages/2-mongo-family/2-authoring/contract-psl/src/psl-helpers.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo-family/2-authoring/contract-psl/src/psl-helpers.ts b/packages/2-mongo-family/2-authoring/contract-psl/src/psl-helpers.ts
index 9515c8d3c4..d493256eaf 100644
--- a/packages/2-mongo-family/2-authoring/contract-psl/src/psl-helpers.ts
+++ b/packages/2-mongo-family/2-authoring/contract-psl/src/psl-helpers.ts
@@ -1,3 +1,6 @@
 import type { PslAttribute, PslAttributeArgument } from '@prisma-next/psl-parser';
+import { getPositionalArgument, parseQuotedStringLiteral } from '@prisma-next/psl-parser';
+
+export { getPositionalArgument, parseQuotedStringLiteral };
 
 export function lowerFirst(value: string): string {
@@ -65,16 +68,4 @@ function parseFieldList(value: string): readonly string[] {
 }
 
-export function getPositionalArgument(attribute: PslAttribute, index = 0): string | undefined {
-  const entries = attribute.args.filter((arg) => arg.kind === 'positional');
-  return entries[index]?.value;
-}
-
-export function parseQuotedStringLiteral(value: string): string | undefined {
-  const trimmed = value.trim();
-  const match = trimmed.match(/^(['"])(.*)\1$/);
-  if (!match) return undefined;
-  return match[2] ?? '';
-}
-
 function stripQuotes(value: string): string {
   if (value.startsWith('"') && value.endsWith('"')) {
```

## Item 235

Commit subject: refactor(sql-runtime): clean up lints plugin variable aliases and type assertions
File: `packages/2-sql/5-runtime/src/plugins/lints.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/5-runtime/src/plugins/lints.ts b/packages/2-sql/5-runtime/src/plugins/lints.ts
index 1ad5112194..d772887b31 100644
--- a/packages/2-sql/5-runtime/src/plugins/lints.ts
+++ b/packages/2-sql/5-runtime/src/plugins/lints.ts
@@ -69,6 +69,5 @@ function evaluateAstLints(ast: QueryAst, meta: PlanMeta): LintFinding[] {
 
   if (ast instanceof DeleteAst) {
-    const deleteAst = ast;
-    if (deleteAst.where === undefined) {
+    if (ast.where === undefined) {
       findings.push({
         code: 'LINT.DELETE_WITHOUT_WHERE',
@@ -76,5 +75,5 @@ function evaluateAstLints(ast: QueryAst, meta: PlanMeta): LintFinding[] {
         message:
           'DELETE without WHERE clause blocks execution to prevent accidental full-table deletion',
-        details: { table: deleteAst.table.name },
+        details: { table: ast.table.name },
       });
     }
@@ -82,6 +81,5 @@ function evaluateAstLints(ast: QueryAst, meta: PlanMeta): LintFinding[] {
 
   if (ast instanceof UpdateAst) {
-    const updateAst = ast;
-    if (updateAst.where === undefined) {
+    if (ast.where === undefined) {
       findings.push({
         code: 'LINT.UPDATE_WITHOUT_WHERE',
@@ -89,5 +87,5 @@ function evaluateAstLints(ast: QueryAst, meta: PlanMeta): LintFinding[] {
         message:
           'UPDATE without WHERE clause blocks execution to prevent accidental full-table update',
-        details: { table: updateAst.table.name },
+        details: { table: ast.table.name },
       });
     }
@@ -95,7 +93,6 @@ function evaluateAstLints(ast: QueryAst, meta: PlanMeta): LintFinding[] {
 
   if (ast instanceof SelectAst) {
-    const selectAst = ast;
-    if (selectAst.limit === undefined) {
-      const table = getFromSourceTableDetail(selectAst.from);
+    if (ast.limit === undefined) {
+      const table = getFromSourceTableDetail(ast.from);
       findings.push({
         code: 'LINT.NO_LIMIT',
@@ -105,11 +102,9 @@ function evaluateAstLints(ast: QueryAst, meta: PlanMeta): LintFinding[] {
       });
     }
-    const hasSelectAllIntent =
-      selectAst.selectAllIntent !== undefined ||
-      (meta.annotations as { selectAllIntent?: unknown })?.selectAllIntent !== undefined;
-    if (hasSelectAllIntent) {
-      const table =
-        selectAst.selectAllIntent?.table ??
-        (meta.annotations as { selectAllIntent?: { table?: string } })?.selectAllIntent?.table;
+    const annotationIntent = meta.annotations?.['selectAllIntent'] as
+      | { table?: string }
+      | undefined;
+    if (ast.selectAllIntent !== undefined || annotationIntent !== undefined) {
+      const table = ast.selectAllIntent?.table ?? annotationIntent?.table;
       findings.push({
         code: 'LINT.SELECT_STAR',
```

## Item 236

Commit subject: refactor(target-postgres): move errorPostgresMigrationStackMissing into target-owned errors module
File: `packages/1-framework/1-core/errors/src/migration.ts` (prisma/prisma)

```diff
diff --git a/packages/1-framework/1-core/errors/src/migration.ts b/packages/1-framework/1-core/errors/src/migration.ts
index cf1eb19fac..69e798f825 100644
--- a/packages/1-framework/1-core/errors/src/migration.ts
+++ b/packages/1-framework/1-core/errors/src/migration.ts
@@ -132,30 +132,4 @@ export function errorMigrationTargetMismatch(options: {
 }
 
-/**
- * A `PostgresMigration` instance method that needs the materialized control
- * adapter (currently only `this.dataTransform(...)`) was invoked, but the
- * migration was constructed without a `ControlStack`. Concrete authoring
- * usage always goes through `runMigration`, which assembles a stack from
- * the loaded `prisma-next.config.ts`; reaching this error means a test
- * fixture or ad-hoc consumer instantiated `PostgresMigration` with the
- * no-arg form (legal for `operations` / `describe` introspection only).
- *
- * Distinct from `PN-MIG-2001` (placeholder not filled) and `PN-MIG-2005`
- * (data-transform query plan against wrong contract) because the missing
- * input is the stack itself, not the per-operation contract.
- */
-export function errorPostgresMigrationStackMissing(): CliStructuredError {
-  return new CliStructuredError(
-    '2007',
-    'PostgresMigration.dataTransform requires a control adapter',
-    {
-      domain: 'MIG',
-      why: 'PostgresMigration.dataTransform was invoked on an instance constructed without a ControlStack. The stored controlAdapter is undefined, so dataTransform cannot lower its query plan.',
-      fix: 'Construct the migration via `runMigration(import.meta.url, M)` (which assembles a ControlStack from the loaded prisma-next.config.ts), or pass a ControlStack containing a Postgres adapter to the migration constructor in test fixtures.',
-      meta: {},
-    },
-  );
-}
-
 /**
  * A `Migration.operations` getter returned a value that is not an array. Used
```

## Item 237

Commit subject: chore: simplify batch logic (#16838)
File: `packages/svelte/src/internal/client/dom/task.js` (sveltejs/svelte)

```diff
diff --git a/packages/svelte/src/internal/client/dom/task.js b/packages/svelte/src/internal/client/dom/task.js
index 1a47eee6..8c513614 100644
--- a/packages/svelte/src/internal/client/dom/task.js
+++ b/packages/svelte/src/internal/client/dom/task.js
@@ -11,8 +11,4 @@ function run_micro_tasks() {
 }
 
-export function has_pending_tasks() {
-	return micro_tasks.length > 0;
-}
-
 /**
  * @param {() => void} fn
@@ -41,5 +37,5 @@ export function queue_micro_task(fn) {
  */
 export function flush_tasks() {
-	if (micro_tasks.length > 0) {
+	while (micro_tasks.length > 0) {
 		run_micro_tasks();
 	}
```

## Item 238

Commit subject: Refs #31123 -- Simplified create_contentypes().
File: `django/contrib/contenttypes/management/__init__.py` (django/django)

```diff
diff --git a/django/contrib/contenttypes/management/__init__.py b/django/contrib/contenttypes/management/__init__.py
index 903b9ab1..929e44f3 100644
--- a/django/contrib/contenttypes/management/__init__.py
+++ b/django/contrib/contenttypes/management/__init__.py
@@ -90,18 +90,4 @@ def inject_rename_contenttypes_operations(
 
 
-def get_contenttypes_and_models(app_config, using, ContentType):
-    if not router.allow_migrate_model(using, ContentType):
-        return None, None
-
-    ContentType.objects.clear_cache()
-
-    content_types = {
-        ct.model: ct
-        for ct in ContentType.objects.using(using).filter(app_label=app_config.label)
-    }
-    app_models = {model._meta.model_name: model for model in app_config.get_models()}
-    return content_types, app_models
-
-
 def create_contenttypes(
     app_config,
@@ -118,28 +104,32 @@ def create_contenttypes(
         return
 
-    app_label = app_config.label
     try:
-        app_config = apps.get_app_config(app_label)
+        app_config = apps.get_app_config(app_config.label)
         ContentType = apps.get_model("contenttypes", "ContentType")
     except LookupError:
         return
 
-    content_types, app_models = get_contenttypes_and_models(
-        app_config, using, ContentType
-    )
+    if not router.allow_migrate_model(using, ContentType):
+        return
 
-    if not app_models:
+    all_model_names = {model._meta.model_name for model in app_config.get_models()}
+
+    if not all_model_names:
         return
 
+    ContentType.objects.clear_cache()
+
+    existing_model_names = set(
+        ContentType.objects.using(using)
+        .filter(app_label=app_config.label)
+        .values_list("model", flat=True)
+    )
+
     cts = [
-        ContentType(
-            app_label=app_label,
-            model=model_name,
-        )
-        for (model_name, model) in app_models.items()
-        if model_name not in content_types
+        ContentType(app_label=app_config.label, model=model_name)
+        for model_name in sorted(all_model_names - existing_model_names)
     ]
     ContentType.objects.using(using).bulk_create(cts)
     if verbosity >= 2:
         for ct in cts:
-            print("Adding content type '%s | %s'" % (ct.app_label, ct.model))
+            print(f"Adding content type '{ct.app_label} | {ct.model}'")
```

## Item 239

Commit subject: Refactored release script to support testing in isolation.
File: `scripts/do_django_release.py` (django/django)

```diff
diff --git a/scripts/do_django_release.py b/scripts/do_django_release.py
index 89292411..8f745014 100755
--- a/scripts/do_django_release.py
+++ b/scripts/do_django_release.py
@@ -14,20 +14,4 @@ import subprocess
 from datetime import date
 
-PGP_KEY_ID = os.getenv("PGP_KEY_ID")
-PGP_KEY_URL = os.getenv("PGP_KEY_URL")
-PGP_EMAIL = os.getenv("PGP_EMAIL")
-DEST_FOLDER = os.path.expanduser(os.getenv("DEST_FOLDER"))
-
-assert (
-    PGP_KEY_ID
-), "Missing PGP_KEY_ID: Set this env var to your PGP key ID (used for signing)."
-assert (
-    PGP_KEY_URL
-), "Missing PGP_KEY_URL: Set this env var to your PGP public key URL (for fetching)."
-assert DEST_FOLDER and os.path.exists(
-    DEST_FOLDER
-), "Missing DEST_FOLDER: Set this env var to the local path to place the artifacts."
-
-
 checksum_file_text = """This file contains MD5, SHA1, and SHA256 checksums for the
 source-code tarball and wheel files of Django {django_version}, released {release_date}.
@@ -94,140 +78,192 @@ def build_artifacts():
 
 
-def do_checksum(checksum_algo, release_file):
+def do_checksum(checksum_algo, release_file, dist_path):
     with open(os.path.join(dist_path, release_file), "rb") as f:
         return checksum_algo(f.read()).hexdigest()
 
 
-# Ensure the working directory is clean.
-subprocess.call(["git", "clean", "-fdx"])
-
-commit_hash = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
-
-django_repo_path = os.path.abspath(os.path.curdir)
-dist_path = os.path.join(django_repo_path, "dist")
-
-# Build release files.
-build_artifacts()
-release_files = os.listdir(dist_path)
-wheel_name = None
-tarball_name = None
-for f in release_files:
-    if f.endswith(".whl"):
-        wheel_name = f
-    if f.endswith(".tar.gz"):
-        tarball_name = f
-
-assert wheel_name is not None
-assert tarball_name is not None
-
-django_version = wheel_name.split("-")[1]
-django_major_version = ".".join(django_version.split(".")[:2])
-
-artifacts_path = os.path.join(os.path.expanduser(DEST_FOLDER), django_version)
-os.makedirs(artifacts_path, exist_ok=True)
-
-# Chop alpha/beta/rc suffix
-match = re.search("[abrc]", django_major_version)
-if match:
-    django_major_version = django_major_version[: match.start()]
-
-release_date = date.today().strftime("%B %-d, %Y")
-checksum_file_name = f"Django-{django_version}.checksum.txt"
-checksum_file_kwargs = dict(
-    release_date=release_date,
-    pgp_key_id=PGP_KEY_ID,
-    django_version=django_version,
-    pgp_key_url=PGP_KEY_URL,
-    checksum_file_name=checksum_file_name,
-    wheel_name=wheel_name,
-    tarball_name=tarball_name,
-    commit_hash=commit_hash,
-)
-checksums = (
-    ("md5", hashlib.md5),
-    ("sha1", hashlib.sha1),
-    ("sha256", hashlib.sha256),
-)
-for checksum_name, checksum_algo in checksums:
-    checksum_file_kwargs[f"{checksum_name}_tarball"] = do_checksum(
-        checksum_algo, tarball_name
+def get_commit_hash():
+    return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
+
+
+def parse_major_version(django_version):
+    major = ".".join(django_version.split(".")[:2])
+    match = re.search("[abrc]", major)
+    if match:
+        major = major[: match.start()]
+    return major
+
+
+def find_release_artifacts(dist_path):
+    wheel_name = None
+    tarball_name = None
+    for f in os.listdir(dist_path):
+        if f.endswith(".whl"):
+            wheel_name = f
+        elif f.endswith(".tar.gz"):
+            tarball_name = f
+    return wheel_name, tarball_name
+
+
+def create_checksum_file(
+    *,
+    django_version,
+    release_date,
+    checksum_file_path,
+    tarball_name,
+    wheel_name,
+    commit_hash,
+    dist_path,
+    pgp_key_id,
+    pgp_key_url,
+):
+    kwargs = dict(
+        release_date=release_date,
+        pgp_key_id=pgp_key_id,
+        django_version=django_version,
+        pgp_key_url=pgp_key_url,
+        checksum_file_name=os.path.basename(checksum_file_path),
+        wheel_name=wheel_name,
+        tarball_name=tarball_name,
+        commit_hash=commit_hash,
+    )
+    for checksum_name, checksum_algo in (
+        ("md5", hashlib.md5),
+        ("sha1", hashlib.sha1),
+        ("sha256", hashlib.sha256),
+    ):
+        kwargs[f"{checksum_name}_tarball"] = do_checksum(
+            checksum_algo, tarball_name, dist_path
+        )
+        kwargs[f"{checksum_name}_wheel"] = do_checksum(
+            checksum_algo, wheel_name, dist_path
+        )
+    with open(checksum_file_path, "wb") as f:
+        f.write(checksum_file_text.format(**kwargs).encode("ascii"))
+
+
+def main():
+    pgp_key_id = os.getenv("PGP_KEY_ID")
+    pgp_key_url = os.getenv("PGP_KEY_URL")
+    pgp_email = os.getenv("PGP_EMAIL")
+    dest_folder = os.path.expanduser(os.getenv("DEST_FOLDER"))
+
+    assert (
+        pgp_key_id
+    ), "Missing PGP_KEY_ID: Set this env var to your PGP key ID (used for signing)."
+    assert (
+        pgp_key_url
+    ), "Missing PGP_KEY_URL: Set this env var to your PGP public key URL."
+    assert dest_folder and os.path.exists(
(diff cut at 160 lines)
```
