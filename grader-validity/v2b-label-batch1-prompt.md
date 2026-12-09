# V2b labels, batch 1: 40 'refactor' file changes

You are reviewing commits from open-source projects. For each item below, read the commit subject and the diff of one file, then decide:

**Is this a change that keeps the program's behaviour and aims at clearer or simpler code?**

- Answer **Y** if the change is a behaviour-preserving restructuring, renaming, simplification, deduplication or clean-up of this file.
- Answer **N** if it adds or removes a feature, fixes a bug, changes output, API or behaviour, or is mainly something else (dependency bump, formatting only, moving code to another file without improving it).
- Judge only from what you see. If the diff is cut, judge from the visible part.

Reply with a table only: `| item | Y/N | one-line reason |`, one row per item, all 40 rows. Use the item numbers as written.

## Item 1

Commit subject: refactor(coverage): use `node:inspector/promises` (#8381)
File: `packages/coverage-v8/src/index.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/coverage-v8/src/index.ts b/packages/coverage-v8/src/index.ts
index d99a8191..ffbf9429 100644
--- a/packages/coverage-v8/src/index.ts
+++ b/packages/coverage-v8/src/index.ts
@@ -2,5 +2,5 @@ import type { Profiler } from 'node:inspector'
 import type { CoverageProviderModule } from 'vitest/node'
 import type { ScriptCoverageWithOffset, V8CoverageProvider } from './provider'
-import inspector from 'node:inspector'
+import inspector from 'node:inspector/promises'
 import { fileURLToPath } from 'node:url'
 import { provider } from 'std-env'
@@ -19,41 +19,27 @@ const mod: CoverageProviderModule = {
 
     session.connect()
-    await new Promise(resolve => session.post('Profiler.enable', resolve))
-    await new Promise(resolve =>
-      session.post(
-        'Profiler.startPreciseCoverage',
-        { callCount: true, detailed: true },
-        resolve,
-      ))
+    await session.post('Profiler.enable')
+    await session.post('Profiler.startPreciseCoverage', { callCount: true, detailed: true })
   },
 
-  takeCoverage(options): Promise<{ result: ScriptCoverageWithOffset[] }> {
-    return new Promise((resolve, reject) => {
-      session.post('Profiler.takePreciseCoverage', async (error, coverage) => {
-        if (error) {
-          return reject(error)
-        }
-
-        try {
-          const result = coverage.result
-            .filter(filterResult)
-            .map((res) => {
-              return {
-                ...res,
-                startOffset: options?.moduleExecutionInfo?.get(fileURLToPath(res.url))?.startOffset || 0,
-              }
-            })
+  async takeCoverage(options): Promise<{ result: ScriptCoverageWithOffset[] }> {
+    if (provider === 'stackblitz') {
+      return { result: [] }
+    }
 
-          resolve({ result })
-        }
-        catch (e) {
-          reject(e)
-        }
-      })
+    const coverage = await session.post('Profiler.takePreciseCoverage')
+    const result: ScriptCoverageWithOffset[] = []
 
-      if (provider === 'stackblitz') {
-        resolve({ result: [] })
+    // Reduce amount of data sent over rpc by doing some early result filtering
+    for (const entry of coverage.result) {
+      if (filterResult(entry)) {
+        result.push({
+          ...entry,
+          startOffset: options?.moduleExecutionInfo?.get(fileURLToPath(entry.url))?.startOffset || 0,
+        })
       }
-    })
+    }
+
+    return { result }
   },
 
@@ -63,6 +49,6 @@ const mod: CoverageProviderModule = {
     }
 
-    await new Promise(resolve => session.post('Profiler.stopPreciseCoverage', resolve))
-    await new Promise(resolve => session.post('Profiler.disable', resolve))
+    await session.post('Profiler.stopPreciseCoverage')
+    await session.post('Profiler.disable')
     session.disconnect()
   },
```

## Item 2

Commit subject: refactor: change TTD persistence to iDB (#10662)
File: `packages/excalidraw/components/TTDDialog/types.ts` (excalidraw/excalidraw)

```diff
diff --git a/packages/excalidraw/components/TTDDialog/types.ts b/packages/excalidraw/components/TTDDialog/types.ts
index c5a9f82..d3c8e30 100644
--- a/packages/excalidraw/components/TTDDialog/types.ts
+++ b/packages/excalidraw/components/TTDDialog/types.ts
@@ -54,4 +54,22 @@ export interface SavedChat {
 }
 
+export type SavedChats = SavedChat[];
+
+/**
+ * Interface for TTD chat persistence. Preferably should be stable
+ * (e.g. static class/singleton)
+ */
+export interface TTDPersistenceAdapter {
+  /**
+   * Load saved chats from storage.
+   */
+  loadChats(): Promise<SavedChats>;
+
+  /**
+   * Save chats to storage.
+   */
+  saveChats(chats: SavedChats): Promise<void>;
+}
+
 export interface MermaidToExcalidrawLibProps {
   loaded: boolean;
```

## Item 3

Commit subject: refactor(examples/react/rick-morty): type the API responses and share the queries with 'queryOptions' (#12068)
File: `examples/react/rick-morty/src/Character.tsx` (TanStack/query)

```diff
diff --git a/examples/react/rick-morty/src/Character.tsx b/examples/react/rick-morty/src/Character.tsx
index 3b65364c9..344483ffa 100644
--- a/examples/react/rick-morty/src/Character.tsx
+++ b/examples/react/rick-morty/src/Character.tsx
@@ -1,5 +1,9 @@
 import { Link as RouterLink, useParams } from 'react-router-dom'
 import { useQuery } from '@tanstack/react-query'
-import { getCharacter, getEpisode, getLocation } from './api'
+import {
+  characterQueryOptions,
+  episodeQueryOptions,
+  locationQueryOptions,
+} from './api'
 
 function Character() {
@@ -7,8 +11,5 @@ function Character() {
   const characterId = params.characterId!
 
-  const { status, data } = useQuery({
-    queryKey: ['character', characterId],
-    queryFn: () => getCharacter(characterId),
-  })
+  const { status, data } = useQuery(characterQueryOptions(characterId))
 
   if (status === 'pending') return <p>Loading...</p>
@@ -38,5 +39,5 @@ function Character() {
 
       <h4 className="text-2xl pt-4">Episodes</h4>
-      {data.episode.map((episode: any) => {
+      {data.episode.map((episode) => {
         const episodeUrlParts = episode.split('/').filter(Boolean)
         const episodeId = episodeUrlParts[episodeUrlParts.length - 1]
@@ -48,8 +49,5 @@ function Character() {
 
 function Episode({ episodeId }: { episodeId: string }) {
-  const { data, status } = useQuery({
-    queryKey: ['episode', episodeId],
-    queryFn: () => getEpisode(episodeId),
-  })
+  const { data, status } = useQuery(episodeQueryOptions(episodeId))
 
   if (status === 'success') {
@@ -70,8 +68,5 @@ function Episode({ episodeId }: { episodeId: string }) {
 
 function Location({ locationId }: { locationId: string }) {
-  const { data, status } = useQuery({
-    queryKey: ['location', locationId],
-    queryFn: () => getLocation(locationId),
-  })
+  const { data, status } = useQuery(locationQueryOptions(locationId))
 
   if (status === 'pending') return <span>Loading...</span>
```

## Item 4

Commit subject: refactor(sql-orm-client): migrate runtime code from mappings/top-level relations to domain-level fields
File: `packages/3-extensions/sql-orm-client/src/model-accessor.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/sql-orm-client/src/model-accessor.ts b/packages/3-extensions/sql-orm-client/src/model-accessor.ts
index 5d7f072b7a..0804878359 100644
--- a/packages/3-extensions/sql-orm-client/src/model-accessor.ts
+++ b/packages/3-extensions/sql-orm-client/src/model-accessor.ts
@@ -11,4 +11,9 @@ import {
 } from '@prisma-next/sql-relational-core/ast';
 import type { ExecutionContext } from '@prisma-next/sql-relational-core/query-lane-context';
+import {
+  getFieldToColumnMap,
+  resolveFieldToColumn,
+  resolveModelTableName,
+} from './collection-contract';
 import { and, not } from './filters';
 import {
@@ -20,9 +25,9 @@ import {
 
 interface RelationMeta {
-  readonly to?: string;
-  readonly model?: string;
+  readonly to: string;
+  readonly cardinality?: string;
   readonly on?: {
-    readonly parentCols?: readonly string[];
-    readonly childCols?: readonly string[];
+    readonly localFields?: readonly string[];
+    readonly targetFields?: readonly string[];
   };
 }
@@ -32,11 +37,4 @@ type RelationPredicateInput<TContract extends SqlContract<SqlStorage>, ModelName
   | Record<string, unknown>;
 
-/**
- * Creates a Proxy-based model accessor for use inside `where()` callbacks.
- *
- * Accessing a field returns scalar comparison methods (gated by codec traits),
- * and accessing a relation returns quantifier methods (`some`, `every`, `none`)
- * that compile to EXISTS subqueries.
- */
 export function createModelAccessor<
   TContract extends SqlContract<SqlStorage>,
@@ -44,7 +42,9 @@ export function createModelAccessor<
 >(context: ExecutionContext<TContract>, modelName: ModelName): ModelAccessor<TContract, ModelName> {
   const contract = context.contract;
-  const fieldToColumn = contract.mappings.fieldToColumn?.[modelName] ?? {};
+  const fieldToColumn = getFieldToColumnMap(contract, modelName);
   const tableName = resolveModelTableName(contract, modelName);
-  const tableRelations = (contract.relations?.[tableName] ?? {}) as Record<string, RelationMeta>;
+  const modelRelations = ((
+    contract.models as Record<string, { relations?: Record<string, unknown> }>
+  )[modelName]?.relations ?? {}) as Record<string, RelationMeta>;
 
   return new Proxy({} as ModelAccessor<TContract, ModelName>, {
@@ -54,5 +54,5 @@ export function createModelAccessor<
       }
 
-      const relation = tableRelations[prop];
+      const relation = modelRelations[prop];
       if (relation) {
         return createRelationFilterAccessor(context, modelName, tableName, relation);
@@ -60,5 +60,5 @@ export function createModelAccessor<
 
       const columnName = fieldToColumn[prop] ?? prop;
-      const traits = resolveFieldTraits(contract, tableName, columnName, context);
+      const traits = resolveFieldTraits(contract, modelName, prop, context);
       return createScalarFieldAccessor(tableName, columnName, traits);
     },
@@ -68,13 +68,13 @@ export function createModelAccessor<
 function resolveFieldTraits(
   contract: SqlContract<SqlStorage>,
-  tableName: string,
-  columnName: string,
+  modelName: string,
+  fieldName: string,
   context: ExecutionContext,
 ): readonly string[] {
-  const tables = contract.storage?.tables as
-    | Record<string, { columns?: Record<string, { codecId?: string }> }>
-    | undefined;
-  const codecId = tables?.[tableName]?.columns?.[columnName]?.codecId;
-  // unknown columns get no trait-gated methods
+  const models = contract.models as Record<
+    string,
+    { fields?: Record<string, { codecId?: string }> }
+  >;
+  const codecId = models[modelName]?.fields?.[fieldName]?.codecId;
   if (!codecId) return [];
   return context.codecs.traitsOf(codecId);
@@ -108,25 +108,19 @@ function createRelationFilterAccessor<
   relation: RelationMeta,
 ): RelationFilterAccessor<TContract, string> {
-  const relatedModelName = resolveRelatedModelName(relation);
-  if (!relatedModelName) {
-    throw new Error(
-      `Relation metadata for model "${parentModelName}" is missing the "to" model reference`,
-    );
-  }
-  const relatedTableName = resolveModelTableName(context.contract, relatedModelName);
+  const relatedTableName = resolveModelTableName(context.contract, relation.to);
 
   const relationAccessor: RelationFilterAccessor<TContract, string> = {
     some: (predicate) =>
-      buildExistsExpr(context, parentTableName, relatedModelName, relatedTableName, relation, {
+      buildExistsExpr(context, parentModelName, parentTableName, relatedTableName, relation, {
         mode: 'some',
         predicate,
       }),
     every: (predicate) =>
-      buildExistsExpr(context, parentTableName, relatedModelName, relatedTableName, relation, {
+      buildExistsExpr(context, parentModelName, parentTableName, relatedTableName, relation, {
         mode: 'every',
         predicate,
       }),
     none: (predicate) =>
-      buildExistsExpr(context, parentTableName, relatedModelName, relatedTableName, relation, {
+      buildExistsExpr(context, parentModelName, parentTableName, relatedTableName, relation, {
         mode: 'none',
         predicate,
@@ -139,6 +133,6 @@ function createRelationFilterAccessor<
 function buildExistsExpr<TContract extends SqlContract<SqlStorage>>(
   context: ExecutionContext<TContract>,
+  parentModelName: string,
   parentTableName: string,
-  relatedModelName: string,
   relatedTableName: string,
   relation: RelationMeta,
@@ -148,6 +142,12 @@ function buildExistsExpr<TContract extends SqlContract<SqlStorage>>(
   },
 ): AnyExpression {
-  const joinWhere = buildJoinWhere(parentTableName, relatedTableName, relation);
-  const childWhere = toRelationWhereExpr(context, relatedModelName, options.predicate);
+  const joinWhere = buildJoinWhere(
+    context.contract,
+    parentModelName,
+    parentTableName,
+    relatedTableName,
+    relation,
+  );
+  const childWhere = toRelationWhereExpr(context, relation.to, options.predicate);
 
   let subqueryWhere = joinWhere;
@@ -169,5 +169,5 @@ function buildExistsExpr<TContract extends SqlContract<SqlStorage>>(
   }
 
-  const selectProjectionColumn = firstChildColumn(relation) ?? 'id';
+  const selectProjectionColumn = firstTargetColumn(context.contract, relation) ?? 'id';
   const subquery = SelectAst.from(TableSource.named(relatedTableName))
     .withProjection([
@@ -234,26 +234,31 @@ function toRelationWhereExpr<TContract extends SqlContract<SqlStorage>>(
 }
 
-function buildJoinWhere(
+function buildJoinWhere<TContract extends SqlContract<SqlStorage>>(
+  contract: TContract,
+  parentModelName: string,
   parentTableName: string,
-  childTableName: string,
+  relatedTableName: string,
   relation: RelationMeta,
 ): AnyExpression {
-  const parentCols = relation.on?.parentCols ?? [];
(diff cut at 160 lines)
```

## Item 5

Commit subject: refactor: address review findings 5 and 6
File: `packages/1-framework/3-tooling/cli/src/control-api/operations/db-update.ts` (prisma/prisma)

```diff
diff --git a/packages/1-framework/3-tooling/cli/src/control-api/operations/db-update.ts b/packages/1-framework/3-tooling/cli/src/control-api/operations/db-update.ts
index daba061a28..645ce74fbd 100644
--- a/packages/1-framework/3-tooling/cli/src/control-api/operations/db-update.ts
+++ b/packages/1-framework/3-tooling/cli/src/control-api/operations/db-update.ts
@@ -6,5 +6,4 @@ import type {
   MigrationPlan,
   MigrationPlannerResult,
-  MigrationPlanOperation,
   MigrationRunnerResult,
   TargetMigrationsCapability,
@@ -14,4 +13,5 @@ import { notOk, ok } from '@prisma-next/utils/result';
 import type { DbUpdateResult, DbUpdateSuccess, OnControlProgress } from '../types';
 import { extractSqlDdl } from './extract-sql-ddl';
+import { createOperationCallbacks, stripOperations } from './migration-helpers';
 
 // F12: db update allows additive, widening, and destructive operations.
@@ -141,13 +141,8 @@ export async function executeDbUpdate<TFamilyId extends string, TTargetId extend
     const planSql =
       familyInstance.familyId === 'sql' ? extractSqlDdl(migrationPlan.operations) : undefined;
-    const strippedOperations = migrationPlan.operations.map((op) => ({
-      id: op.id,
-      label: op.label,
-      operationClass: op.operationClass,
-    }));
     const result: DbUpdateSuccess = {
       mode: 'plan',
       plan: {
-        operations: strippedOperations,
+        operations: stripOperations(migrationPlan.operations),
         ...(planSql !== undefined ? { sql: planSql } : {}),
       },
@@ -193,25 +188,5 @@ export async function executeDbUpdate<TFamilyId extends string, TTargetId extend
   });
 
-  const callbacks = onProgress
-    ? {
-        onOperationStart: (op: MigrationPlanOperation) => {
-          onProgress({
-            action: 'dbUpdate',
-            kind: 'spanStart',
-            spanId: `operation:${op.id}`,
-            parentSpanId: applySpanId,
-            label: op.label,
-          });
-        },
-        onOperationComplete: (op: MigrationPlanOperation) => {
-          onProgress({
-            action: 'dbUpdate',
-            kind: 'spanEnd',
-            spanId: `operation:${op.id}`,
-            outcome: 'ok',
-          });
-        },
-      }
-    : undefined;
+  const callbacks = createOperationCallbacks(onProgress, 'dbUpdate', applySpanId);
 
   // db update keeps all execution checks enabled (the runner default). Unlike db init, which
@@ -254,9 +229,5 @@ export async function executeDbUpdate<TFamilyId extends string, TTargetId extend
     mode: 'apply',
     plan: {
-      operations: migrationPlan.operations.map((op) => ({
-        id: op.id,
-        label: op.label,
-        operationClass: op.operationClass,
-      })),
+      operations: stripOperations(migrationPlan.operations),
     },
     ...(marker
```

## Item 6

Commit subject: refactor(examples/react/react-native): replace the deprecated 'Paragraph' and 'Title' with 'Text' variants from 'react-native-paper' (#12094)
File: `examples/react/react-native/src/components/ListItem.tsx` (TanStack/query)

```diff
diff --git a/examples/react/react-native/src/components/ListItem.tsx b/examples/react/react-native/src/components/ListItem.tsx
index 5e0a3c23e..cbb678641 100644
--- a/examples/react/react-native/src/components/ListItem.tsx
+++ b/examples/react/react-native/src/components/ListItem.tsx
@@ -1,5 +1,5 @@
 import * as React from 'react'
 import { StyleSheet, View } from 'react-native'
-import { Paragraph, TouchableRipple } from 'react-native-paper'
+import { Text, TouchableRipple } from 'react-native-paper'
 import type { Movie } from '../lib/api'
 
@@ -14,8 +14,10 @@ export function ListItem({ item, onPress }: Props) {
       <View style={styles.item}>
         <View style={styles.firstRow}>
-          <Paragraph style={styles.title}>{item.title}</Paragraph>
+          <Text variant="bodyMedium" style={styles.title}>
+            {item.title}
+          </Text>
         </View>
         <View style={styles.secondRow}>
-          <Paragraph>{item.year}</Paragraph>
+          <Text variant="bodyMedium">{item.year}</Text>
         </View>
       </View>
```

## Item 7

Commit subject: refactor(runner): type internal chainable context (#10193)
File: `packages/runner/src/utils/chain.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/runner/src/utils/chain.ts b/packages/runner/src/utils/chain.ts
index 8296ac40..befadd5c 100644
--- a/packages/runner/src/utils/chain.ts
+++ b/packages/runner/src/utils/chain.ts
@@ -32,13 +32,13 @@ export function createChainable<T extends string, Args extends any[], R = any>(
     Object.defineProperty(chain, kChainableContext, {
       value: {
-        withContext: () => chain.bind(context),
+        withContext: () => chain.bind(context) as any,
         getFixtures: () => (context as any).fixtures,
-        setContext: (key: T, value: any) => {
-          context[key] = value
+        setContext: (key, value) => {
+          context[key as T] = value
         },
-        mergeContext: (ctx: Record<T, any>) => {
+        mergeContext: (ctx) => {
           Object.assign(context, ctx)
         },
-      },
+      } satisfies InternalChainableContext,
       enumerable: false,
     })
```

## Item 8

Commit subject: [forgive] Refactor inferred deps (#32999)
File: `compiler/packages/react-forgive/server/src/index.ts` (facebook/react)

```diff
diff --git a/compiler/packages/react-forgive/server/src/index.ts b/compiler/packages/react-forgive/server/src/index.ts
index c4b4f72c..6432e3ef 100644
--- a/compiler/packages/react-forgive/server/src/index.ts
+++ b/compiler/packages/react-forgive/server/src/index.ts
@@ -6,5 +6,5 @@
  */
 
-import {Position, TextDocument} from 'vscode-languageserver-textdocument';
+import {TextDocument} from 'vscode-languageserver-textdocument';
 import {
   CodeLens,
@@ -20,13 +20,15 @@ import {type PluginOptions} from 'babel-plugin-react-compiler/src';
 import {resolveReactConfig} from './compiler/options';
 import {
-  CompileSuccessEvent,
+  type CompileSuccessEvent,
+  type LoggerEvent,
   defaultOptions,
-  LoggerEvent,
 } from 'babel-plugin-react-compiler/src/Entrypoint/Options';
 import {babelLocationToRange, getRangeFirstCharacter} from './compiler/compat';
 import {
-  AutoDepsDecorationsLSPEvent,
+  type AutoDepsDecorationsLSPEvent,
+  AutoDepsDecorationsRequest,
   mapCompilerEventToLSPEvent,
-} from './custom-requests/autodepsdecorations';
+} from './requests/autodepsdecorations';
+import {isPositionWithinRange} from './utils/range';
 
 const SUPPORTED_LANGUAGE_IDS = new Set([
@@ -156,17 +158,9 @@ connection.onCodeLensResolve(lens => {
 });
 
-connection.onRequest('react/autodepsdecorations', (position: Position) => {
-  connection.console.log('Client hovering on: ' + JSON.stringify(position));
-  connection.console.log(JSON.stringify(autoDepsDecorations, null, 2));
-
+connection.onRequest(AutoDepsDecorationsRequest.type, async params => {
+  const position = params.position;
+  connection.console.debug('Client hovering on: ' + JSON.stringify(position));
   for (const dec of autoDepsDecorations) {
-    // TODO: extract to helper
-    if (
-      position.line >= dec.useEffectCallExpr[0].line &&
-      position.line <= dec.useEffectCallExpr[1].line
-    ) {
-      connection.console.log(
-        'found decoration: ' + JSON.stringify(dec.decorations),
-      );
+    if (isPositionWithinRange(position, dec.useEffectCallExpr)) {
       return dec.decorations;
     }
```

## Item 9

Commit subject: refactor(client): refactor `HonoURL` types (#4592)
File: `src/client/types.ts` (honojs/hono)

```diff
diff --git a/src/client/types.ts b/src/client/types.ts
index a65089e..30f8140 100644
--- a/src/client/types.ts
+++ b/src/client/types.ts
@@ -110,4 +110,22 @@ export interface ClientResponse<
 }
 
+type BuildSearch<Arg, Key extends 'query'> = Arg extends { [K in Key]: infer Query }
+  ? IsEmptyObject<Query> extends true
+    ? ''
+    : `?${string}`
+  : ''
+
+type BuildPathname<P extends string, Arg> = Arg extends { param: infer Param }
+  ? `${ApplyParam<TrimStartSlash<P>, Param>}`
+  : `/${TrimStartSlash<P>}`
+
+type BuildTypedURL<
+  Protocol extends string,
+  Host extends string,
+  Port extends string,
+  P extends string,
+  Arg,
+> = TypedURL<`${Protocol}:`, Host, Port, BuildPathname<P, Arg>, BuildSearch<Arg, 'query'>>
+
 type HonoURL<Prefix extends string, Path extends string, Arg> =
   IsLiteral<Prefix> extends true
@@ -115,58 +133,8 @@ type HonoURL<Prefix extends string, Path extends string, Arg> =
       ? Rest extends `${infer Hostname}/${infer P}`
         ? ParseHostName<Hostname> extends [infer Host extends string, infer Port extends string]
-          ? Arg extends { param: infer Param }
-            ? Arg extends { query: infer Query }
-              ? IsEmptyObject<Query> extends true
-                ? TypedURL<
-                    `${Protocol}:`,
-                    Host,
-                    Port,
-                    `${ApplyParam<TrimStartSlash<P>, Param>}`,
-                    ''
-                  >
-                : TypedURL<
-                    `${Protocol}:`,
-                    Host,
-                    Port,
-                    `${ApplyParam<TrimStartSlash<P>, Param>}`,
-                    `?${string}`
-                  >
-              : TypedURL<`${Protocol}:`, Host, Port, `${ApplyParam<TrimStartSlash<P>, Param>}`, ''>
-            : Arg extends { query: infer Query }
-              ? IsEmptyObject<Query> extends true
-                ? TypedURL<`${Protocol}:`, Host, Port, `/${TrimStartSlash<P>}`, ''>
-                : TypedURL<`${Protocol}:`, Host, Port, `/${TrimStartSlash<P>}`, `?${string}`>
-              : TypedURL<`${Protocol}:`, Host, Port, `/${TrimStartSlash<P>}`, ''>
+          ? BuildTypedURL<Protocol, Host, Port, P, Arg>
           : never
         : ParseHostName<Rest> extends [infer Host extends string, infer Port extends string]
-          ? Arg extends { param: infer Param }
-            ? Arg extends { query: infer Query }
-              ? IsEmptyObject<Query> extends true
-                ? TypedURL<
-                    `${Protocol}:`,
-                    Host,
-                    Port,
-                    `${ApplyParam<TrimStartSlash<Path>, Param>}`,
-                    ''
-                  >
-                : TypedURL<
-                    `${Protocol}:`,
-                    Host,
-                    Port,
-                    `${ApplyParam<TrimStartSlash<Path>, Param>}`,
-                    `?${string}`
-                  >
-              : TypedURL<
-                  `${Protocol}:`,
-                  Host,
-                  Port,
-                  `${ApplyParam<TrimStartSlash<Path>, Param>}`,
-                  ''
-                >
-            : Arg extends { query: infer Query }
-              ? IsEmptyObject<Query> extends true
-                ? TypedURL<`${Protocol}:`, Host, Port, `/${TrimStartSlash<Path>}`, ''>
-                : TypedURL<`${Protocol}:`, Host, Port, `/${TrimStartSlash<Path>}`, `?${string}`>
-              : TypedURL<`${Protocol}:`, Host, Port, `/${TrimStartSlash<Path>}`, ''>
+          ? BuildTypedURL<Protocol, Host, Port, Path, Arg>
           : never
       : URL
```

## Item 10

Commit subject: refactor(examples/react/react-native): pass the movie title in route params and show the cached list item as 'placeholderData' (#12037)
File: `examples/react/react-native/src/screens/MoviesListScreen.tsx` (TanStack/query)

```diff
diff --git a/examples/react/react-native/src/screens/MoviesListScreen.tsx b/examples/react/react-native/src/screens/MoviesListScreen.tsx
index b3293870c..9b77387c9 100644
--- a/examples/react/react-native/src/screens/MoviesListScreen.tsx
+++ b/examples/react/react-native/src/screens/MoviesListScreen.tsx
@@ -23,8 +23,10 @@ type Props = {
 
 export function MoviesListScreen({ navigation }: Props) {
-  const { isPending, error, data, refetch } = useQuery<Movie[], Error>({
-    queryKey: ['movies'],
-    queryFn: fetchMovies,
-  })
+  const { isPending, isError, error, data, refetch } = useQuery<Movie[], Error>(
+    {
+      queryKey: ['movies'],
+      queryFn: fetchMovies,
+    },
+  )
   const { isRefetchingByUser, refetchByUser } = useRefreshByUser(refetch)
   useRefreshOnFocus(refetch)
@@ -33,5 +35,5 @@ export function MoviesListScreen({ navigation }: Props) {
     (movie: Movie) => {
       navigation.navigate('MovieDetails', {
-        movie,
+        title: movie.title,
       })
     },
@@ -48,5 +50,5 @@ export function MoviesListScreen({ navigation }: Props) {
   if (isPending) return <LoadingIndicator />
 
-  if (error) return <ErrorMessage message={error.message}></ErrorMessage>
+  if (isError) return <ErrorMessage message={error.message}></ErrorMessage>
   return (
     <FlatList
```

## Item 11

Commit subject: refactor(sql-contract-psl): type capability sources and avoid IR casts
File: `packages/2-sql/2-authoring/contract-psl/src/provider.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/2-authoring/contract-psl/src/provider.ts b/packages/2-sql/2-authoring/contract-psl/src/provider.ts
index d70ff14b9d..32e512e676 100644
--- a/packages/2-sql/2-authoring/contract-psl/src/provider.ts
+++ b/packages/2-sql/2-authoring/contract-psl/src/provider.ts
@@ -2,4 +2,5 @@ import { readFile } from 'node:fs/promises';
 import type { ContractConfig } from '@prisma-next/config/config-types';
 import type { TargetPackRef } from '@prisma-next/contract/framework-components';
+import type { ContractIR } from '@prisma-next/contract/ir';
 import { parsePslDocument } from '@prisma-next/psl-parser';
 import { ifDefined } from '@prisma-next/utils/defined';
@@ -9,4 +10,10 @@ import { createBuiltinDefaultFunctionRegistry } from './default-function-registr
 import { interpretPslDocumentToSqlContractIR } from './interpreter';
 
+type CapabilityMatrix = ContractIR['capabilities'];
+
+export interface CapabilitySource {
+  readonly capabilities?: CapabilityMatrix;
+}
+
 function isPlainObject(value: unknown): value is Record<string, unknown> {
   return typeof value === 'object' && value !== null && !Array.isArray(value);
@@ -44,21 +51,34 @@ function sortDeep(value: unknown): unknown {
 }
 
+function sortDeepTyped<T>(value: T): T {
+  return sortDeep(value) as T;
+}
+
 function mergeCapabilitiesFromSources(
-  sources: readonly unknown[] | undefined,
-): Record<string, unknown> {
+  sources: readonly CapabilitySource[] | undefined,
+): CapabilityMatrix {
   if (!sources || sources.length === 0) {
     return {};
   }
 
-  let merged: Record<string, unknown> = {};
+  let merged: CapabilityMatrix = {};
   for (const source of sources) {
-    if (!isPlainObject(source)) continue;
-    const caps = source['capabilities'];
-    if (!isPlainObject(caps)) continue;
-    merged = mergePlainObjects(merged, caps);
+    if (!source.capabilities) continue;
+    merged = mergeCapabilities(merged, source.capabilities);
   }
   return merged;
 }
 
+function mergeCapabilities(left: CapabilityMatrix, right: CapabilityMatrix): CapabilityMatrix {
+  const next: CapabilityMatrix = { ...left };
+  for (const [namespace, capabilities] of Object.entries(right)) {
+    next[namespace] = {
+      ...(left[namespace] ?? {}),
+      ...capabilities,
+    };
+  }
+  return next;
+}
+
 export interface PrismaContractOptions {
   readonly output?: string;
@@ -89,5 +109,5 @@ export interface PrismaContractOptions {
    * Sources are expected to expose a `capabilities` object (for example descriptor meta objects).
    */
-  readonly capabilitySources?: readonly unknown[];
+  readonly capabilitySources?: readonly CapabilitySource[];
 }
 
@@ -132,15 +152,10 @@ export function prismaContract(
       }
 
-      const base = interpreted.value as unknown as {
-        readonly capabilities?: Record<string, unknown> | undefined;
-        readonly extensionPacks?: Record<string, unknown> | undefined;
-      };
-
       const extensionPacks = options?.extensionPacks
-        ? mergePlainObjects(base.extensionPacks ?? {}, options.extensionPacks)
-        : (base.extensionPacks ?? {});
+        ? mergePlainObjects(interpreted.value.extensionPacks, options.extensionPacks)
+        : interpreted.value.extensionPacks;
 
-      const mergedCapabilities = mergePlainObjects(
-        base.capabilities ?? {},
+      const mergedCapabilities = mergeCapabilities(
+        interpreted.value.capabilities,
         mergeCapabilitiesFromSources(options?.capabilitySources),
       );
@@ -148,6 +163,6 @@ export function prismaContract(
       return ok({
         ...interpreted.value,
-        extensionPacks: sortDeep(extensionPacks) as never,
-        capabilities: sortDeep(mergedCapabilities) as never,
+        extensionPacks: sortDeepTyped(extensionPacks),
+        capabilities: sortDeepTyped(mergedCapabilities),
       });
     },
```

## Item 12

Commit subject: Clean up some root discovery in prek scripts (#57290)
File: `scripts/ci/prek/supported_versions.py` (apache/airflow)

```diff
diff --git a/scripts/ci/prek/supported_versions.py b/scripts/ci/prek/supported_versions.py
index 51da63c246..be807e6527 100755
--- a/scripts/ci/prek/supported_versions.py
+++ b/scripts/ci/prek/supported_versions.py
@@ -27,9 +27,7 @@ from __future__ import annotations
 from pathlib import Path
 
+from common_prek_utils import AIRFLOW_ROOT_PATH
 from tabulate import tabulate
 
-AIRFLOW_SOURCES = Path(__file__).resolve().parents[3]
-
-
 HEADERS = (
     "Version",
@@ -60,5 +58,5 @@ def replace_text_between(file: Path, start: str, end: str, replacement_text: str
 if __name__ == "__main__":
     replace_text_between(
-        file=AIRFLOW_SOURCES / "README.md",
+        file=AIRFLOW_ROOT_PATH / "README.md",
         start="<!-- Beginning of auto-generated table -->\n",
         end="<!-- End of auto-generated table -->\n",
@@ -70,5 +68,5 @@ if __name__ == "__main__":
     )
     replace_text_between(
-        file=AIRFLOW_SOURCES / "airflow-core" / "docs" / "installation" / "supported-versions.rst",
+        file=AIRFLOW_ROOT_PATH / "airflow-core" / "docs" / "installation" / "supported-versions.rst",
         start=" .. Beginning of auto-generated table\n",
         end=" .. End of auto-generated table\n",
```

## Item 13

Commit subject: refactor: remove chai-subset (#8586)
File: `packages/vitest/src/types/global.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/vitest/src/types/global.ts b/packages/vitest/src/types/global.ts
index 401a9738..f451a854 100644
--- a/packages/vitest/src/types/global.ts
+++ b/packages/vitest/src/types/global.ts
@@ -5,22 +5,4 @@ import type { BenchmarkResult } from '../runtime/types/benchmark'
 import type { UserConsoleLog } from './general'
 
-declare global {
-  // eslint-disable-next-line ts/no-namespace
-  namespace Chai {
-    interface ContainSubset {
-      (expected: any): Assertion
-    }
-
-    interface Assertion {
-      containSubset: ContainSubset
-    }
-
-    interface Assert {
-      // eslint-disable-next-line ts/method-signature-style
-      containSubset(val: any, exp: any, msg?: string): void
-    }
-  }
-}
-
 interface SnapshotMatcher<T> {
   <U extends { [P in keyof T]: any }>(
```

## Item 14

Commit subject: refactor(examples/angular/{rxjs,devtools-panel}): move the data layer into 'services/{domain}' with a query factory (#12374)
File: `examples/angular/rxjs/src/app/components/example.component.ts` (TanStack/query)

```diff
diff --git a/examples/angular/rxjs/src/app/components/example.component.ts b/examples/angular/rxjs/src/app/components/example.component.ts
index 16e93735a..8f8dac1ed 100644
--- a/examples/angular/rxjs/src/app/components/example.component.ts
+++ b/examples/angular/rxjs/src/app/components/example.component.ts
@@ -6,6 +6,6 @@ import {
   keepPreviousData,
 } from '@tanstack/angular-query-experimental'
-import { debounceTime, distinctUntilChanged, lastValueFrom } from 'rxjs'
-import { AutocompleteService } from '../services/autocomplete-service'
+import { debounceTime, distinctUntilChanged } from 'rxjs'
+import { SuggestionsQueries } from '../services/suggestions/queries'
 
 @Component({
@@ -16,5 +16,5 @@ import { AutocompleteService } from '../services/autocomplete-service'
 })
 export class ExampleComponent {
-  readonly #autocompleteService = inject(AutocompleteService)
+  readonly #suggestionsQueries = inject(SuggestionsQueries)
   readonly #fb = inject(NonNullableFormBuilder)
 
@@ -32,10 +32,5 @@ export class ExampleComponent {
 
   readonly query = injectQuery(() => ({
-    queryKey: ['suggestions', this.term()],
-    queryFn: () => {
-      return lastValueFrom(
-        this.#autocompleteService.getSuggestions(this.term()),
-      )
-    },
+    ...this.#suggestionsQueries.list(this.term()),
     placeholderData: keepPreviousData,
     staleTime: 1000 * 60 * 5, // 5 minutes
```

## Item 15

Commit subject: [code-infra] Clean up bundle size checker (#45622)
File: `scripts/sizeSnapshot/create.js` (mui/material-ui)

```diff
diff --git a/scripts/sizeSnapshot/create.js b/scripts/sizeSnapshot/create.js
index c8b4965da..db5db3042 100644
--- a/scripts/sizeSnapshot/create.js
+++ b/scripts/sizeSnapshot/create.js
@@ -1,2 +1,4 @@
+// @ts-check
+
 const path = require('path');
 const os = require('os');
@@ -24,7 +26,9 @@ async function getWebpackSizes(webpackEnvironment) {
   const entries = await getWebpackEntries();
 
+  const uniqueEntries = new Set(entries);
+
   const sizeArrays = await Promise.all(
-    entries.map((entry, index) =>
-      worker.run({ entry, webpackEnvironment, index, total: entries.length }),
+    Array.from(uniqueEntries, (entry, index) =>
+      worker.run({ entry, webpackEnvironment, index, total: uniqueEntries.size }),
     ),
   );
```

## Item 16

Commit subject: refactor(mongo): move utility functions to private class methods
File: `packages/2-mongo/6-adapter/src/mongo-adapter.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo/6-adapter/src/mongo-adapter.ts b/packages/2-mongo/6-adapter/src/mongo-adapter.ts
index e09a939cc9..c9f7a8f472 100644
--- a/packages/2-mongo/6-adapter/src/mongo-adapter.ts
+++ b/packages/2-mongo/6-adapter/src/mongo-adapter.ts
@@ -19,69 +19,4 @@ import {
 } from '@prisma-next/mongo-core';
 
-function resolveValue(value: MongoValue): unknown {
-  if (value instanceof MongoParamRef) {
-    return value.value;
-  }
-  if (value === null || typeof value !== 'object') {
-    return value;
-  }
-  if (value instanceof Date) {
-    return value;
-  }
-  if (Array.isArray(value)) {
-    return value.map(resolveValue);
-  }
-  return resolveDocument(value as MongoExpr);
-}
-
-function resolveDocument(expr: MongoExpr): Document {
-  const result: Record<string, unknown> = {};
-  for (const [key, val] of Object.entries(expr)) {
-    result[key] = resolveValue(val);
-  }
-  return result;
-}
-
-function lowerCommand(command: AnyMongoCommand): AnyMongoWireCommand {
-  switch (command.kind) {
-    case 'find': {
-      const options: {
-        projection?: Document;
-        sort?: Document;
-        limit?: number;
-        skip?: number;
-      } = {};
-      if (command.projection) options.projection = { ...command.projection };
-      if (command.sort) options.sort = { ...command.sort };
-      if (command.limit !== undefined) options.limit = command.limit;
-      if (command.skip !== undefined) options.skip = command.skip;
-      return new FindWireCommand(
-        command.collection,
-        command.filter ? resolveDocument(command.filter) : undefined,
-        options,
-      );
-    }
-    case 'insertOne':
-      return new InsertOneWireCommand(command.collection, resolveDocument(command.document));
-    case 'updateOne':
-      return new UpdateOneWireCommand(
-        command.collection,
-        resolveDocument(command.filter),
-        resolveDocument(command.update),
-      );
-    case 'deleteOne':
-      return new DeleteOneWireCommand(command.collection, resolveDocument(command.filter));
-    case 'aggregate':
-      return new AggregateWireCommand(
-        command.collection,
-        command.pipeline.map((stage) => ({ ...stage })),
-      );
-    default: {
-      const _exhaustive: never = command;
-      throw new Error(`Unknown command kind: ${(_exhaustive as { kind: string }).kind}`);
-    }
-  }
-}
-
 class MongoAdapterImpl implements MongoAdapter {
   lower<Row>(
@@ -89,5 +24,5 @@ class MongoAdapterImpl implements MongoAdapter {
     _context: MongoLoweringContext,
   ): MongoExecutionPlan<Row> {
-    const wireCommand = lowerCommand(queryPlan.command);
+    const wireCommand = this.#lowerCommand(queryPlan.command);
     return Object.freeze({
       wireCommand,
@@ -96,4 +31,72 @@ class MongoAdapterImpl implements MongoAdapter {
     });
   }
+
+  #lowerCommand(command: AnyMongoCommand): AnyMongoWireCommand {
+    switch (command.kind) {
+      case 'find': {
+        const options: {
+          projection?: Document;
+          sort?: Document;
+          limit?: number;
+          skip?: number;
+        } = {};
+        if (command.projection) options.projection = { ...command.projection };
+        if (command.sort) options.sort = { ...command.sort };
+        if (command.limit !== undefined) options.limit = command.limit;
+        if (command.skip !== undefined) options.skip = command.skip;
+        return new FindWireCommand(
+          command.collection,
+          command.filter ? this.#resolveDocument(command.filter) : undefined,
+          options,
+        );
+      }
+      case 'insertOne':
+        return new InsertOneWireCommand(
+          command.collection,
+          this.#resolveDocument(command.document),
+        );
+      case 'updateOne':
+        return new UpdateOneWireCommand(
+          command.collection,
+          this.#resolveDocument(command.filter),
+          this.#resolveDocument(command.update),
+        );
+      case 'deleteOne':
+        return new DeleteOneWireCommand(command.collection, this.#resolveDocument(command.filter));
+      case 'aggregate':
+        return new AggregateWireCommand(
+          command.collection,
+          command.pipeline.map((stage) => ({ ...stage })),
+        );
+      default: {
+        const _exhaustive: never = command;
+        throw new Error(`Unknown command kind: ${(_exhaustive as { kind: string }).kind}`);
+      }
+    }
+  }
+
+  #resolveValue(value: MongoValue): unknown {
+    if (value instanceof MongoParamRef) {
+      return value.value;
+    }
+    if (value === null || typeof value !== 'object') {
+      return value;
+    }
+    if (value instanceof Date) {
+      return value;
+    }
+    if (Array.isArray(value)) {
+      return value.map((v) => this.#resolveValue(v));
+    }
+    return this.#resolveDocument(value as MongoExpr);
+  }
+
+  #resolveDocument(expr: MongoExpr): Document {
+    const result: Record<string, unknown> = {};
+    for (const [key, val] of Object.entries(expr)) {
+      result[key] = this.#resolveValue(val);
+    }
+    return result;
+  }
 }
```

## Item 17

Commit subject: refactor(mongo-pipeline-builder): cleanup and deduplication from code review (F05,F09-F11,F13,F15)
File: `packages/2-mongo-family/5-query-builders/pipeline-builder/src/builder.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo-family/5-query-builders/pipeline-builder/src/builder.ts b/packages/2-mongo-family/5-query-builders/pipeline-builder/src/builder.ts
index 5b74bd7082..39426bc14a 100644
--- a/packages/2-mongo-family/5-query-builders/pipeline-builder/src/builder.ts
+++ b/packages/2-mongo-family/5-query-builders/pipeline-builder/src/builder.ts
@@ -6,5 +6,12 @@ import type {
   MongoTypeMaps,
 } from '@prisma-next/mongo-contract';
-import type { MongoFilterExpr, MongoQueryPlan, MongoReadStage } from '@prisma-next/mongo-query-ast';
+import type {
+  MongoAggAccumulator,
+  MongoAggExpr,
+  MongoFilterExpr,
+  MongoProjectionValue,
+  MongoQueryPlan,
+  MongoReadStage,
+} from '@prisma-next/mongo-query-ast';
 import {
   AggregateCommand,
@@ -25,6 +32,4 @@ import {
 import { createFieldProxy } from './field-proxy';
 import { createFilterProxy } from './filter-proxy';
-import type { PipelineBuilderState } from './state';
-import { cloneState } from './state';
 import type {
   DocField,
@@ -42,4 +47,10 @@ import type {
 } from './types';
 
+interface PipelineBuilderState {
+  readonly collection: string;
+  readonly stages: ReadonlyArray<MongoReadStage>;
+  readonly storageHash: string;
+}
+
 export class PipelineBuilder<
   TContract extends MongoContractWithTypeMaps<MongoContract, MongoTypeMaps>,
@@ -57,8 +68,8 @@ export class PipelineBuilder<
     stage: MongoReadStage,
   ): PipelineBuilder<TContract, NewShape> {
-    return new PipelineBuilder<TContract, NewShape>(
-      this.#contract,
-      cloneState(this.#state, { stages: [...this.#state.stages, stage] }),
-    );
+    return new PipelineBuilder<TContract, NewShape>(this.#contract, {
+      ...this.#state,
+      stages: [...this.#state.stages, stage],
+    });
   }
 
@@ -98,5 +109,5 @@ export class PipelineBuilder<
     const proxy = createFieldProxy<Shape>();
     const newFields = fn(proxy);
-    const exprRecord: Record<string, import('@prisma-next/mongo-query-ast').MongoAggExpr> = {};
+    const exprRecord: Record<string, MongoAggExpr> = {};
     for (const [key, typed] of Object.entries(newFields)) {
       exprRecord[key] = typed.node;
@@ -143,8 +154,5 @@ export class PipelineBuilder<
       const proxy = createFieldProxy<Shape>();
       const spec = fn(proxy);
-      const projection: Record<
-        string,
-        import('@prisma-next/mongo-query-ast').MongoProjectionValue
-      > = {};
+      const projection: Record<string, MongoProjectionValue> = {};
       for (const [key, val] of Object.entries(spec)) {
         projection[key] = val === 1 ? 1 : (val as TypedAggExpr<DocField>).node;
@@ -178,6 +186,5 @@ export class PipelineBuilder<
     const { _id: groupIdExpr, ...rest } = spec;
     const groupId = groupIdExpr === null ? null : groupIdExpr.node;
-    const accumulators: Record<string, import('@prisma-next/mongo-query-ast').MongoAggAccumulator> =
-      {};
+    const accumulators: Record<string, MongoAggAccumulator> = {};
     for (const [key, typed] of Object.entries(rest)) {
       if (typed === null) {
@@ -189,5 +196,5 @@ export class PipelineBuilder<
         );
       }
-      accumulators[key] = typed.node as import('@prisma-next/mongo-query-ast').MongoAggAccumulator;
+      accumulators[key] = typed.node as MongoAggAccumulator;
     }
     return this.#withStage<GroupedDocShape<Spec>>(new MongoGroupStage(groupId, accumulators));
```

## Item 18

Commit subject: refactor(Dots1): drop Dots1MoE override to `pass` (inherits from DSV3 MoE) (#45572)
File: `src/transformers/models/dots1/modular_dots1.py` (huggingface/transformers)

```diff
diff --git a/src/transformers/models/dots1/modular_dots1.py b/src/transformers/models/dots1/modular_dots1.py
index d390037d0..06402d63e 100644
--- a/src/transformers/models/dots1/modular_dots1.py
+++ b/src/transformers/models/dots1/modular_dots1.py
@@ -12,5 +12,4 @@
 # See the License for the specific language governing permissions and
 # limitations under the License.
-import torch
 from huggingface_hub.dataclasses import strict
 
@@ -157,28 +156,5 @@ class Dots1TopkRouter(DeepseekV3TopkRouter):
 
 class Dots1MoE(DeepseekV3MoE):
-    def route_tokens_to_experts(self, router_logits):
-        router_logits = router_logits.sigmoid()  # main diff with deepseekv3
-        router_logits_for_choice = router_logits + self.gate.e_score_correction_bias
-        group_scores = (
-            router_logits_for_choice.view(-1, self.n_group, self.n_routed_experts // self.n_group)
-            .topk(2, dim=-1)[0]
-            .sum(dim=-1)
-        )
-        group_idx = torch.topk(group_scores, k=self.topk_group, dim=-1, sorted=False)[1]
-        group_mask = torch.zeros_like(group_scores)
-        group_mask.scatter_(1, group_idx, 1)
-        score_mask = (
-            group_mask.unsqueeze(-1)
-            .expand(-1, self.n_group, self.n_routed_experts // self.n_group)
-            .reshape(-1, self.n_routed_experts)
-        )
-        scores_for_choice = router_logits_for_choice.masked_fill(~score_mask.bool(), 0.0)
-        topk_indices = torch.topk(scores_for_choice, k=self.top_k, dim=-1, sorted=False)[1]
-        topk_weights = router_logits.gather(1, topk_indices)
-        if self.norm_topk_prob:
-            denominator = topk_weights.sum(dim=-1, keepdim=True) + 1e-20
-            topk_weights /= denominator
-        topk_weights = topk_weights * self.routed_scaling_factor
-        return topk_indices, topk_weights
+    pass
```

## Item 19

Commit subject: refactor(examples/react/star-wars): type the API responses and share the queries with 'queryOptions' (#12069)
File: `examples/react/star-wars/src/Character.tsx` (TanStack/query)

```diff
diff --git a/examples/react/star-wars/src/Character.tsx b/examples/react/star-wars/src/Character.tsx
index 07f4c0389..9d7df407f 100644
--- a/examples/react/star-wars/src/Character.tsx
+++ b/examples/react/star-wars/src/Character.tsx
@@ -1,5 +1,9 @@
 import { Link as RouterLink, useParams } from 'react-router-dom'
 import { useQuery } from '@tanstack/react-query'
-import { getCharacter, getFilm, getPlanet } from './api'
+import {
+  characterQueryOptions,
+  filmQueryOptions,
+  homeworldQueryOptions,
+} from './api'
 
 export default function Character() {
@@ -7,8 +11,5 @@ export default function Character() {
   const characterId = params.characterId!
 
-  const { status, data } = useQuery({
-    queryKey: ['character', characterId],
-    queryFn: () => getCharacter(characterId),
-  })
+  const { status, data } = useQuery(characterQueryOptions(characterId))
 
   if (status === 'pending') return <p>Loading...</p>
@@ -41,5 +42,5 @@ export default function Character() {
 
       <h4 className="text-2xl pt-4">Films</h4>
-      {data.films.map((film: any) => {
+      {data.films.map((film) => {
         const filmUrlParts = film.split('/').filter(Boolean)
         const filmId = filmUrlParts[filmUrlParts.length - 1]
@@ -51,8 +52,5 @@ export default function Character() {
 
 function Film({ filmId }: { filmId: string }) {
-  const { data, status } = useQuery({
-    queryKey: ['film', filmId],
-    queryFn: () => getFilm(filmId),
-  })
+  const { data, status } = useQuery(filmQueryOptions(filmId))
 
   if (status === 'success') {
@@ -71,8 +69,5 @@ function Film({ filmId }: { filmId: string }) {
 
 function Homeworld({ homeworldId }: { homeworldId: string }) {
-  const { data, status } = useQuery({
-    queryKey: ['homeworld', homeworldId],
-    queryFn: () => getPlanet(homeworldId),
-  })
+  const { data, status } = useQuery(homeworldQueryOptions(homeworldId))
 
   if (status === 'pending') return <span>Loading...</span>
```

## Item 20

Commit subject: refactor(mongo): move utility functions to private class methods
File: `packages/2-mongo/7-driver/src/mongo-driver.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo/7-driver/src/mongo-driver.ts b/packages/2-mongo/7-driver/src/mongo-driver.ts
index 79187230e3..6f4eb1596e 100644
--- a/packages/2-mongo/7-driver/src/mongo-driver.ts
+++ b/packages/2-mongo/7-driver/src/mongo-driver.ts
@@ -8,53 +8,4 @@ import type {
 import { type Db, MongoClient, type Sort } from 'mongodb';
 
-async function* executeFindCommand<Row>(
-  db: Db,
-  cmd: AnyMongoWireCommand & { kind: 'find' },
-): AsyncIterable<Row> {
-  const collection = db.collection(cmd.collection);
-  let cursor = collection.find(cmd.filter ?? {});
-  if (cmd.projection) cursor = cursor.project(cmd.projection);
-  if (cmd.sort) cursor = cursor.sort(cmd.sort as Sort);
-  if (cmd.limit !== undefined) cursor = cursor.limit(cmd.limit);
-  if (cmd.skip !== undefined) cursor = cursor.skip(cmd.skip);
-  yield* cursor as AsyncIterable<Row>;
-}
-
-async function* executeInsertOneCommand(
-  db: Db,
-  cmd: AnyMongoWireCommand & { kind: 'insertOne' },
-): AsyncIterable<InsertOneResult> {
-  const collection = db.collection(cmd.collection);
-  const result = await collection.insertOne(cmd.document);
-  yield { insertedId: result.insertedId };
-}
-
-async function* executeUpdateOneCommand(
-  db: Db,
-  cmd: AnyMongoWireCommand & { kind: 'updateOne' },
-): AsyncIterable<UpdateOneResult> {
-  const collection = db.collection(cmd.collection);
-  const result = await collection.updateOne(cmd.filter, cmd.update);
-  yield { matchedCount: result.matchedCount, modifiedCount: result.modifiedCount };
-}
-
-async function* executeDeleteOneCommand(
-  db: Db,
-  cmd: AnyMongoWireCommand & { kind: 'deleteOne' },
-): AsyncIterable<DeleteOneResult> {
-  const collection = db.collection(cmd.collection);
-  const result = await collection.deleteOne(cmd.filter);
-  yield { deletedCount: result.deletedCount };
-}
-
-async function* executeAggregateCommand<Row>(
-  db: Db,
-  cmd: AnyMongoWireCommand & { kind: 'aggregate' },
-): AsyncIterable<Row> {
-  const collection = db.collection(cmd.collection);
-  const cursor = collection.aggregate(cmd.pipeline as Record<string, unknown>[]);
-  yield* cursor as AsyncIterable<Row>;
-}
-
 class MongoDriverImpl implements MongoDriver {
   readonly #db: Db;
@@ -69,13 +20,13 @@ class MongoDriverImpl implements MongoDriver {
     switch (wireCommand.kind) {
       case 'find':
-        return executeFindCommand<Row>(this.#db, wireCommand);
+        return this.#executeFindCommand<Row>(wireCommand);
       case 'insertOne':
-        return executeInsertOneCommand(this.#db, wireCommand) as AsyncIterable<Row>;
+        return this.#executeInsertOneCommand(wireCommand) as AsyncIterable<Row>;
       case 'updateOne':
-        return executeUpdateOneCommand(this.#db, wireCommand) as AsyncIterable<Row>;
+        return this.#executeUpdateOneCommand(wireCommand) as AsyncIterable<Row>;
       case 'deleteOne':
-        return executeDeleteOneCommand(this.#db, wireCommand) as AsyncIterable<Row>;
+        return this.#executeDeleteOneCommand(wireCommand) as AsyncIterable<Row>;
       case 'aggregate':
-        return executeAggregateCommand<Row>(this.#db, wireCommand);
+        return this.#executeAggregateCommand<Row>(wireCommand);
       default: {
         const _exhaustive: never = wireCommand;
@@ -88,4 +39,46 @@ class MongoDriverImpl implements MongoDriver {
     await this.#client.close();
   }
+
+  async *#executeFindCommand<Row>(cmd: AnyMongoWireCommand & { kind: 'find' }): AsyncIterable<Row> {
+    const collection = this.#db.collection(cmd.collection);
+    let cursor = collection.find(cmd.filter ?? {});
+    if (cmd.projection) cursor = cursor.project(cmd.projection);
+    if (cmd.sort) cursor = cursor.sort(cmd.sort as Sort);
+    if (cmd.limit !== undefined) cursor = cursor.limit(cmd.limit);
+    if (cmd.skip !== undefined) cursor = cursor.skip(cmd.skip);
+    yield* cursor as AsyncIterable<Row>;
+  }
+
+  async *#executeInsertOneCommand(
+    cmd: AnyMongoWireCommand & { kind: 'insertOne' },
+  ): AsyncIterable<InsertOneResult> {
+    const collection = this.#db.collection(cmd.collection);
+    const result = await collection.insertOne(cmd.document);
+    yield { insertedId: result.insertedId };
+  }
+
+  async *#executeUpdateOneCommand(
+    cmd: AnyMongoWireCommand & { kind: 'updateOne' },
+  ): AsyncIterable<UpdateOneResult> {
+    const collection = this.#db.collection(cmd.collection);
+    const result = await collection.updateOne(cmd.filter, cmd.update);
+    yield { matchedCount: result.matchedCount, modifiedCount: result.modifiedCount };
+  }
+
+  async *#executeDeleteOneCommand(
+    cmd: AnyMongoWireCommand & { kind: 'deleteOne' },
+  ): AsyncIterable<DeleteOneResult> {
+    const collection = this.#db.collection(cmd.collection);
+    const result = await collection.deleteOne(cmd.filter);
+    yield { deletedCount: result.deletedCount };
+  }
+
+  async *#executeAggregateCommand<Row>(
+    cmd: AnyMongoWireCommand & { kind: 'aggregate' },
+  ): AsyncIterable<Row> {
+    const collection = this.#db.collection(cmd.collection);
+    const cursor = collection.aggregate(cmd.pipeline as Record<string, unknown>[]);
+    yield* cursor as AsyncIterable<Row>;
+  }
 }
```

## Item 21

Commit subject: refactor(ui): simplify HTML reporter asset handling (#10498)
File: `packages/ui/node/reporter.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/ui/node/reporter.ts b/packages/ui/node/reporter.ts
index 0e9419b3..f5ec42ca 100644
--- a/packages/ui/node/reporter.ts
+++ b/packages/ui/node/reporter.ts
@@ -1,22 +1,19 @@
 import type { TestAttachment } from '@vitest/runner'
 import type { SerializedError } from 'vitest'
-import type { HTMLOptions, Reporter, RunnerTask, RunnerTestFile, TestModule, Vitest } from 'vitest/node'
+import type { HTMLOptions, Reporter, ResolvedConfig, RunnerTask, RunnerTestFile, TestModule, Vitest } from 'vitest/node'
 import type { HTMLReportMetadata } from '../client/composables/client/static'
 import { existsSync, promises as fs, readFileSync } from 'node:fs'
-import { fileURLToPath } from 'node:url'
 import { promisify } from 'node:util'
 import { gzip, constants as zlibConstants } from 'node:zlib'
 import { stringify } from 'flatted'
 import { dirname, relative, resolve } from 'pathe'
-import { globSync } from 'tinyglobby'
 import c from 'tinyrainbow'
 import { getModuleGraph } from '../../vitest/src/utils/graph'
+import { distClientRoot } from './paths'
 
-interface PotentialConfig {
-  outputFile?: string | Partial<Record<string, string>>
-}
+const gzipAsync = promisify(gzip)
 
-function getOutputFile(config: PotentialConfig | undefined) {
-  if (!config?.outputFile) {
+function getOutputFile(config: ResolvedConfig) {
+  if (!config.outputFile) {
     return
   }
@@ -29,13 +26,9 @@ function getOutputFile(config: PotentialConfig | undefined) {
 }
 
-const distDir = resolve(fileURLToPath(import.meta.url), '../../dist')
-
 export default class HTMLReporter implements Reporter {
-  start = 0
   ctx!: Vitest
   options: HTMLOptions
 
   private reporterDir!: string
-  private htmlFilePath!: string
 
   constructor(options: HTMLOptions) {
@@ -45,5 +38,4 @@ export default class HTMLReporter implements Reporter {
   async onInit(ctx: Vitest): Promise<void> {
     this.ctx = ctx
-    this.start = Date.now()
     const htmlFile
       = this.options.outputFile
@@ -52,7 +44,4 @@ export default class HTMLReporter implements Reporter {
     const htmlFilePath = resolve(this.ctx.config.root, htmlFile)
     this.reporterDir = dirname(htmlFilePath)
-    this.htmlFilePath = htmlFilePath
-
-    await fs.mkdir(resolve(this.reporterDir, 'assets'), { recursive: true })
   }
 
@@ -70,27 +59,18 @@ export default class HTMLReporter implements Reporter {
     }
 
-    const report = stringify(result)
-    const promiseGzip = promisify(gzip)
-    const data = await promiseGzip(report, {
+    // copy ui assets
+    await fs.cp(distClientRoot, this.reporterDir, { recursive: true })
+
+    // create index.html and metadata
+    const rawData = stringify(result)
+    const data = await gzipAsync(rawData, {
       level: zlibConstants.Z_BEST_COMPRESSION,
     })
-    const ui = resolve(distDir, 'client')
-    // copy ui
-    const files = globSync(['**/*'], { cwd: ui, expandDirectories: false })
-    await Promise.all(
-      files.map(async (f) => {
-        if (f === 'index.html') {
-          await handleIndexHtml({
-            srcDir: ui,
-            dstDir: this.reporterDir,
-            data,
-            singleFile: this.options.singleFile,
-          })
-        }
-        else {
-          await fs.copyFile(resolve(ui, f), resolve(this.reporterDir, f))
-        }
-      }),
-    )
+    await handleIndexHtml({
+      srcDir: distClientRoot,
+      dstDir: this.reporterDir,
+      data,
+      singleFile: this.options.singleFile,
+    })
 
     // copy attachments
@@ -221,10 +201,10 @@ async function handleIndexHtml(options: {
   if (options.singleFile) {
     html = await inlineHtmlAssets(indexHtmlFilePath, html)
-    const base64 = Buffer.from(options.data).toString('base64')
+    const base64 = options.data.toString('base64')
     metadataCode = `Promise.resolve((${uint8ArrayFromBase64.toString()})("${base64}"))`
   }
   else {
-    const dataFile = `html.meta.json.gz`
-    await fs.writeFile(resolve(options.dstDir, dataFile), options.data, 'base64')
+    const dataFile = 'html.meta.json.gz'
+    await fs.writeFile(resolve(options.dstDir, dataFile), options.data)
     metadataCode = `fetch(new URL("./${dataFile}", window.location.href)).then(async res => new Uint8Array(await res.arrayBuffer()))`
   }
```

## Item 22

Commit subject: refactor(examples/react/{basic,basic-graphql-request,eslint-legacy,nextjs,nextjs-suspense-streaming}): inline custom hooks that only wrap 'useQuery' or 'useSuspenseQuery' (#12377)
File: `examples/react/nextjs-suspense-streaming/src/app/page.tsx` (TanStack/query)

```diff
diff --git a/examples/react/nextjs-suspense-streaming/src/app/page.tsx b/examples/react/nextjs-suspense-streaming/src/app/page.tsx
index 6a9f11705..d39384120 100644
--- a/examples/react/nextjs-suspense-streaming/src/app/page.tsx
+++ b/examples/react/nextjs-suspense-streaming/src/app/page.tsx
@@ -15,6 +15,6 @@ function getBaseURL() {
 }
 const baseUrl = getBaseURL()
-function useWaitQuery(props: { wait: number }) {
-  const query = useSuspenseQuery({
+function MyComponent(props: { wait: number }) {
+  const { data } = useSuspenseQuery({
     queryKey: ['wait', props.wait],
     queryFn: async () => {
@@ -31,10 +31,4 @@ function useWaitQuery(props: { wait: number }) {
   })
 
-  return [query.data, query] as const
-}
-
-function MyComponent(props: { wait: number }) {
-  const [data] = useWaitQuery(props)
-
   return <div>result: {data}</div>
 }
```

## Item 23

Commit subject: Simplify poolbar total slots (#53869)
File: `airflow-core/src/airflow/ui/src/pages/Pools/PoolBarCard.tsx` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/ui/src/pages/Pools/PoolBarCard.tsx b/airflow-core/src/airflow/ui/src/pages/Pools/PoolBarCard.tsx
index 59a48a8872..2e0403592c 100644
--- a/airflow-core/src/airflow/ui/src/pages/Pools/PoolBarCard.tsx
+++ b/airflow-core/src/airflow/ui/src/pages/Pools/PoolBarCard.tsx
@@ -65,14 +65,5 @@ const PoolBarCard = ({ pool }: PoolBarCardProps) => {
       <Box margin={4}>
         <Flex bg="gray.muted" borderRadius="md" h="20px" overflow="hidden" w="100%">
-          <PoolBar
-            pool={pool}
-            totalSlots={
-              pool.running_slots +
-              pool.queued_slots +
-              pool.deferred_slots +
-              pool.scheduled_slots +
-              pool.open_slots
-            }
-          />
+          <PoolBar pool={pool} totalSlots={pool.slots} />
         </Flex>
       </Box>
```

## Item 24

Commit subject: refactor(snapshot): unify review update with `SnapshotState` update (#11790)
File: `packages/snapshot/src/client.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/snapshot/src/client.ts b/packages/snapshot/src/client.ts
index 380652ff..fe04afdb 100644
--- a/packages/snapshot/src/client.ts
+++ b/packages/snapshot/src/client.ts
@@ -2,4 +2,5 @@ import type { DomainSnapshotAdapter } from './domain'
 import type { RawSnapshotInfo } from './port/rawSnapshot'
 import type { SnapshotResult, SnapshotStateOptions } from './types'
+import type { SnapshotUpdate } from './update'
 import SnapshotState from './port/state'
 import { deepMergeSnapshot } from './port/utils'
@@ -69,11 +70,11 @@ export interface MatchResult {
 
 /**
- * Information about the kind of processed snapshot and data useful for constructing an update
+ * The update that accepting a failed snapshot would write
  */
-export type MatchMeta = { type: 'snapshot'; assertionName: string; key: string } & (
-  | { kind: 'file'; file: string; renderedContent?: string }
-  | { kind: 'inline'; renderedContent?: string }
-  | { kind: 'raw'; file: string }
-)
+export interface MatchMeta {
+  type: 'snapshot'
+  key: string
+  update: SnapshotUpdate
+}
 
 interface SnapshotClientOptions {
@@ -179,10 +180,4 @@ export class SnapshotClient {
           actual: received,
           expected: properties,
-          meta: createMetaObject({
-            assertionName,
-            isInline,
-            rawSnapshot,
-            snapshotState,
-          }),
         }
       }
@@ -190,5 +185,5 @@ export class SnapshotClient {
     }
 
-    const { actual, expected, key, pass } = snapshotState.match({
+    const { actual, expected, key, pass, update } = snapshotState.match({
       testId,
       testName,
@@ -206,11 +201,5 @@ export class SnapshotClient {
       actual: rawSnapshot ? actual : actual?.trim(),
       expected: rawSnapshot ? expected : expected?.trim(),
-      meta: createMetaObject({
-        assertionName,
-        isInline,
-        key,
-        rawSnapshot,
-        snapshotState,
-      }),
+      meta: createMatchMeta(key, update),
     }
   }
@@ -264,5 +253,5 @@ export class SnapshotClient {
         ? adapter.match(captured, adapter.parseExpected(expectedSnapshot.data))
         : undefined
-    const { actual, expected, key, pass } = snapshotState.processDomainSnapshot({
+    const { actual, expected, key, pass, update } = snapshotState.processDomainSnapshot({
       testId,
       received: rendered,
@@ -279,11 +268,5 @@ export class SnapshotClient {
       actual: actual?.trim(),
       expected: expected?.trim(),
-      meta: createMetaObject({
-        rendered,
-        assertionName,
-        isInline,
-        key,
-        snapshotState,
-      }),
+      meta: createMatchMeta(key, update),
     }
   }
@@ -362,5 +345,5 @@ export class SnapshotClient {
         ? adapter.match(stableResult.captured, adapter.parseExpected(expectedSnapshot.data))
         : undefined
-    const { actual, expected, key, pass } = snapshotState.processDomainSnapshot({
+    const { actual, expected, key, pass, update } = snapshotState.processDomainSnapshot({
       testId,
       received: stableResult.rendered,
@@ -377,11 +360,5 @@ export class SnapshotClient {
       actual: actual?.trim(),
       expected: expected?.trim(),
-      meta: createMetaObject({
-        rendered: stableResult.rendered,
-        assertionName,
-        isInline,
-        key,
-        snapshotState,
-      }),
+      meta: createMatchMeta(key, update),
     }
   }
@@ -488,50 +465,5 @@ function raceWith<A, B>(
 }
 
-interface CreateMetaOptions extends Pick<
-  AssertOptions,
-  'assertionName' | 'isInline' | 'rawSnapshot'
-> {
-  rendered?: string
-  snapshotState: SnapshotState
-  key?: string
-}
-
-function createMetaObject({
-  rendered,
-  assertionName,
-  isInline,
-  key,
-  rawSnapshot,
-  snapshotState,
-}: CreateMetaOptions): MatchMeta {
-  const k = key ?? 'unknown'
-
-  if (isInline) {
-    return {
-      type: 'snapshot',
-      kind: 'inline',
-      assertionName,
-      key: k,
-      renderedContent: rendered,
-    }
-  }
-
-  if (rawSnapshot) {
-    return {
-      type: 'snapshot',
-      kind: 'raw',
-      assertionName,
-      file: rawSnapshot.file,
-      key: k,
-    }
-  }
-
-  return {
-    type: 'snapshot',
-    kind: 'file',
-    assertionName,
-    file: snapshotState.snapshotPath,
-    key: k,
-    renderedContent: rendered,
-  }
+function createMatchMeta(key: string, update: SnapshotUpdate | undefined): MatchMeta | undefined {
+  return update && { type: 'snapshot', key, update }
 }
```

## Item 25

Commit subject: refactor(family-sql,family-mongo/ir): collapse slot registry into entityTypeRegistry
File: `packages/2-sql/9-family/src/core/ir/sql-contract-serializer-base.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/9-family/src/core/ir/sql-contract-serializer-base.ts b/packages/2-sql/9-family/src/core/ir/sql-contract-serializer-base.ts
index 8be7a57ba8..7b16332dc1 100644
--- a/packages/2-sql/9-family/src/core/ir/sql-contract-serializer-base.ts
+++ b/packages/2-sql/9-family/src/core/ir/sql-contract-serializer-base.ts
@@ -19,13 +19,4 @@ import type { Type } from 'arktype';
 export type SqlEntityHydrationFactory = (entry: unknown) => SqlStorageTypeEntry;
 
-/**
- * Hydration factory the family `ContractSerializer` invokes for every
- * entry under a pack-contributed `storage.<ns>.<slotKey>` slot. The
- * factory receives the raw JSON value (post-structural-validation) and
- * returns the IR-class instance. Already-class instances passed in
- * pass through unchanged is the caller's contract (idempotent).
- */
-export type SqlNamespaceSlotHydrationFactory = (raw: unknown) => unknown;
-
 /**
  * SQL family `ContractSerializer` abstract base. Carries the SQL-shared
@@ -55,16 +46,10 @@ export abstract class SqlContractSerializerBase<TContract extends Contract<SqlSt
   implements ContractSerializer<TContract>
 {
-  private readonly namespaceSlotHydrationRegistry: ReadonlyMap<
-    string,
-    SqlNamespaceSlotHydrationFactory
-  >;
   private readonly contractSchema: Type<unknown> | undefined;
 
   constructor(
-    private readonly entityTypeRegistry: ReadonlyMap<string, SqlEntityHydrationFactory>,
-    namespaceSlotHydrationRegistry?: ReadonlyMap<string, SqlNamespaceSlotHydrationFactory>,
+    private readonly entityTypeRegistry: ReadonlyMap<string, SqlEntityHydrationFactory> = new Map(),
     validatorFragments?: ReadonlyMap<string, Type<unknown>>,
   ) {
-    this.namespaceSlotHydrationRegistry = namespaceSlotHydrationRegistry ?? new Map();
     // Only build a fragments-aware contract schema when pack contributions
     // exist. The cached module-level default in `validators.ts` covers the
@@ -137,14 +122,49 @@ export abstract class SqlContractSerializerBase<TContract extends Contract<SqlSt
       return raw;
     }
-    const obj = raw as {
-      id?: string;
-      tables?: Record<string, unknown>;
-      types?: Record<string, unknown>;
-    };
-    const hydratedTypes = this.hydrateNamespaceSlot('types', obj);
+    const obj = raw as Record<string, unknown>;
+    const id = (obj['id'] as string | undefined) ?? nsId;
+    const result: Record<string, unknown> = { id };
+
+    for (const [propertyKey, slotValue] of Object.entries(obj)) {
+      if (propertyKey === 'id') continue;
+      if (slotValue === null || typeof slotValue !== 'object') continue;
+
+      if (propertyKey === 'tables') {
+        result['tables'] = Object.fromEntries(
+          Object.entries(slotValue as Record<string, unknown>).map(([tableName, table]) => [
+            tableName,
+            table instanceof StorageTable ? table : new StorageTable(table as StorageTableInput),
+          ]),
+        );
+        continue;
+      }
+
+      const hydratedSlot = Object.fromEntries(
+        Object.entries(slotValue as Record<string, unknown>).map(([entryName, entry]) => {
+          if (typeof entry !== 'object' || entry === null) {
+            return [entryName, entry];
+          }
+          const kind = (entry as { kind?: unknown }).kind;
+          if (typeof kind === 'string') {
+            const factory = this.entityTypeRegistry.get(kind);
+            if (factory !== undefined) {
+              return [entryName, factory(entry)];
+            }
+          }
+          return [entryName, entry];
+        }),
+      );
+      if (Object.keys(hydratedSlot).length > 0) {
+        result[propertyKey] = hydratedSlot;
+      }
+    }
+
+    const typesRaw = obj['types'];
     if (
-      obj.types !== undefined &&
-      Object.keys(obj.types).length > 0 &&
-      hydratedTypes === undefined
+      typesRaw !== undefined &&
+      typeof typesRaw === 'object' &&
+      typesRaw !== null &&
+      Object.keys(typesRaw as Record<string, unknown>).length > 0 &&
+      this.entityTypeRegistry.get('postgres-enum') === undefined
     ) {
       throw new ContractValidationError(
@@ -153,52 +173,14 @@ export abstract class SqlContractSerializerBase<TContract extends Contract<SqlSt
       );
     }
-    const tables = Object.fromEntries(
-      Object.entries(obj.tables ?? {}).map(([tableName, table]) => [
-        tableName,
-        table instanceof StorageTable ? table : new StorageTable(table as StorageTableInput),
-      ]),
-    );
+
+    const tables = (result['tables'] ?? {}) as Record<string, StorageTable>;
+    const types = result['types'] as NonNullable<SqlNamespaceTablesInput['types']> | undefined;
     return {
-      id: obj.id ?? nsId,
+      id,
       tables,
-      ...(hydratedTypes !== undefined
-        ? { types: hydratedTypes as NonNullable<SqlNamespaceTablesInput['types']> }
-        : {}),
+      ...(types !== undefined ? { types } : {}),
     };
   }
 
-  /**
-   * Hydrate one pack-contributed namespace slot through the registry
-   * keyed by `storageSlotKey`. Returns the per-entry-name hydrated map
-   * when the registry knows the slot AND the raw envelope carries
-   * non-empty entries; returns `undefined` otherwise. Concrete target
-   * serializer overrides of {@link hydrateSqlNamespaceEntry} can reuse
-   * this helper to keep the per-slot dispatch identical to the family
-   * default while wrapping the result in a target-specific namespace
-   * class.
-   */
-  protected hydrateNamespaceSlot(
-    slotKey: string,
-    raw: Record<string, unknown>,
-  ): Record<string, unknown> | undefined {
-    const hydrate = this.namespaceSlotHydrationRegistry.get(slotKey);
-    if (hydrate === undefined) {
-      return undefined;
-    }
-    const slotValue = raw[slotKey];
-    if (
-      slotValue === undefined ||
-      typeof slotValue !== 'object' ||
-      slotValue === null ||
-      Object.keys(slotValue as Record<string, unknown>).length === 0
-    ) {
-      return undefined;
-    }
-    const entries = slotValue as Record<string, unknown>;
-    return Object.fromEntries(
-      Object.entries(entries).map(([entryName, entry]) => [entryName, hydrate(entry)]),
-    );
-  }
-
   protected hydrateStorageTypeEntry(entry: SqlStorageTypeEntry): SqlStorageTypeEntry {
     if (typeof entry !== 'object' || entry === null) {
```

## Item 26

Commit subject: refactor: decouple getOriginalStackFrame from endpoint (#75553)
File: `packages/next/src/client/components/react-dev-overlay/server/middleware-webpack.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/client/components/react-dev-overlay/server/middleware-webpack.ts b/packages/next/src/client/components/react-dev-overlay/server/middleware-webpack.ts
index e53bdffa1d..d59a3b68e7 100644
--- a/packages/next/src/client/components/react-dev-overlay/server/middleware-webpack.ts
+++ b/packages/next/src/client/components/react-dev-overlay/server/middleware-webpack.ts
@@ -150,15 +150,4 @@ function isIgnoredSource(
 }
 
-function createStackFrame(searchParams: URLSearchParams) {
-  const file = searchParams.get('file') as string
-  return {
-    file,
-    methodName: searchParams.get('methodName') as string,
-    lineNumber: parseInt(searchParams.get('lineNumber') ?? '0', 10) || 0,
-    column: parseInt(searchParams.get('column') ?? '0', 10) || 0,
-    arguments: searchParams.getAll('arguments').filter(Boolean),
-  } satisfies StackFrame
-}
-
 function findOriginalSourcePositionAndContentFromCompilation(
   moduleId: string | undefined,
@@ -345,4 +334,101 @@ async function getSource(
 }
 
+async function getOriginalStackFrame({
+  isServer,
+  isEdgeServer,
+  isAppDirectory,
+  frame,
+  clientStats,
+  serverStats,
+  edgeServerStats,
+  rootDirectory,
+}: {
+  isServer: boolean
+  isEdgeServer: boolean
+  isAppDirectory: boolean
+  frame: StackFrame
+  clientStats: () => webpack.Stats | null
+  serverStats: () => webpack.Stats | null
+  edgeServerStats: () => webpack.Stats | null
+  rootDirectory: string
+}) {
+  const filename = frame.file ?? ''
+  const source = await getSource(filename, {
+    getCompilations: () => {
+      const compilations: webpack.Compilation[] = []
+
+      // Try Client Compilation first. In `pages` we leverage
+      // `isClientError` to check. In `app` it depends on if it's a server
+      // / client component and when the code throws. E.g. during HTML
+      // rendering it's the server/edge compilation.
+      if ((!isEdgeServer && !isServer) || isAppDirectory) {
+        const compilation = clientStats()?.compilation
+
+        if (compilation) {
+          compilations.push(compilation)
+        }
+      }
+
+      // Try Server Compilation. In `pages` this could be something
+      // imported in getServerSideProps/getStaticProps as the code for
+      // those is tree-shaken. In `app` this finds server components and
+      // code that was imported from a server component. It also covers
+      // when client component code throws during HTML rendering.
+      if (isServer || isAppDirectory) {
+        const compilation = serverStats()?.compilation
+
+        if (compilation) {
+          compilations.push(compilation)
+        }
+      }
+
+      // Try Edge Server Compilation. Both cases are the same as Server
+      // Compilation, main difference is that it covers `runtime: 'edge'`
+      // pages/app routes.
+      if (isEdgeServer || isAppDirectory) {
+        const compilation = edgeServerStats()?.compilation
+
+        if (compilation) {
+          compilations.push(compilation)
+        }
+      }
+
+      return compilations
+    },
+  })
+
+  // This stack frame is used for the one that couldn't locate the source or source mapped frame
+  const defaultStackFrame: IgnorableStackFrame = {
+    file: frame.file,
+    lineNumber: frame.lineNumber,
+    column: frame.column ?? 1,
+    methodName: frame.methodName,
+    ignored: shouldIgnorePath(filename),
+    arguments: [],
+  }
+  if (!source) {
+    // return original stack frame with no source map
+    return {
+      originalStackFrame: defaultStackFrame,
+      originalCodeFrame: null,
+    }
+  }
+
+  const originalStackFrameResponse = await createOriginalStackFrame({
+    frame,
+    source,
+    rootDirectory,
+  })
+
+  if (!originalStackFrameResponse) {
+    return {
+      originalStackFrame: defaultStackFrame,
+      originalCodeFrame: null,
+    }
+  }
+
+  return originalStackFrameResponse
+}
+
 export function getOverlayMiddleware(options: {
   rootDirectory: string
@@ -364,88 +450,27 @@ export function getOverlayMiddleware(options: {
       const isEdgeServer = searchParams.get('isEdgeServer') === 'true'
       const isAppDirectory = searchParams.get('isAppDirectory') === 'true'
-      const frame = createStackFrame(searchParams)
 
-      let source: Source | undefined
-      try {
-        source = await getSource(frame.file, {
-          getCompilations: () => {
-            const compilations: webpack.Compilation[] = []
-
-            // Try Client Compilation first. In `pages` we leverage
-            // `isClientError` to check. In `app` it depends on if it's a server
-            // / client component and when the code throws. E.g. during HTML
-            // rendering it's the server/edge compilation.
-            if ((!isEdgeServer && !isServer) || isAppDirectory) {
-              const compilation = clientStats()?.compilation
-
-              if (compilation) {
-                compilations.push(compilation)
-              }
-            }
-
-            // Try Server Compilation. In `pages` this could be something
-            // imported in getServerSideProps/getStaticProps as the code for
-            // those is tree-shaken. In `app` this finds server components and
-            // code that was imported from a server component. It also covers
-            // when client component code throws during HTML rendering.
-            if (isServer || isAppDirectory) {
-              const compilation = serverStats()?.compilation
-
-              if (compilation) {
-                compilations.push(compilation)
-              }
-            }
-
-            // Try Edge Server Compilation. Both cases are the same as Server
-            // Compilation, main difference is that it covers `runtime: 'edge'`
(diff cut at 160 lines)
```

## Item 27

Commit subject: Refactor Dashboard to enhance layout (#50026)
File: `airflow-core/src/airflow/ui/src/pages/Dashboard/HistoricalMetrics/DagRunMetrics.tsx` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/ui/src/pages/Dashboard/HistoricalMetrics/DagRunMetrics.tsx b/airflow-core/src/airflow/ui/src/pages/Dashboard/HistoricalMetrics/DagRunMetrics.tsx
index dc0bb6b5cf..5ff7214709 100644
--- a/airflow-core/src/airflow/ui/src/pages/Dashboard/HistoricalMetrics/DagRunMetrics.tsx
+++ b/airflow-core/src/airflow/ui/src/pages/Dashboard/HistoricalMetrics/DagRunMetrics.tsx
@@ -17,5 +17,5 @@
  * under the License.
  */
-import { Box, Heading, HStack } from "@chakra-ui/react";
+import { Box, Separator, Heading, HStack, Stack } from "@chakra-ui/react";
 import type { DAGRunStates } from "openapi-gen/requests/types.gen";
 import { FiBarChart } from "react-icons/fi";
@@ -36,6 +36,6 @@ const DAGRUN_STATES: Array<keyof DAGRunStates> = ["queued", "running", "success"
 
 export const DagRunMetrics = ({ dagRunStates, endDate, startDate, total }: DagRunMetricsProps) => (
-  <Box borderRadius={5} borderWidth={1} p={2}>
-    <HStack mb={4}>
+  <Box borderRadius={5} borderWidth={1} p={4}>
+    <HStack>
       <RouterLink
         to={`/dag_runs?start_date=${startDate}${endDate === undefined ? "" : `&end_date=${endDate}`}`}
@@ -48,15 +48,18 @@ export const DagRunMetrics = ({ dagRunStates, endDate, startDate, total }: DagRu
       <Heading size="md">Dag Runs</Heading>
     </HStack>
-    {DAGRUN_STATES.map((state) => (
-      <MetricSection
-        endDate={endDate}
-        key={state}
-        kind="dag_runs"
-        runs={dagRunStates[state]}
-        startDate={startDate}
-        state={state}
-        total={total}
-      />
-    ))}
+    <Separator my={2} />
+    <Stack gap={4}>
+      {DAGRUN_STATES.map((state) => (
+        <MetricSection
+          endDate={endDate}
+          key={state}
+          kind="dag_runs"
+          runs={dagRunStates[state]}
+          startDate={startDate}
+          state={state}
+          total={total}
+        />
+      ))}
+    </Stack>
   </Box>
 );
```

## Item 28

Commit subject: refactor(examples/lit/basic): move the data layer into 'services/todos' with query and mutation factories (#12367)
File: `examples/lit/basic/src/main.ts` (TanStack/query)

```diff
diff --git a/examples/lit/basic/src/main.ts b/examples/lit/basic/src/main.ts
index 013e25e59..1d3e8dbe5 100644
--- a/examples/lit/basic/src/main.ts
+++ b/examples/lit/basic/src/main.ts
@@ -9,11 +9,10 @@ import {
 } from '@tanstack/lit-query'
 import {
-  addTodoOnServer,
   failNextFetchRequest,
   failNextMutationRequest,
-  fetchTodosFromServer,
   resetTodoApi,
-} from './todoApi'
-import type { Todo, TodosResponse } from './todoApi'
+} from './services/todos/api'
+import { todosMutations, todosQueries } from './services/todos/queries'
+import type { Todo, TodosResponse } from './services/todos/types'
 
 resetTodoApi()
@@ -52,37 +51,36 @@ class TanstackLitQueryDemo extends LitElement {
   private cacheSeedCount = 0
 
-  private readonly todosQuery = createQueryController(this, {
-    queryKey: ['todos'],
-    queryFn: fetchTodosFromServer,
-  })
+  private readonly todosQuery = createQueryController(this, todosQueries.list())
 
   private readonly createTodoMutation = createMutationController(this, {
-    mutationKey: ['create-todo'],
-    mutationFn: addTodoOnServer,
+    ...todosMutations.create(),
     onSuccess: (createdTodo) => {
-      demoQueryClient.setQueryData<TodosResponse>(['todos'], (existing) => {
-        if (!existing) {
+      demoQueryClient.setQueryData<TodosResponse>(
+        todosQueries.list().queryKey,
+        (existing) => {
+          if (!existing) {
+            return {
+              items: [createdTodo],
+              requestCount: 0,
+              source: 'cache',
+            }
+          }
+
           return {
-            items: [createdTodo],
-            requestCount: 0,
+            items: [...existing.items, createdTodo],
+            requestCount: existing.requestCount,
             source: 'cache',
           }
-        }
-
-        return {
-          items: [...existing.items, createdTodo],
-          requestCount: existing.requestCount,
-          source: 'cache',
-        }
-      })
+        },
+      )
     },
   })
 
   private readonly isFetching = useIsFetching(this, {
-    queryKey: ['todos'],
+    queryKey: todosQueries.all(),
   })
 
   private readonly isMutating = useIsMutating(this, {
-    mutationKey: ['create-todo'],
+    mutationKey: todosMutations.create().mutationKey,
   })
 
@@ -107,5 +105,5 @@ class TanstackLitQueryDemo extends LitElement {
 
   private async invalidateTodos(): Promise<void> {
-    await demoQueryClient.invalidateQueries({ queryKey: ['todos'] })
+    await demoQueryClient.invalidateQueries({ queryKey: todosQueries.all() })
   }
 
@@ -118,19 +116,22 @@ class TanstackLitQueryDemo extends LitElement {
     }
 
-    demoQueryClient.setQueryData<TodosResponse>(['todos'], (existing) => {
-      if (!existing) {
+    demoQueryClient.setQueryData<TodosResponse>(
+      todosQueries.list().queryKey,
+      (existing) => {
+        if (!existing) {
+          return {
+            items: [seedTodo],
+            requestCount: 0,
+            source: 'cache',
+          }
+        }
+
         return {
-          items: [seedTodo],
-          requestCount: 0,
+          items: [...existing.items, seedTodo],
+          requestCount: existing.requestCount,
           source: 'cache',
         }
-      }
-
-      return {
-        items: [...existing.items, seedTodo],
-        requestCount: existing.requestCount,
-        source: 'cache',
-      }
-    })
+      },
+    )
   }
 
@@ -148,5 +149,5 @@ class TanstackLitQueryDemo extends LitElement {
     this.nextTodoTitle = 'Add mutation assertion'
 
-    await demoQueryClient.resetQueries({ queryKey: ['todos'] })
+    await demoQueryClient.resetQueries({ queryKey: todosQueries.all() })
     this.createTodoMutation.reset()
   }
```

## Item 29

Commit subject: refactor(react-query-persist-client): remove unnecessary props spreading (#8778)
File: `packages/react-query-persist-client/src/PersistQueryClientProvider.tsx` (TanStack/query)

```diff
diff --git a/packages/react-query-persist-client/src/PersistQueryClientProvider.tsx b/packages/react-query-persist-client/src/PersistQueryClientProvider.tsx
index b7b93bc53..d8b86b80d 100644
--- a/packages/react-query-persist-client/src/PersistQueryClientProvider.tsx
+++ b/packages/react-query-persist-client/src/PersistQueryClientProvider.tsx
@@ -16,5 +16,4 @@ export type PersistQueryClientProviderProps = QueryClientProviderProps & {
 
 export const PersistQueryClientProvider = ({
-  client,
   children,
   persistOptions,
@@ -33,5 +32,5 @@ export const PersistQueryClientProvider = ({
     const options = {
       ...refs.current.persistOptions,
-      queryClient: client,
+      queryClient: props.client,
     }
     if (!didRestore.current) {
@@ -46,8 +45,8 @@ export const PersistQueryClientProvider = ({
     }
     return isRestoring ? undefined : persistQueryClientSubscribe(options)
-  }, [client, isRestoring])
+  }, [props.client, isRestoring])
 
   return (
-    <QueryClientProvider client={client} {...props}>
+    <QueryClientProvider {...props}>
       <IsRestoringProvider value={isRestoring}>{children}</IsRestoringProvider>
     </QueryClientProvider>
```

## Item 30

Commit subject: refactor(adapter-postgres): simplify json-schema validator error mapping
File: `packages/3-targets/6-adapters/postgres/src/core/json-schema-validator.ts` (prisma/prisma)

```diff
diff --git a/packages/3-targets/6-adapters/postgres/src/core/json-schema-validator.ts b/packages/3-targets/6-adapters/postgres/src/core/json-schema-validator.ts
index 15c2870ac4..8638f77e58 100644
--- a/packages/3-targets/6-adapters/postgres/src/core/json-schema-validator.ts
+++ b/packages/3-targets/6-adapters/postgres/src/core/json-schema-validator.ts
@@ -43,17 +43,10 @@ export function compileJsonSchemaValidator(schema: Record<string, unknown>): Jso
     }
 
-    // Defensive `??` fallbacks: Ajv populates `validate.errors` and `err.message`
-    // for every failed validation under our config (`strict: false`, default
-    // messages enabled), so these `??` right-hand branches are unreachable but
-    // kept for type narrowing.
-    const errors: JsonSchemaValidationError[] =
-      /* v8 ignore next */
-      (validate.errors ?? []).map((err) => ({
-        path: err.instancePath || '/',
-        message:
-          /* v8 ignore next */
-          err.message ?? 'unknown validation error',
-        keyword: err.keyword,
-      }));
+    // biome-ignore lint/style/noNonNullAssertion: Ajv guarantees `errors` is populated whenever `validate(...)` returns false.
+    const errors: JsonSchemaValidationError[] = validate.errors!.map((err) => ({
+      path: err.instancePath || '/',
+      message: err.message ?? 'unknown validation error',
+      keyword: err.keyword,
+    }));
 
     return { valid: false, errors };
```

## Item 31

Commit subject: refactor(editor): split out duplication logic into App.duplicate.ts (#12125)
File: `packages/excalidraw/actions/actionDuplicateSelection.tsx` (excalidraw/excalidraw)

```diff
diff --git a/packages/excalidraw/actions/actionDuplicateSelection.tsx b/packages/excalidraw/actions/actionDuplicateSelection.tsx
index 7af6cfc..f038610 100644
--- a/packages/excalidraw/actions/actionDuplicateSelection.tsx
+++ b/packages/excalidraw/actions/actionDuplicateSelection.tsx
@@ -17,8 +17,5 @@ import {
 import { syncMovedIndices } from "@excalidraw/element";
 
-import {
-  duplicateElements,
-  reconcileDuplicatedElements,
-} from "@excalidraw/element";
+import { duplicateElements } from "@excalidraw/element";
 
 import { CaptureUpdateAction } from "@excalidraw/element";
@@ -90,13 +87,8 @@ export const actionDuplicateSelection = register({
     if (app.props.onDuplicate) {
       ({ elements: elementsWithDuplicates, duplicatedElements } =
-        reconcileDuplicatedElements(
-          app.props.onDuplicate(elementsWithDuplicates, elements, {
-            duplicateElements: duplication.duplicateElementsMap,
-            originalElements: duplication.origElementsMap,
-            origIdToDuplicateId: duplication.origIdToDuplicateId,
-            duplicateIdToOrigId: duplication.duplicateIdToOrigId,
-          }),
+        app.duplicate.runOnDuplicate(
+          duplication,
           elementsWithDuplicates,
-          duplicatedElements,
+          elements,
         ));
```

## Item 32

Commit subject: refactor(core): clean up `sys_info.py` (#33372)
File: `libs/core/langchain_core/sys_info.py` (langchain-ai/langchain)

```diff
diff --git a/libs/core/langchain_core/sys_info.py b/libs/core/langchain_core/sys_info.py
index 57a087790..ac83ad7d4 100644
--- a/libs/core/langchain_core/sys_info.py
+++ b/libs/core/langchain_core/sys_info.py
@@ -1,7 +1,3 @@
-"""**sys_info** implementation.
-
-sys_info prints information about the system and langchain packages for
-debugging purposes.
-"""
+"""Print information about the system and langchain packages for debugging purposes."""
 
 import pkgutil
@@ -80,15 +76,15 @@ def print_sys_info(*, additional_pkgs: Sequence[str] = ()) -> None:
         "Python Version": sys.version,
     }
-    print()  # noqa: T201
-    print("System Information")  # noqa: T201
-    print("------------------")  # noqa: T201
-    print("> OS: ", system_info["OS"])  # noqa: T201
-    print("> OS Version: ", system_info["OS Version"])  # noqa: T201
-    print("> Python Version: ", system_info["Python Version"])  # noqa: T201
+    print()
+    print("System Information")
+    print("------------------")
+    print("> OS: ", system_info["OS"])
+    print("> OS Version: ", system_info["OS Version"])
+    print("> Python Version: ", system_info["Python Version"])
 
     # Print out only langchain packages
-    print()  # noqa: T201
-    print("Package Information")  # noqa: T201
-    print("-------------------")  # noqa: T201
+    print()
+    print("Package Information")
+    print("-------------------")
 
     not_installed = []
@@ -111,26 +107,26 @@ def print_sys_info(*, additional_pkgs: Sequence[str] = ()) -> None:
         # Print package with version
         if package_version is not None:
-            print(f"> {pkg}: {package_version}")  # noqa: T201
+            print(f"> {pkg}: {package_version}")
 
     if not_installed:
-        print()  # noqa: T201
-        print("Optional packages not installed")  # noqa: T201
-        print("-------------------------------")  # noqa: T201
+        print()
+        print("Optional packages not installed")
+        print("-------------------------------")
         for pkg in not_installed:
-            print(f"> {pkg}")  # noqa: T201
+            print(f"> {pkg}")
 
     sub_dependencies = _get_sub_deps(all_packages)
 
     if sub_dependencies:
-        print()  # noqa: T201
-        print("Other Dependencies")  # noqa: T201
-        print("------------------")  # noqa: T201
+        print()
+        print("Other Dependencies")
+        print("------------------")
 
         for dep in sub_dependencies:
             try:
                 dep_version = metadata.version(dep)
-                print(f"> {dep}: {dep_version}")  # noqa: T201
+                print(f"> {dep}: {dep_version}")
             except Exception:
-                print(f"> {dep}: Installed. No version info available.")  # noqa: T201
+                print(f"> {dep}: Installed. No version info available.")
```

## Item 33

Commit subject: Refactor DbtCloudRunJobOperator.execute() by extracting job ID (#64393)
File: `providers/dbt/cloud/src/airflow/providers/dbt/cloud/operators/dbt.py` (apache/airflow)

```diff
diff --git a/providers/dbt/cloud/src/airflow/providers/dbt/cloud/operators/dbt.py b/providers/dbt/cloud/src/airflow/providers/dbt/cloud/operators/dbt.py
index 4d036f7c36..2fff2728ab 100644
--- a/providers/dbt/cloud/src/airflow/providers/dbt/cloud/operators/dbt.py
+++ b/providers/dbt/cloud/src/airflow/providers/dbt/cloud/operators/dbt.py
@@ -149,23 +149,23 @@ class DbtCloudRunJobOperator(BaseOperator):
         self.hook_params = hook_params or {}
 
-    def execute(self, context: Context):
-        if self.trigger_reason is None:
-            self.trigger_reason = (
-                f"Triggered via Apache Airflow by task {self.task_id!r} in the {self.dag.dag_id} DAG."
+    def _resolve_job_id(self) -> int:
+        if self.job_id is not None:
+            return self.job_id
+
+        if not all([self.project_name, self.environment_name, self.job_name]):
+            raise ValueError(
+                "Either job_id or project_name, environment_name, and job_name must be provided."
             )
 
-        if self.job_id is None:
-            if not all([self.project_name, self.environment_name, self.job_name]):
-                raise ValueError(
-                    "Either job_id or project_name, environment_name, and job_name must be provided."
-                )
-            self.job_id = self.hook.get_job_by_name(
-                account_id=self.account_id,
-                project_name=self.project_name,
-                environment_name=self.environment_name,
-                job_name=self.job_name,
-            )["id"]
+        return self.hook.get_job_by_name(
+            account_id=self.account_id,
+            project_name=self.project_name,
+            environment_name=self.environment_name,
+            job_name=self.job_name,
+        )["id"]
 
+    def _get_or_trigger_run(self, context: Context) -> tuple[int, str]:
         non_terminal_runs = None
+
         if self.reuse_existing_run:
             non_terminal_runs = self.hook.get_job_runs(
@@ -177,22 +177,50 @@ class DbtCloudRunJobOperator(BaseOperator):
                 },
             ).json()["data"]
+
             if non_terminal_runs:
-                self.run_id = non_terminal_runs[0]["id"]
+                run_id = non_terminal_runs[0]["id"]
                 job_run_url = non_terminal_runs[0]["href"]
+                return run_id, job_run_url
 
         is_retry = context["ti"].try_number != 1
 
-        if not self.reuse_existing_run or not non_terminal_runs:
-            trigger_job_response = self.hook.trigger_job_run(
-                account_id=self.account_id,
-                job_id=self.job_id,
-                cause=self.trigger_reason,
-                steps_override=self.steps_override,
-                schema_override=self.schema_override,
-                retry_from_failure=is_retry and self.retry_from_failure,
-                additional_run_config=self.additional_run_config,
+        trigger_job_response = self.hook.trigger_job_run(
+            account_id=self.account_id,
+            job_id=self.job_id,
+            cause=self.trigger_reason,
+            steps_override=self.steps_override,
+            schema_override=self.schema_override,
+            retry_from_failure=is_retry and self.retry_from_failure,
+            additional_run_config=self.additional_run_config,
+        )
+
+        run_id = trigger_job_response.json()["data"]["id"]
+        job_run_url = trigger_job_response.json()["data"]["href"]
+
+        return run_id, job_run_url
+
+    def _handle_terminal_status(self, status: int) -> int | None:
+
+        if status == DbtCloudJobRunStatus.SUCCESS.value:
+            self.log.info("Job run %s has completed successfully.", self.run_id)
+            return self.run_id
+
+        if status in (
+            DbtCloudJobRunStatus.CANCELLED.value,
+            DbtCloudJobRunStatus.ERROR.value,
+        ):
+            raise DbtCloudJobRunException(f"Job run {self.run_id} has failed or has been cancelled.")
+
+        return None
+
+    def execute(self, context: Context):
+        if self.trigger_reason is None:
+            self.trigger_reason = (
+                f"Triggered via Apache Airflow by task {self.task_id!r} in the {self.dag.dag_id} DAG."
             )
-            self.run_id = trigger_job_response.json()["data"]["id"]
-            job_run_url = trigger_job_response.json()["data"]["href"]
+
+        self.job_id = self._resolve_job_id()
+
+        self.run_id, job_run_url = self._get_or_trigger_run(context)
 
         # Push the ``job_run_url`` and ``job_run_id`` value to XCom regardless of what happens during execution.
@@ -243,12 +271,7 @@ class DbtCloudRunJobOperator(BaseOperator):
                     method_name="execute_complete",
                 )
-            elif job_run_status == DbtCloudJobRunStatus.SUCCESS.value:
-                self.log.info("Job run %s has completed successfully.", self.run_id)
-                return self.run_id
-            elif job_run_status in (
-                DbtCloudJobRunStatus.CANCELLED.value,
-                DbtCloudJobRunStatus.ERROR.value,
-            ):
-                raise DbtCloudJobRunException(f"Job run {self.run_id} has failed or has been cancelled.")
+            else:
+                return self._handle_terminal_status(job_run_status)
+
         else:
             if self.deferrable is True:
```

## Item 34

Commit subject: clean up useReducer code re dev indicator (#77354)
File: `packages/next/src/client/components/use-reducer.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/client/components/use-reducer.ts b/packages/next/src/client/components/use-reducer.ts
index 588c63b8c7..672f30d6a3 100644
--- a/packages/next/src/client/components/use-reducer.ts
+++ b/packages/next/src/client/components/use-reducer.ts
@@ -18,35 +18,37 @@ export function useUnwrapState(state: ReducerState): AppRouterState {
   return state
 }
-
 export function useReducer(
   actionQueue: AppRouterActionQueue
 ): [ReducerState, Dispatch<ReducerActions>] {
   const [state, setState] = React.useState<ReducerState>(actionQueue.state)
-  const actionDispatch = (action: ReducerActions) => {
-    actionQueue.dispatch(action, setState)
-  }
 
-  let syncDevRenderIndicator
+  const syncDevRenderIndicatorInDevelopment =
+    useSyncDevRenderIndicatorInDevelopment()
+
+  const dispatch = useCallback(
+    (action: ReducerActions) => {
+      syncDevRenderIndicatorInDevelopment(() =>
+        actionQueue.dispatch(action, setState)
+      )
+    },
+    [actionQueue, syncDevRenderIndicatorInDevelopment]
+  )
+
+  return [state, dispatch]
+}
+
+const PASS_THROUGH = (fn: () => void) => fn()
+
+const useSyncDevRenderIndicatorInDevelopment = () => {
   if (process.env.NODE_ENV !== 'production') {
     const useSyncDevRenderIndicator =
       require('./react-dev-overlay/utils/dev-indicator/use-sync-dev-render-indicator')
         .useSyncDevRenderIndicator as typeof import('./react-dev-overlay/utils/dev-indicator/use-sync-dev-render-indicator').useSyncDevRenderIndicator
+
     // eslint-disable-next-line react-hooks/rules-of-hooks
-    syncDevRenderIndicator = useSyncDevRenderIndicator()
+    const syncDevRenderIndicator = useSyncDevRenderIndicator()
+    return syncDevRenderIndicator
+  } else {
+    return PASS_THROUGH
   }
-
-  const dispatchCallback =
-    process.env.NODE_ENV !== 'production'
-      ? (action: ReducerActions) => {
-          syncDevRenderIndicator!(() => actionDispatch(action))
-        }
-      : actionDispatch
-
-  const dispatch = useCallback(dispatchCallback, [
-    actionQueue,
-    dispatchCallback,
-    syncDevRenderIndicator,
-  ])
-
-  return [state, dispatch]
 }
```

## Item 35

Commit subject: refactor(cli): standardize optional field shaping and ddl preview intent
File: `packages/1-framework/3-tooling/cli/src/commands/db-update.ts` (prisma/prisma)

```diff
diff --git a/packages/1-framework/3-tooling/cli/src/commands/db-update.ts b/packages/1-framework/3-tooling/cli/src/commands/db-update.ts
index 5723260af6..4bb5c48b62 100644
--- a/packages/1-framework/3-tooling/cli/src/commands/db-update.ts
+++ b/packages/1-framework/3-tooling/cli/src/commands/db-update.ts
@@ -45,5 +45,5 @@ function mapDbUpdateFailure(failure: DbUpdateFailure): CliStructuredError {
       why: failure.why ?? 'Migration runner failed',
       fix: 'Inspect the reported conflict, reconcile schema drift if needed, then re-run `prisma-next db update`',
-      ...(failure.meta ? { meta: failure.meta } : {}),
+      ...ifDefined('meta', failure.meta),
     });
   }
@@ -51,7 +51,7 @@ function mapDbUpdateFailure(failure: DbUpdateFailure): CliStructuredError {
   if (failure.code === 'DESTRUCTIVE_CHANGES') {
     return errorDestructiveChanges(failure.summary, {
-      ...(failure.why ? { why: failure.why } : {}),
+      ...ifDefined('why', failure.why),
       fix: 'Use `prisma-next db update --plan` to preview, then re-run with `--accept-data-loss` to apply destructive changes',
-      ...(failure.meta ? { meta: failure.meta } : {}),
+      ...ifDefined('meta', failure.meta),
     });
   }
@@ -110,22 +110,24 @@ async function executeDbUpdateCommand(
           operationClass: op.operationClass,
         })),
-        ...(result.value.plan.sql !== undefined ? { sql: result.value.plan.sql } : {}),
+        ...ifDefined('sql', result.value.plan.sql),
       },
-      ...(result.value.execution
-        ? {
-            execution: {
+      ...ifDefined(
+        'execution',
+        result.value.execution
+          ? {
               operationsPlanned: result.value.execution.operationsPlanned,
               operationsExecuted: result.value.execution.operationsExecuted,
-            },
-          }
-        : {}),
-      ...(result.value.marker
-        ? {
-            marker: {
+            }
+          : undefined,
+      ),
+      ...ifDefined(
+        'marker',
+        result.value.marker
+          ? {
               storageHash: result.value.marker.storageHash,
               ...ifDefined('profileHash', result.value.marker.profileHash),
-            },
-          }
-        : {}),
+            }
+          : undefined,
+      ),
       summary: result.value.summary,
       timings: { total: Date.now() - startTime },
```

## Item 36

Commit subject: refactor(examples/react/suspense): share the project queries between prefetching and 'useSuspenseQuery' with 'queryOptions' (#11990)
File: `examples/react/suspense/src/components/Projects.tsx` (TanStack/query)

```diff
diff --git a/examples/react/suspense/src/components/Projects.tsx b/examples/react/suspense/src/components/Projects.tsx
index 46b21b8f4..369ca02e2 100644
--- a/examples/react/suspense/src/components/Projects.tsx
+++ b/examples/react/suspense/src/components/Projects.tsx
@@ -1,5 +1,5 @@
 import React from 'react'
 import { noop, useQueryClient, useSuspenseQuery } from '@tanstack/react-query'
-import { fetchProject, fetchProjects } from '../queries'
+import { projectQueryOptions, projectsQueryOptions } from '../queries'
 import Button from './Button'
 import Spinner from './Spinner'
@@ -11,8 +11,5 @@ export default function Projects({
 }) {
   const queryClient = useQueryClient()
-  const { data, isFetching } = useSuspenseQuery({
-    queryKey: ['projects'],
-    queryFn: fetchProjects,
-  })
+  const { data, isFetching } = useSuspenseQuery(projectsQueryOptions)
 
   return (
@@ -25,8 +22,5 @@ export default function Projects({
               // Prefetch the project query
               queryClient
-                .query({
-                  queryKey: ['project', project.full_name],
-                  queryFn: () => fetchProject(project.full_name),
-                })
+                .query(projectQueryOptions(project.full_name))
                 .catch(noop)
               setActiveProject(project.full_name)
```

## Item 37

Commit subject: Cleanup rope conversion (#43407)
File: `src/transformers/models/solar_open/configuration_solar_open.py` (huggingface/transformers)

```diff
diff --git a/src/transformers/models/solar_open/configuration_solar_open.py b/src/transformers/models/solar_open/configuration_solar_open.py
index 6ed1c1207..e96af9c44 100644
--- a/src/transformers/models/solar_open/configuration_solar_open.py
+++ b/src/transformers/models/solar_open/configuration_solar_open.py
@@ -181,26 +181,4 @@ class SolarOpenConfig(PreTrainedConfig):
         super().__init__(**kwargs)
 
-    def convert_rope_params_to_dict(self, ignore_keys_at_rope_validation: set | None = None, **kwargs):
-        default_rope_params = RopeParameters(
-            rope_type="yarn",
-            factor=2.0,
-            original_max_position_embeddings=65_536,
-        )
-
-        rope_scaling = kwargs.pop("rope_scaling", None)
-        self.rope_parameters = rope_scaling or self.rope_parameters
-        self.rope_parameters = self.rope_parameters if self.rope_parameters is not None else default_rope_params
-
-        # Standardize and validate the correctness of rotary position embeddings parameters
-        self.rope_parameters.setdefault("rope_theta", kwargs.pop("rope_theta", self.default_theta))
-
-        if "partial_rotary_factor" in kwargs:
-            self.rope_parameters.setdefault("partial_rotary_factor", kwargs["partial_rotary_factor"])
-            ignore_keys_at_rope_validation = {"partial_rotary_factor"}
-
-        self.standardize_rope_params()
-        self.validate_rope(ignore_keys=ignore_keys_at_rope_validation)
-        return kwargs
-
 
 __all__ = ["SolarOpenConfig"]
```

## Item 38

Commit subject: refactor(cipherstash): replace blind JSON casts with typed-narrowing helpers
File: `packages/3-extensions/cipherstash/src/exports/control.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/cipherstash/src/exports/control.ts b/packages/3-extensions/cipherstash/src/exports/control.ts
index 66b5dc2d99..1d0aec418c 100644
--- a/packages/3-extensions/cipherstash/src/exports/control.ts
+++ b/packages/3-extensions/cipherstash/src/exports/control.ts
@@ -35,9 +35,5 @@ import { fileURLToPath } from 'node:url';
 import type { Contract } from '@prisma-next/contract/types';
 import type { SqlControlExtensionDescriptor } from '@prisma-next/family-sql/control';
-import type {
-  ContractSpace,
-  MigrationPlanOperation,
-} from '@prisma-next/framework-components/control';
-import type { MigrationMetadata } from '@prisma-next/migration-tools/metadata';
+import type { ContractSpace } from '@prisma-next/framework-components/control';
 import type { OnDiskMigrationPackage } from '@prisma-next/migration-tools/package';
 import type { SqlStorage } from '@prisma-next/sql-contract/types';
@@ -57,4 +53,9 @@ import {
 import { cipherstashPackMeta } from '../extension-metadata/descriptor-meta';
 import { cipherstashStringCodecHooks } from '../migration/cipherstash-codec';
+import {
+  asCipherstashContract,
+  asCipherstashMigrationMetadata,
+  asCipherstashMigrationOps,
+} from './contract-space-typing';
 
 /**
@@ -75,10 +76,10 @@ const baselinePackage: OnDiskMigrationPackage = {
   dirName: CIPHERSTASH_BASELINE_MIGRATION_NAME,
   dirPath: resolveMigrationDirPath(CIPHERSTASH_BASELINE_MIGRATION_NAME),
-  metadata: baselineMetadata as unknown as MigrationMetadata,
-  ops: baselineOps as unknown as readonly MigrationPlanOperation[],
+  metadata: asCipherstashMigrationMetadata(baselineMetadata),
+  ops: asCipherstashMigrationOps(baselineOps),
 };
 
 const cipherstashContractSpace: ContractSpace<Contract<SqlStorage>> = {
-  contractJson: contractJson as unknown as Contract<SqlStorage>,
+  contractJson: asCipherstashContract(contractJson),
   migrations: [baselinePackage],
   headRef,
```

## Item 39

Commit subject: CLN: Reduce and cleanup benchmarks/algorithms (#65651)
File: `asv_bench/benchmarks/algorithms.py` (pandas-dev/pandas)

```diff
diff --git a/asv_bench/benchmarks/algorithms.py b/asv_bench/benchmarks/algorithms.py
index 422ba520..cb699b53 100644
--- a/asv_bench/benchmarks/algorithms.py
+++ b/asv_bench/benchmarks/algorithms.py
@@ -13,20 +13,42 @@ for imp in ["pandas.util", "pandas.tools.hashing"]:
 
 
+def _make_factorize_data(dtype, N):
+    if dtype in ("int64", "Int64", "object"):
+        data = pd.Index(np.arange(N), dtype=dtype)
+    elif dtype == "float64":
+        data = pd.Index(np.random.randn(N), dtype=dtype)
+    elif dtype == "datetime64[ns]":
+        data = pd.date_range("2011-01-01", freq="h", periods=N)
+    elif dtype == "datetime64[ns, tz]":
+        data = pd.date_range("2011-01-01", freq="h", periods=N, tz="Asia/Tokyo")
+    elif dtype == "object_str":
+        data = pd.Index([f"i-{i}" for i in range(N)], dtype=object)
+    elif dtype == "string[pyarrow]":
+        data = pd.array(
+            pd.Index([f"i-{i}" for i in range(N)], dtype=object),
+            dtype="string[pyarrow]",
+        )
+    else:
+        raise NotImplementedError
+    return data
+
+
+_FACTORIZE_DTYPES = [
+    "int64",
+    "float64",
+    "object",
+    "object_str",
+    "datetime64[ns]",
+    "datetime64[ns, tz]",
+    "Int64",
+    "string[pyarrow]",
+]
+
+
 class Factorize:
     params = [
         [True, False],
         [True, False],
-        [
-            "int64",
-            "uint64",
-            "float64",
-            "object",
-            "object_str",
-            "datetime64[ns]",
-            "datetime64[ns, tz]",
-            "Int64",
-            "boolean",
-            "string[pyarrow]",
-        ],
+        _FACTORIZE_DTYPES,
     ]
     param_names = ["unique", "sort", "dtype"]
@@ -34,25 +56,5 @@ class Factorize:
     def setup(self, unique, sort, dtype):
         N = 10**5
-
-        if dtype in ["int64", "uint64", "Int64", "object"]:
-            data = pd.Index(np.arange(N), dtype=dtype)
-        elif dtype == "float64":
-            data = pd.Index(np.random.randn(N), dtype=dtype)
-        elif dtype == "boolean":
-            data = pd.array(np.random.randint(0, 2, N), dtype=dtype)
-        elif dtype == "datetime64[ns]":
-            data = pd.date_range("2011-01-01", freq="h", periods=N)
-        elif dtype == "datetime64[ns, tz]":
-            data = pd.date_range("2011-01-01", freq="h", periods=N, tz="Asia/Tokyo")
-        elif dtype == "object_str":
-            data = pd.Index([f"i-{i}" for i in range(N)], dtype=object)
-        elif dtype == "string[pyarrow]":
-            data = pd.array(
-                pd.Index([f"i-{i}" for i in range(N)], dtype=object),
-                dtype="string[pyarrow]",
-            )
-        else:
-            raise NotImplementedError
-
+        data = _make_factorize_data(dtype, N)
         if not unique:
             data = data.repeat(5)
@@ -62,6 +64,17 @@ class Factorize:
         pd.factorize(self.data, sort=sort)
 
-    def peakmem_factorize(self, unique, sort, dtype):
-        pd.factorize(self.data, sort=sort)
+
+class FactorizePeakmem:
+    # peakmem is driven by allocation patterns that vary by dtype; unique/sort
+    # are held fixed to keep this benchmark small.
+    params = _FACTORIZE_DTYPES
+    param_names = ["dtype"]
+
+    def setup(self, dtype):
+        N = 10**5
+        self.data = _make_factorize_data(dtype, N).repeat(5)
+
+    def peakmem_factorize(self, dtype):
+        pd.factorize(self.data, sort=False)
 
 
@@ -133,4 +146,8 @@ class DuplicatedMaskedArray:
 class Hashing:
     def setup_cache(self):
+        # setup_cache runs in a different sub-process where module-level setup is
+        # never called,so seed locally to keep the cached frame reproducible
+        # across runs.
+        np.random.seed(1234)
         N = 10**5
 
@@ -178,5 +195,5 @@ class Quantile:
         [0, 0.5, 1],
         ["linear", "nearest", "lower", "higher", "midpoint"],
-        ["float64", "int64", "uint64"],
+        ["float64", "int64"],
     ]
     param_names = ["quantile", "interpolation", "dtype"]
@@ -184,5 +201,5 @@ class Quantile:
     def setup(self, quantile, interpolation, dtype):
         N = 10**5
-        if dtype in ["int64", "uint64"]:
+        if dtype == "int64":
             data = np.arange(N, dtype=dtype)
         elif dtype == "float64":
```

## Item 40

Commit subject: Benchmark simplification (#42408)
File: `benchmark_v2/framework/data_classes.py` (huggingface/transformers)

```diff
diff --git a/benchmark_v2/framework/data_classes.py b/benchmark_v2/framework/data_classes.py
index 439c87c82..380acd466 100644
--- a/benchmark_v2/framework/data_classes.py
+++ b/benchmark_v2/framework/data_classes.py
@@ -90,4 +90,5 @@ class BenchmarkResult:
     def __init__(self) -> None:
         self.e2e_latency = []
+        self._timestamps = []
         self.time_to_first_token = []
         self.inter_token_latency = []
@@ -95,24 +96,27 @@ class BenchmarkResult:
         self.gpu_metrics = []
 
-    def compute_itl(self, token_generation_times: list[float]) -> list[float]:
-        return (token_generation_times[-1] - token_generation_times[0]) / len(token_generation_times)
-
     def accumulate(
         self,
         e2e_latency: float,
-        token_generation_times: list[float],
+        timestamps: list[float],
         shape_and_decoded_output: str,
         gpu_metrics: GPURawMetrics | None,
     ) -> None:
         self.e2e_latency.append(e2e_latency)
-        self.time_to_first_token.append(token_generation_times[0])
-        # inter-token latency is already an average in itself
-        self.inter_token_latency.append(self.compute_itl(token_generation_times))
+        self._timestamps.append(timestamps)
+        self._accumulate_ttft_and_itl(timestamps)
         self.shape_and_decoded_outputs.append(shape_and_decoded_output)
         self.gpu_metrics.append(gpu_metrics)
 
-    def to_dict(self) -> dict[str, None | int | float]:
-        # Save GPU metrics as None if it contains only None values
-        if all(gm is None for gm in self.gpu_metrics):
+    def _accumulate_ttft_and_itl(self, timestamps: list[float]) -> None:
+        timestamps = np.array(timestamps)
+        tftt = np.min(timestamps[:, 0])
+        itl = np.mean(timestamps[:, -1] - timestamps[:, 0]) / (timestamps.shape[1] - 1)
+        self.time_to_first_token.append(tftt)
+        self.inter_token_latency.append(itl)
+
+    def to_dict(self, summarized: bool = False) -> dict[str, Any]:
+        # Save GPU metrics as None if it contains only None values or if we are summarizing
+        if summarized or all(gm is None for gm in self.gpu_metrics):
             gpu_metrics = None
         else:
@@ -124,4 +128,5 @@ class BenchmarkResult:
             "shape_and_decoded_outputs": self.shape_and_decoded_outputs,
             "gpu_metrics": gpu_metrics,
+            "timestamps": None if summarized else self._timestamps,
         }
 
@@ -133,14 +138,17 @@ class BenchmarkResult:
         else:
             gpu_metrics = [GPURawMetrics.from_dict(gm) for gm in data["gpu_metrics"]]
+        # Handle timestamps, which can be saved as None to reduce file size
+        if data["timestamps"] is None:
+            timestamps = [None for _ in range(len(data["e2e_latency"]))]
+        else:
+            timestamps = data["timestamps"]
         # Create a new instance and accumulate the data
         new_instance = cls()
-        for i in range(len(data["e2e_latency"])):
-            new_instance.accumulate(
-                e2e_latency=data["e2e_latency"][i],
-                time_to_first_token=data["time_to_first_token"][i],
-                inter_token_latency=data["inter_token_latency"][i],
-                shape_and_decoded_output=data["shape_and_decoded_outputs"][i],
-                gpu_metrics=gpu_metrics[i],
-            )
+        new_instance.e2e_latency = data["e2e_latency"]
+        new_instance._timestamps = timestamps
+        new_instance.time_to_first_token = data["time_to_first_token"]
+        new_instance.inter_token_latency = data["inter_token_latency"]
+        new_instance.shape_and_decoded_outputs = data["shape_and_decoded_outputs"]
+        new_instance.gpu_metrics = gpu_metrics
         return new_instance
```
