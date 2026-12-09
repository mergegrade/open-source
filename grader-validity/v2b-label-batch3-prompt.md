# V2b labels, batch 3: 40 'refactor' file changes

You are reviewing commits from open-source projects. For each item below, read the commit subject and the diff of one file, then decide:

**Is this a change that keeps the program's behaviour and aims at clearer or simpler code?**

- Answer **Y** if the change is a behaviour-preserving restructuring, renaming, simplification, deduplication or clean-up of this file.
- Answer **N** if it adds or removes a feature, fixes a bug, changes output, API or behaviour, or is mainly something else (dependency bump, formatting only, moving code to another file without improving it).
- Judge only from what you see. If the diff is cut, judge from the visible part.

Reply with a table only: `| item | Y/N | one-line reason |`, one row per item, all 40 rows. Use the item numbers as written.

## Item 81

Commit subject: refactor(cli): factor applyAggregate primitive out of executeAggregateApply (M6 T6.4 prep)
File: `packages/1-framework/3-tooling/cli/src/control-api/operations/db-apply-aggregate.ts` (prisma/prisma)

```diff
diff --git a/packages/1-framework/3-tooling/cli/src/control-api/operations/db-apply-aggregate.ts b/packages/1-framework/3-tooling/cli/src/control-api/operations/db-apply-aggregate.ts
index 7f1e6391d7..e8ceb373cd 100644
--- a/packages/1-framework/3-tooling/cli/src/control-api/operations/db-apply-aggregate.ts
+++ b/packages/1-framework/3-tooling/cli/src/control-api/operations/db-apply-aggregate.ts
@@ -7,15 +7,9 @@ import type {
   MigrationOperationPolicy,
   MigrationPlanOperation,
-  MultiSpaceCapableRunner,
-  MultiSpaceRunnerPerSpaceOptions,
   OperationPreview,
   TargetMigrationsCapability,
 } from '@prisma-next/framework-components/control';
+import { hasOperationPreview } from '@prisma-next/framework-components/control';
 import {
-  hasMultiSpaceRunner,
-  hasOperationPreview,
-} from '@prisma-next/framework-components/control';
-import {
-  type AggregatePerSpacePlan,
   type AggregatePlannerError,
   type ContractSpaceAggregate,
@@ -24,5 +18,5 @@ import {
 import { ifDefined } from '@prisma-next/utils/defined';
 import { notOk, ok } from '@prisma-next/utils/result';
-import { CliStructuredError, errorRunnerFailed } from '../../utils/cli-errors';
+import { CliStructuredError } from '../../utils/cli-errors';
 import {
   type BuildAggregateInputs,
@@ -39,4 +33,5 @@ import type {
   OnControlProgress,
 } from '../types';
+import { applyAggregate, buildPerSpaceBreakdown, collectOrdered } from './apply-aggregate';
 import { stripOperations } from './migration-helpers';
 
@@ -44,10 +39,11 @@ import { stripOperations } from './migration-helpers';
  * Span IDs emitted via `onProgress` during the aggregate apply flow.
  * Stable identifiers consumed by the structured-output renderer and by
- * tests asserting on span ids.
+ * tests asserting on span ids. The `apply` span itself is owned by
+ * the {@link applyAggregate} primitive — only the introspect / plan
+ * spans are emitted directly here.
  */
 const SPAN_IDS = {
   introspect: 'introspect',
   plan: 'plan',
-  apply: 'apply',
 } as const;
 
@@ -208,124 +204,47 @@ export async function executeAggregateApply<TFamilyId extends string, TTargetId
   }
 
-  // 5. Apply mode: dispatch into the multi-space runner.
-  const runner = migrations.createRunner(familyInstance);
-  if (!hasMultiSpaceRunner(runner)) {
-    throw errorRunnerFailed(
-      `Runner for target "${aggregate.targetId}" does not implement \`executeAcrossSpaces\``,
-      {
-        why: `${action === 'dbInit' ? 'db init' : 'db update'} requires multi-space-capable runners (today: every SQL family runner).`,
-      },
-    );
-  }
-
-  onProgress?.({
+  // 5. Apply mode: hand off to the shared `applyAggregate` primitive.
+  // The runner-driving tail is identical for `db init` / `db update` /
+  // `migration apply` — only how each caller produces `perSpacePlans`
+  // differs (synth + graph-walk via planAggregate here; graph-walk
+  // only for migration apply). See M6 sub-spec § Required changes 1.
+  const applied = await applyAggregate({
+    aggregate,
+    perSpacePlans: planResult.value.perSpace,
+    applyOrder: planResult.value.applyOrder,
+    driver,
+    familyInstance,
+    migrations,
+    frameworkComponents,
+    policy,
     action,
-    kind: 'spanStart',
-    spanId: SPAN_IDS.apply,
-    label: 'Applying migration plan across spaces',
+    ...ifDefined('onProgress', onProgress),
   });
-
-  const perSpaceOptions: MultiSpaceRunnerPerSpaceOptions<TFamilyId, TTargetId>[] =
-    orderedResolutions.map((r) => ({
-      space: r.spaceId,
-      plan: r.entry.plan,
-      driver,
-      destinationContract: r.entry.destinationContract,
-      policy,
-      executionChecks: { prechecks: false, postchecks: false, idempotencyChecks: false },
-      frameworkComponents,
-      // Per-space post-apply schema verification is non-strict: each
-      // space's `destinationContract` describes only its own slice; a
-      // strict verifier would treat every other space's tables as
-      // `extras`. Tolerant mode still catches missing tables / columns.
-      // SQL family runners read `strictVerification` via structural
-      // typing.
-      strictVerification: false,
-    })) as MultiSpaceRunnerPerSpaceOptions<TFamilyId, TTargetId>[];
-
-  const runnerResult = await (
-    runner as MultiSpaceCapableRunner<TFamilyId, TTargetId>
-  ).executeAcrossSpaces({ driver, perSpaceOptions });
-
-  if (!runnerResult.ok) {
-    onProgress?.({ action, kind: 'spanEnd', spanId: SPAN_IDS.apply, outcome: 'error' });
+  if (!applied.ok) {
     return buildRunnerFailure({
-      summary: runnerResult.failure.summary,
-      ...ifDefined('why', runnerResult.failure.why),
-      meta: {
-        ...(runnerResult.failure.meta ?? {}),
-        failingSpace: runnerResult.failure.failingSpace,
-      },
+      summary: applied.failure.summary,
+      ...ifDefined('why', applied.failure.why),
+      meta: applied.failure.meta,
     });
   }
-  onProgress?.({ action, kind: 'spanEnd', spanId: SPAN_IDS.apply, outcome: 'ok' });
-
-  const totalOpsPlanned = runnerResult.value.perSpaceResults.reduce(
-    (sum, r) => sum + r.value.operationsPlanned,
-    0,
-  );
-  const totalOpsExecuted = runnerResult.value.perSpaceResults.reduce(
-    (sum, r) => sum + r.value.operationsExecuted,
-    0,
-  );
 
-  const aggregateOps = orderedResolutions.flatMap((r) => r.entry.displayOps);
-  const perSpace = buildPerSpaceBreakdown(orderedResolutions, aggregate.app.spaceId, {
-    includeMarkers: true,
-  });
+  const aggregateOps = applied.value.orderedResolutions.flatMap((r) => r.entry.displayOps);
   const summary =
     action === 'dbInit'
-      ? `Applied ${totalOpsExecuted} operation(s) across ${orderedResolutions.length} space(s), database signed`
-      : totalOpsExecuted === 0
-        ? `Database already matches contract across ${orderedResolutions.length} space(s), signature updated`
-        : `Applied ${totalOpsExecuted} operation(s) across ${orderedResolutions.length} space(s), signature updated`;
+      ? `Applied ${applied.value.totalOpsExecuted} operation(s) across ${applied.value.orderedResolutions.length} space(s), database signed`
+      : applied.value.totalOpsExecuted === 0
+        ? `Database already matches contract across ${applied.value.orderedResolutions.length} space(s), signature updated`
+        : `Applied ${applied.value.totalOpsExecuted} operation(s) across ${applied.value.orderedResolutions.length} space(s), signature updated`;
 
   return wrapApplyResult({
     operations: aggregateOps,
     destination: appPlan.destination,
-    operationsPlanned: totalOpsPlanned,
-    operationsExecuted: totalOpsExecuted,
-    perSpace,
+    operationsPlanned: applied.value.totalOpsPlanned,
+    operationsExecuted: applied.value.totalOpsExecuted,
+    perSpace: applied.value.perSpace,
     summary,
   });
 }
(diff cut at 160 lines)
```

## Item 82

Commit subject: refactor(optimizer): simplify `rolldownCjsExternalPlugin` (#21450)
File: `packages/vite/src/node/optimizer/rolldownDepPlugin.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/optimizer/rolldownDepPlugin.ts b/packages/vite/src/node/optimizer/rolldownDepPlugin.ts
index 71d7124e..9aad39c9 100644
--- a/packages/vite/src/node/optimizer/rolldownDepPlugin.ts
+++ b/packages/vite/src/node/optimizer/rolldownDepPlugin.ts
@@ -306,9 +306,19 @@ const matchesEntireLine = (text: string) => `^${escapeRegex(text)}$`
 
 // rolldown (and esbuild) doesn't transpile `require('foo')` into `import` statements if 'foo' is externalized
-// https://github.com/evanw/esbuild/issues/566#issuecomment-735551834
+// https://rolldown.rs/in-depth/bundling-cjs#require-external-modules
 export function rolldownCjsExternalPlugin(
   externals: string[],
   platform: 'node' | 'browser' | 'neutral',
-): Plugin {
+): Plugin | undefined {
+  // Skip this plugin for `platform: 'node'` as `require` is available in Node
+  // and that is more accurate than converting to `import`
+  if (platform === 'node') {
+    return undefined
+  }
+
+  // Apply this plugin for `platform: 'browser'` as `require` is not available in browser and
+  // converting to `import` would be necessary to make the code work
+  platform satisfies 'browser' | 'neutral'
+
   const filter = new RegExp(externals.map(matchesEntireLine).join('|'))
 
@@ -324,19 +334,13 @@ export function rolldownCjsExternalPlugin(
           }
         }
-
-        if (filter.test(id)) {
-          const kind = options.kind
-          // preserve `require` for node because it's more accurate than converting it to import
-          if (kind === 'require-call' && platform !== 'node') {
-            return {
-              id: cjsExternalFacadeNamespace + id,
-            }
-          }
-
+        if (options.kind === 'require-call') {
           return {
-            id,
-            external: 'absolute',
+            id: cjsExternalFacadeNamespace + id,
           }
         }
+        return {
+          id,
+          external: 'absolute',
+        }
       },
     },
@@ -344,12 +348,10 @@ export function rolldownCjsExternalPlugin(
       filter: { id: prefixRegex(cjsExternalFacadeNamespace) },
       handler(id) {
-        if (id.startsWith(cjsExternalFacadeNamespace)) {
-          const idWithoutNamespace = id.slice(cjsExternalFacadeNamespace.length)
-          return {
-            code: `\
+        const idWithoutNamespace = id.slice(cjsExternalFacadeNamespace.length)
+        return {
+          code: `\
 import * as m from ${JSON.stringify(nonFacadePrefix + idWithoutNamespace)};
 module.exports = ${isNodeBuiltin(idWithoutNamespace) ? 'm.default' : '{ ...m }'};
 `,
-          }
         }
       },
```

## Item 83

Commit subject: refactor(migration-tools): contractSpaceFromJson helper; drop as-unknown-as casts in extension descriptors
File: `packages/3-extensions/cipherstash/src/exports/control.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/cipherstash/src/exports/control.ts b/packages/3-extensions/cipherstash/src/exports/control.ts
index abf91f66b5..eda3d3ab88 100644
--- a/packages/3-extensions/cipherstash/src/exports/control.ts
+++ b/packages/3-extensions/cipherstash/src/exports/control.ts
@@ -31,10 +31,5 @@
 import type { Contract } from '@prisma-next/contract/types';
 import type { SqlControlExtensionDescriptor } from '@prisma-next/family-sql/control';
-import type {
-  ContractSpace,
-  MigrationPackage,
-  MigrationPlanOperation,
-} from '@prisma-next/framework-components/control';
-import type { MigrationMetadata } from '@prisma-next/migration-tools/metadata';
+import { contractSpaceFromJson } from '@prisma-next/migration-tools/spaces';
 import type { SqlStorage } from '@prisma-next/sql-contract/types';
 import baselineMetadata from '../../migrations/20260601T0000_install_eql_bundle/migration.json' with {
@@ -53,22 +48,15 @@ import { cipherstashPackMeta } from '../extension-metadata/descriptor-meta';
 import { cipherstashStringCodecHooks } from '../migration/cipherstash-codec';
 
-// JSON-imported values lose the workspace's branded types
-// (e.g. `StorageHashBase<string>`, `MigrationPlanOperation` discriminants),
-// so we cast through `unknown` here. The values themselves are the same
-// canonical artefacts the application's contract / migration runners
-// produce and re-validate at runtime — the descriptor is just a
-// pass-through wiring layer between the on-disk JSON and the framework's
-// typed surface.
-const baselinePackage: MigrationPackage = {
-  dirName: CIPHERSTASH_BASELINE_MIGRATION_NAME,
-  metadata: baselineMetadata as unknown as MigrationMetadata,
-  ops: baselineOps as unknown as readonly MigrationPlanOperation[],
-};
-
-const cipherstashContractSpace: ContractSpace<Contract<SqlStorage>> = {
-  contractJson: contractJson as unknown as Contract<SqlStorage>,
-  migrations: [baselinePackage],
+const cipherstashContractSpace = contractSpaceFromJson<Contract<SqlStorage>>({
+  contractJson,
+  migrations: [
+    {
+      dirName: CIPHERSTASH_BASELINE_MIGRATION_NAME,
+      metadata: baselineMetadata,
+      ops: baselineOps,
+    },
+  ],
   headRef,
-};
+});
 
 const cipherstashExtensionDescriptor: SqlControlExtensionDescriptor<'postgres'> = {
```

## Item 84

Commit subject: refactor(migration-tools): contractSpaceFromJson helper; drop as-unknown-as casts in extension descriptors
File: `packages/3-extensions/pgvector/src/exports/control.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/pgvector/src/exports/control.ts b/packages/3-extensions/pgvector/src/exports/control.ts
index c998db7c9c..28c4293c3a 100644
--- a/packages/3-extensions/pgvector/src/exports/control.ts
+++ b/packages/3-extensions/pgvector/src/exports/control.ts
@@ -36,10 +36,5 @@ import type {
   SqlControlExtensionDescriptor,
 } from '@prisma-next/family-sql/control';
-import type {
-  ContractSpace,
-  MigrationPackage,
-  MigrationPlanOperation,
-} from '@prisma-next/framework-components/control';
-import type { MigrationMetadata } from '@prisma-next/migration-tools/metadata';
+import { contractSpaceFromJson } from '@prisma-next/migration-tools/spaces';
 import type { SqlStorage } from '@prisma-next/sql-contract/types';
 import baselineMetadata from '../../migrations/20260601T0000_install_vector_extension/migration.json' with {
@@ -78,22 +73,15 @@ const vectorControlPlaneHooks: CodecControlHooks = {
 };
 
-// JSON-imported values lose the workspace's branded types
-// (e.g. `StorageHashBase<string>`, `MigrationPlanOperation` discriminants),
-// so we cast through `unknown` here. The values themselves are the same
-// canonical artefacts the application's contract / migration runners
-// produce and re-validate at runtime — the descriptor is just a
-// pass-through wiring layer between the on-disk JSON and the framework's
-// typed surface.
-const baselinePackage: MigrationPackage = {
-  dirName: BASELINE_DIR_NAME,
-  metadata: baselineMetadata as unknown as MigrationMetadata,
-  ops: baselineOps as unknown as readonly MigrationPlanOperation[],
-};
-
-const pgvectorContractSpace: ContractSpace<Contract<SqlStorage>> = {
-  contractJson: contractJson as unknown as Contract<SqlStorage>,
-  migrations: [baselinePackage],
+const pgvectorContractSpace = contractSpaceFromJson<Contract<SqlStorage>>({
+  contractJson,
+  migrations: [
+    {
+      dirName: BASELINE_DIR_NAME,
+      metadata: baselineMetadata,
+      ops: baselineOps,
+    },
+  ],
   headRef,
-};
+});
 
 const pgvectorExtensionDescriptor: SqlControlExtensionDescriptor<'postgres'> = {
```

## Item 85

Commit subject: refactor(examples/solid/{basic,basic-graphql-request}): inline 'createPosts' and 'createPost' that only wrap 'useQuery' (#12378)
File: `examples/solid/basic-graphql-request/src/index.tsx` (TanStack/query)

```diff
diff --git a/examples/solid/basic-graphql-request/src/index.tsx b/examples/solid/basic-graphql-request/src/index.tsx
index d935b161f..ededef7e8 100644
--- a/examples/solid/basic-graphql-request/src/index.tsx
+++ b/examples/solid/basic-graphql-request/src/index.tsx
@@ -9,5 +9,5 @@ import { For, Match, Show, Switch, createSignal } from 'solid-js'
 import { render } from 'solid-js/web'
 import { postsQueries } from './services/posts/queries'
-import type { Accessor, Setter } from 'solid-js'
+import type { Setter } from 'solid-js'
 
 const queryClient = new QueryClient()
@@ -36,10 +36,6 @@ function App() {
 }
 
-function createPosts() {
-  return useQuery(() => postsQueries.list())
-}
-
 function Posts(props: { setPostId: Setter<string | null> }) {
-  const state = createPosts()
+  const state = useQuery(() => postsQueries.list())
 
   return (
@@ -89,10 +85,6 @@ function Posts(props: { setPostId: Setter<string | null> }) {
 }
 
-function createPost(postId: Accessor<string>) {
-  return useQuery(() => postsQueries.detail(postId()))
-}
-
 function Post(props: { postId: string; setPostId: Setter<string | null> }) {
-  const state = createPost(() => props.postId)
+  const state = useQuery(() => postsQueries.detail(props.postId))
 
   return (
```

## Item 86

Commit subject: chore: Refactor doBoundsIntersect (#9657)
File: `packages/element/src/collision.ts` (excalidraw/excalidraw)

```diff
diff --git a/packages/element/src/collision.ts b/packages/element/src/collision.ts
index 5ae7753..cc15947 100644
--- a/packages/element/src/collision.ts
+++ b/packages/element/src/collision.ts
@@ -12,5 +12,4 @@ import {
   vectorNormalize,
   vectorScale,
-  doBoundsIntersect,
 } from "@excalidraw/math";
 
@@ -20,5 +19,10 @@ import {
 } from "@excalidraw/math/ellipse";
 
-import type { GlobalPoint, LineSegment, Radians } from "@excalidraw/math";
+import type {
+  Curve,
+  GlobalPoint,
+  LineSegment,
+  Radians,
+} from "@excalidraw/math";
 
 import type { FrameNameBounds } from "@excalidraw/excalidraw/types";
@@ -27,6 +31,8 @@ import { isPathALoop } from "./utils";
 import {
   type Bounds,
+  doBoundsIntersect,
   elementCenterPoint,
   getCenterForBounds,
+  getCubicBezierCurveBound,
   getElementBounds,
 } from "./bounds";
@@ -256,4 +262,64 @@ export const intersectElementWithLineSegment = (
 };
 
+const curveIntersections = (
+  curves: Curve<GlobalPoint>[],
+  segment: LineSegment<GlobalPoint>,
+  intersections: GlobalPoint[],
+  center: GlobalPoint,
+  angle: Radians,
+  onlyFirst = false,
+) => {
+  for (const c of curves) {
+    // Optimize by doing a cheap bounding box check first
+    const b1 = getCubicBezierCurveBound(c[0], c[1], c[2], c[3]);
+    const b2 = [
+      Math.min(segment[0][0], segment[1][0]),
+      Math.min(segment[0][1], segment[1][1]),
+      Math.max(segment[0][0], segment[1][0]),
+      Math.max(segment[0][1], segment[1][1]),
+    ] as Bounds;
+
+    if (!doBoundsIntersect(b1, b2)) {
+      continue;
+    }
+
+    const hits = curveIntersectLineSegment(c, segment);
+
+    if (hits.length > 0) {
+      for (const j of hits) {
+        intersections.push(pointRotateRads(j, center, angle));
+      }
+
+      if (onlyFirst) {
+        return intersections;
+      }
+    }
+  }
+
+  return intersections;
+};
+
+const lineIntersections = (
+  lines: LineSegment<GlobalPoint>[],
+  segment: LineSegment<GlobalPoint>,
+  intersections: GlobalPoint[],
+  center: GlobalPoint,
+  angle: Radians,
+  onlyFirst = false,
+) => {
+  for (const l of lines) {
+    const intersection = lineSegmentIntersectionPoints(l, segment);
+    if (intersection) {
+      intersections.push(pointRotateRads(intersection, center, angle));
+
+      if (onlyFirst) {
+        return intersections;
+      }
+    }
+  }
+
+  return intersections;
+};
+
 const intersectLinearOrFreeDrawWithLineSegment = (
   element: ExcalidrawLinearElement | ExcalidrawFreeDrawElement,
@@ -261,6 +327,8 @@ const intersectLinearOrFreeDrawWithLineSegment = (
   onlyFirst = false,
 ): GlobalPoint[] => {
+  // NOTE: This is the only one which return the decomposed elements
+  // rotated! This is due to taking advantage of roughjs definitions.
   const [lines, curves] = deconstructLinearOrFreeDrawElement(element);
-  const intersections = [];
+  const intersections: GlobalPoint[] = [];
 
   for (const l of lines) {
@@ -276,4 +344,17 @@ const intersectLinearOrFreeDrawWithLineSegment = (
 
   for (const c of curves) {
+    // Optimize by doing a cheap bounding box check first
+    const b1 = getCubicBezierCurveBound(c[0], c[1], c[2], c[3]);
+    const b2 = [
+      Math.min(segment[0][0], segment[1][0]),
+      Math.min(segment[0][1], segment[1][1]),
+      Math.max(segment[0][0], segment[1][0]),
+      Math.max(segment[0][1], segment[1][1]),
+    ] as Bounds;
+
+    if (!doBoundsIntersect(b1, b2)) {
+      continue;
+    }
+
     const hits = curveIntersectLineSegment(c, segment);
 
@@ -293,5 +374,5 @@ const intersectRectanguloidWithLineSegment = (
   element: ExcalidrawRectanguloidElement,
   elementsMap: ElementsMap,
-  l: LineSegment<GlobalPoint>,
+  segment: LineSegment<GlobalPoint>,
   offset: number = 0,
   onlyFirst = false,
@@ -301,13 +382,14 @@ const intersectRectanguloidWithLineSegment = (
   // instead. It's all the same distance-wise.
   const rotatedA = pointRotateRads<GlobalPoint>(
-    l[0],
+    segment[0],
     center,
     -element.angle as Radians,
   );
   const rotatedB = pointRotateRads<GlobalPoint>(
-    l[1],
+    segment[1],
     center,
     -element.angle as Radians,
   );
+  const rotatedIntersector = lineSegment(rotatedA, rotatedB);
 
   // Get the element's building components we can test against
@@ -316,31 +398,25 @@ const intersectRectanguloidWithLineSegment = (
   const intersections: GlobalPoint[] = [];
 
-  for (const s of sides) {
-    const intersection = lineSegmentIntersectionPoints(
-      lineSegment(rotatedA, rotatedB),
-      s,
-    );
-    if (intersection) {
-      intersections.push(pointRotateRads(intersection, center, element.angle));
+  lineIntersections(
+    sides,
(diff cut at 160 lines)
```

## Item 87

Commit subject: refactor: extract Mongo polymorphism resolution to immutable style
File: `packages/2-mongo-family/2-authoring/contract-psl/src/interpreter.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo-family/2-authoring/contract-psl/src/interpreter.ts b/packages/2-mongo-family/2-authoring/contract-psl/src/interpreter.ts
index 4a1ee5992a..ca918a7667 100644
--- a/packages/2-mongo-family/2-authoring/contract-psl/src/interpreter.ts
+++ b/packages/2-mongo-family/2-authoring/contract-psl/src/interpreter.ts
@@ -56,4 +56,206 @@ function resolveCollectionName(model: PslModel): string {
 }
 
+interface MongoModelEntry {
+  readonly fields: Record<string, ContractField>;
+  readonly relations: Record<string, ContractReferenceRelation>;
+  readonly storage: { readonly collection: string };
+  readonly discriminator?: { readonly field: string };
+  readonly variants?: Record<string, { readonly value: string }>;
+  readonly base?: string;
+}
+
+type DiscriminatorDeclaration = { readonly fieldName: string; readonly span: PslModel['span'] };
+type BaseDeclaration = {
+  readonly baseName: string;
+  readonly value: string;
+  readonly collectionName: string;
+  readonly span: PslModel['span'];
+};
+
+function collectPolymorphismDeclarations(
+  document: ParsePslDocumentResult,
+  sourceId: string,
+  diagnostics: ContractSourceDiagnostic[],
+): {
+  discriminatorDeclarations: Map<string, DiscriminatorDeclaration>;
+  baseDeclarations: Map<string, BaseDeclaration>;
+} {
+  const discriminatorDeclarations = new Map<string, DiscriminatorDeclaration>();
+  const baseDeclarations = new Map<string, BaseDeclaration>();
+
+  for (const pslModel of document.ast.models) {
+    for (const attr of pslModel.attributes) {
+      if (attr.name === 'discriminator') {
+        const fieldName = getPositionalArgument(attr);
+        if (!fieldName) {
+          diagnostics.push({
+            code: 'PSL_INVALID_ATTRIBUTE_ARGUMENT',
+            message: `Model "${pslModel.name}" @@discriminator requires a field name argument`,
+            sourceId,
+            span: attr.span,
+          });
+          continue;
+        }
+        discriminatorDeclarations.set(pslModel.name, { fieldName, span: attr.span });
+      }
+      if (attr.name === 'base') {
+        const baseName = getPositionalArgument(attr, 0);
+        const rawValue = getPositionalArgument(attr, 1);
+        if (!baseName || !rawValue) {
+          diagnostics.push({
+            code: 'PSL_INVALID_ATTRIBUTE_ARGUMENT',
+            message: `Model "${pslModel.name}" @@base requires two arguments: base model name and discriminator value`,
+            sourceId,
+            span: attr.span,
+          });
+          continue;
+        }
+        const value = parseQuotedStringLiteral(rawValue);
+        if (value === undefined) {
+          diagnostics.push({
+            code: 'PSL_INVALID_ATTRIBUTE_ARGUMENT',
+            message: `Model "${pslModel.name}" @@base discriminator value must be a quoted string literal`,
+            sourceId,
+            span: attr.span,
+          });
+          continue;
+        }
+        const collectionName = resolveCollectionName(pslModel);
+        baseDeclarations.set(pslModel.name, { baseName, value, collectionName, span: attr.span });
+      }
+    }
+  }
+
+  return { discriminatorDeclarations, baseDeclarations };
+}
+
+function resolvePolymorphism(input: {
+  models: Record<string, MongoModelEntry>;
+  roots: Record<string, string>;
+  document: ParsePslDocumentResult;
+  discriminatorDeclarations: Map<string, DiscriminatorDeclaration>;
+  baseDeclarations: Map<string, BaseDeclaration>;
+  modelNames: ReadonlySet<string>;
+  sourceId: string;
+}): {
+  models: Record<string, MongoModelEntry>;
+  roots: Record<string, string>;
+  diagnostics: ContractSourceDiagnostic[];
+} {
+  const { discriminatorDeclarations, baseDeclarations, modelNames, sourceId, document } = input;
+  let patched = input.models;
+  let roots = input.roots;
+  const diagnostics: ContractSourceDiagnostic[] = [];
+
+  for (const [modelName, decl] of discriminatorDeclarations) {
+    if (baseDeclarations.has(modelName)) {
+      diagnostics.push({
+        code: 'PSL_DISCRIMINATOR_AND_BASE',
+        message: `Model "${modelName}" cannot have both @@discriminator and @@base`,
+        sourceId,
+        span: decl.span,
+      });
+      continue;
+    }
+
+    const model = patched[modelName];
+    if (!model) continue;
+
+    if (!Object.hasOwn(model.fields, decl.fieldName)) {
+      diagnostics.push({
+        code: 'PSL_DISCRIMINATOR_FIELD_NOT_FOUND',
+        message: `Discriminator field "${decl.fieldName}" is not a field on model "${modelName}"`,
+        sourceId,
+        span: decl.span,
+      });
+      continue;
+    }
+
+    const variants: Record<string, { readonly value: string }> = {};
+    for (const [variantName, baseDecl] of baseDeclarations) {
+      if (baseDecl.baseName !== modelName) continue;
+      variants[variantName] = { value: baseDecl.value };
+    }
+
+    if (Object.keys(variants).length === 0) {
+      diagnostics.push({
+        code: 'PSL_ORPHANED_DISCRIMINATOR',
+        message: `Model "${modelName}" has @@discriminator but no variant models declare @@base(${modelName}, ...)`,
+        sourceId,
+        span: decl.span,
+      });
+      continue;
+    }
+
+    patched = {
+      ...patched,
+      [modelName]: { ...model, discriminator: { field: decl.fieldName }, variants },
+    };
+  }
+
+  for (const [variantName, baseDecl] of baseDeclarations) {
+    if (!modelNames.has(baseDecl.baseName)) {
+      diagnostics.push({
+        code: 'PSL_BASE_TARGET_NOT_FOUND',
+        message: `Model "${variantName}" @@base references non-existent model "${baseDecl.baseName}"`,
+        sourceId,
+        span: baseDecl.span,
+      });
+      continue;
+    }
+
+    if (!discriminatorDeclarations.has(baseDecl.baseName)) {
+      diagnostics.push({
+        code: 'PSL_ORPHANED_BASE',
+        message: `Model "${variantName}" declares @@base(${baseDecl.baseName}, ...) but "${baseDecl.baseName}" has no @@discriminator`,
(diff cut at 160 lines)
```

## Item 88

Commit subject: refactor(sql-runtime): switch encode/decode dispatch to ContractCodecRegistry (Phase B TB.11-TB.12)
File: `packages/2-sql/5-runtime/src/codecs/decoding.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/5-runtime/src/codecs/decoding.ts b/packages/2-sql/5-runtime/src/codecs/decoding.ts
index 5aba49fe2d..f6c186bd4b 100644
--- a/packages/2-sql/5-runtime/src/codecs/decoding.ts
+++ b/packages/2-sql/5-runtime/src/codecs/decoding.ts
@@ -9,4 +9,5 @@ import type {
   Codec,
   CodecRegistry,
+  ContractCodecRegistry,
   ProjectionItem,
   SqlCodecCallContext,
@@ -41,5 +42,43 @@ function projectionListFromAst(ast: AnyQueryAst): ReadonlyArray<ProjectionItem>
 }
 
-function buildDecodeContext(plan: SqlExecutionPlan, registry: CodecRegistry): DecodeContext {
+/**
+ * Resolve the per-cell codec for a projection item.
+ *
+ * Phase B: when a `(table, column)` ref is available for the projection,
+ * prefer `contractCodecs.forColumn(table, column)` — that's the per-
+ * instance resolved codec materialized from the codec descriptor's
+ * factory at context-construction time (carries any per-instance state
+ * such as the compiled JSON-Schema validator). When the projection
+ * resolves to a non-`column-ref` expression (computed projections, raw
+ * SQL aliases) but still carries a codec id (ADR 205 stamps every
+ * `ProjectionItem` with the producer's codec id), fall back to the
+ * codec-id-keyed `forCodecId(codecId)` lookup, which itself falls back
+ * to the legacy `CodecRegistry` for codec ids the contract walk
+ * couldn't resolve.
+ *
+ * Codec-registry-unification spec § AC-4.
+ */
+function resolveProjectionCodec(
+  item: ProjectionItem,
+  registry: CodecRegistry,
+  contractCodecs: ContractCodecRegistry | undefined,
+): Codec | undefined {
+  if (item.expr.kind === 'column-ref' && contractCodecs) {
+    const byColumn = contractCodecs.forColumn(item.expr.table, item.expr.column);
+    if (byColumn) return byColumn;
+  }
+  if (item.codecId) {
+    const fromContract = contractCodecs?.forCodecId(item.codecId);
+    if (fromContract) return fromContract;
+    return registry.get(item.codecId);
+  }
+  return undefined;
+}
+
+function buildDecodeContext(
+  plan: SqlExecutionPlan,
+  registry: CodecRegistry,
+  contractCodecs: ContractCodecRegistry | undefined,
+): DecodeContext {
   if (!isAstBackedPlan(plan)) {
     return {
@@ -69,9 +108,7 @@ function buildDecodeContext(plan: SqlExecutionPlan, registry: CodecRegistry): De
     aliases.push(item.alias);
 
-    if (item.codecId) {
-      const codec = registry.get(item.codecId);
-      if (codec) {
-        codecs.set(item.alias, codec);
-      }
+    const codec = resolveProjectionCodec(item, registry, contractCodecs);
+    if (codec) {
+      codecs.set(item.alias, codec);
     }
 
@@ -253,9 +290,10 @@ export async function decodeRow(
   jsonValidators: JsonSchemaValidatorRegistry | undefined,
   rowCtx: SqlCodecCallContext,
+  contractCodecs?: ContractCodecRegistry,
 ): Promise<Record<string, unknown>> {
   checkAborted(rowCtx, 'decode');
   const signal = rowCtx.signal;
 
-  const decodeCtx = buildDecodeContext(plan, registry);
+  const decodeCtx = buildDecodeContext(plan, registry, contractCodecs);
 
   const aliases = decodeCtx.aliases ?? Object.keys(row);
```

## Item 89

Commit subject: refactor: address review findings 5 and 6
File: `packages/1-framework/3-tooling/cli/src/control-api/operations/db-init.ts` (prisma/prisma)

```diff
diff --git a/packages/1-framework/3-tooling/cli/src/control-api/operations/db-init.ts b/packages/1-framework/3-tooling/cli/src/control-api/operations/db-init.ts
index c75d5e9e98..a552f3dff6 100644
--- a/packages/1-framework/3-tooling/cli/src/control-api/operations/db-init.ts
+++ b/packages/1-framework/3-tooling/cli/src/control-api/operations/db-init.ts
@@ -6,5 +6,4 @@ import type {
   MigrationPlan,
   MigrationPlannerResult,
-  MigrationPlanOperation,
   MigrationRunnerResult,
   TargetMigrationsCapability,
@@ -13,4 +12,5 @@ import { notOk, ok } from '@prisma-next/utils/result';
 import type { DbInitResult, DbInitSuccess, OnControlProgress } from '../types';
 import { extractSqlDdl } from './extract-sql-ddl';
+import { createOperationCallbacks, stripOperations } from './migration-helpers';
 
 /**
@@ -188,9 +188,5 @@ export async function executeDbInit<TFamilyId extends string, TTargetId extends
       mode: 'plan',
       plan: {
-        operations: migrationPlan.operations.map((op) => ({
-          id: op.id,
-          label: op.label,
-          operationClass: op.operationClass,
-        })),
+        operations: stripOperations(migrationPlan.operations),
         ...(planSql !== undefined ? { sql: planSql } : {}),
       },
@@ -209,25 +205,5 @@ export async function executeDbInit<TFamilyId extends string, TTargetId extends
   });
 
-  const callbacks = onProgress
-    ? {
-        onOperationStart: (op: MigrationPlanOperation) => {
-          onProgress({
-            action: 'dbInit',
-            kind: 'spanStart',
-            spanId: `operation:${op.id}`,
-            parentSpanId: applySpanId,
-            label: op.label,
-          });
-        },
-        onOperationComplete: (op: MigrationPlanOperation) => {
-          onProgress({
-            action: 'dbInit',
-            kind: 'spanEnd',
-            spanId: `operation:${op.id}`,
-            outcome: 'ok',
-          });
-        },
-      }
-    : undefined;
+  const callbacks = createOperationCallbacks(onProgress, 'dbInit', applySpanId);
 
   const runnerResult: MigrationRunnerResult = await runner.execute({
@@ -276,9 +252,5 @@ export async function executeDbInit<TFamilyId extends string, TTargetId extends
     mode: 'apply',
     plan: {
-      operations: migrationPlan.operations.map((op) => ({
-        id: op.id,
-        label: op.label,
-        operationClass: op.operationClass,
-      })),
+      operations: stripOperations(migrationPlan.operations),
     },
     execution: {
```

## Item 90

Commit subject: refactor: make early/late checks stricter (#94358)
File: `packages/next/src/server/request/pathname.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/server/request/pathname.ts b/packages/next/src/server/request/pathname.ts
index deb454ca18..eec1508b52 100644
--- a/packages/next/src/server/request/pathname.ts
+++ b/packages/next/src/server/request/pathname.ts
@@ -16,12 +16,11 @@ import {
   type PrerenderStorePPR,
 } from '../app-render/work-unit-async-storage.external'
-import {
-  delayUntilRuntimeStage,
-  makeHangingPromise,
-} from '../dynamic-rendering-utils'
+import { makeHangingPromise } from '../dynamic-rendering-utils'
 import { InvariantError } from '../../shared/lib/invariant-error'
+import { RenderStage } from '../app-render/staged-rendering'
 
 export function createServerPathnameForMetadata(
-  underlyingPathname: string
+  underlyingPathname: string,
+  isRuntimePrefetchable: boolean
 ): Promise<string> {
   const workStore = workAsyncStorage.getStore()
@@ -56,9 +55,19 @@ export function createServerPathnameForMetadata(
           'createServerPathnameForMetadata should not be called inside generateStaticParams.'
         )
-      case 'prerender-runtime':
-        return delayUntilRuntimeStage(
-          workUnitStore,
-          createRenderPathname(underlyingPathname)
-        )
+      case 'prerender-runtime': {
+        const { stagedRendering } = workUnitStore
+        if (stagedRendering) {
+          const stage = isRuntimePrefetchable
+            ? RenderStage.EarlyRuntime
+            : RenderStage.Runtime
+          return stagedRendering.delayUntilStage(
+            stage,
+            undefined,
+            underlyingPathname
+          )
+        } else {
+          return createRenderPathname(underlyingPathname)
+        }
+      }
       case 'request':
         return createRenderPathname(underlyingPathname)
```

## Item 91

Commit subject: Refactor Dashboard to enhance layout (#50026)
File: `airflow-core/src/airflow/ui/src/pages/Dashboard/HistoricalMetrics/TaskInstanceMetrics.tsx` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/ui/src/pages/Dashboard/HistoricalMetrics/TaskInstanceMetrics.tsx b/airflow-core/src/airflow/ui/src/pages/Dashboard/HistoricalMetrics/TaskInstanceMetrics.tsx
index a9975032e9..081a8de935 100644
--- a/airflow-core/src/airflow/ui/src/pages/Dashboard/HistoricalMetrics/TaskInstanceMetrics.tsx
+++ b/airflow-core/src/airflow/ui/src/pages/Dashboard/HistoricalMetrics/TaskInstanceMetrics.tsx
@@ -17,5 +17,5 @@
  * under the License.
  */
-import { Box, Heading, HStack } from "@chakra-ui/react";
+import { Box, Separator, Heading, HStack, Stack } from "@chakra-ui/react";
 import type { TaskInstanceState, TaskInstanceStateCount } from "openapi-gen/requests/types.gen";
 import { MdOutlineTask } from "react-icons/md";
@@ -55,6 +55,6 @@ export const TaskInstanceMetrics = ({
   total,
 }: TaskInstanceMetricsProps) => (
-  <Box borderRadius={5} borderWidth={1} mt={2} p={2}>
-    <HStack mb={4}>
+  <Box borderRadius={5} borderWidth={1} mt={2} p={4}>
+    <HStack>
       <RouterLink
         to={`/task_instances?start_date=${startDate}${endDate === undefined ? "" : `&end_date=${endDate}`}`}
@@ -67,19 +67,22 @@ export const TaskInstanceMetrics = ({
       <Heading size="md">Task Instances</Heading>
     </HStack>
-    {TASK_STATES.sort((stateA, stateB) =>
-      taskInstanceStates[stateA] > taskInstanceStates[stateB] ? -1 : 1,
-    ).map((state) =>
-      taskInstanceStates[state] > 0 ? (
-        <MetricSection
-          endDate={endDate}
-          key={state}
-          kind="task_instances"
-          runs={taskInstanceStates[state]}
-          startDate={startDate}
-          state={state as TaskInstanceState}
-          total={total}
-        />
-      ) : undefined,
-    )}
+    <Separator my={2} />
+    <Stack gap={4}>
+      {TASK_STATES.sort((stateA, stateB) =>
+        taskInstanceStates[stateA] > taskInstanceStates[stateB] ? -1 : 1,
+      ).map((state) =>
+        taskInstanceStates[state] > 0 ? (
+          <MetricSection
+            endDate={endDate}
+            key={state}
+            kind="task_instances"
+            runs={taskInstanceStates[state]}
+            startDate={startDate}
+            state={state as TaskInstanceState}
+            total={total}
+          />
+        ) : undefined,
+      )}
+    </Stack>
   </Box>
 );
```

## Item 92

Commit subject: Refactor AdvancedSearchToggle and SearchBar components for improved clarity and functionality (#71470)
File: `airflow-core/src/airflow/ui/src/components/AdvancedSearchToggle.tsx` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/ui/src/components/AdvancedSearchToggle.tsx b/airflow-core/src/airflow/ui/src/components/AdvancedSearchToggle.tsx
index 3a3053c319..1656ebf263 100644
--- a/airflow-core/src/airflow/ui/src/components/AdvancedSearchToggle.tsx
+++ b/airflow-core/src/airflow/ui/src/components/AdvancedSearchToggle.tsx
@@ -40,41 +40,4 @@ export const AdvancedSearchToggle = ({
   const { t: translate } = useTranslation("common");
 
-  const button =
-    variant === "addon" ? (
-      <Box
-        alignItems="center"
-        alignSelf="stretch"
-        aria-label="Toggle match-anywhere search"
-        aria-pressed={enabled}
-        as="button"
-        bg={enabled ? "colorPalette.solid" : "gray.muted"}
-        borderRightRadius="full"
-        color={enabled ? "colorPalette.contrast" : "colorPalette.fg"}
-        colorPalette={enabled ? "brand" : "gray"}
-        cursor="pointer"
-        data-testid="advanced-search-toggle"
-        display="flex"
-        onClick={() => onToggle(!enabled)}
-        // Keep focus on the FilterPill input so toggling does not collapse the pill.
-        onMouseDown={(event) => event.preventDefault()}
-        px={3}
-      >
-        <LuRegex />
-      </Box>
-    ) : (
-      <IconButton
-        aria-label="Toggle match-anywhere search"
-        aria-pressed={enabled}
-        data-testid="advanced-search-toggle"
-        flexShrink={0}
-        onClick={() => onToggle(!enabled)}
-        onMouseDown={(event) => event.preventDefault()}
-        size={size}
-        variant={enabled ? "solid" : "outline"}
-      >
-        <LuRegex />
-      </IconButton>
-    );
-
   return (
     <Tooltip
@@ -89,5 +52,39 @@ export const AdvancedSearchToggle = ({
       showArrow
     >
-      {button}
+      {variant === "addon" ? (
+        <Box
+          alignItems="center"
+          alignSelf="stretch"
+          aria-label="Toggle match-anywhere search"
+          aria-pressed={enabled}
+          as="button"
+          bg={enabled ? "colorPalette.solid" : "gray.muted"}
+          borderRightRadius="full"
+          color={enabled ? "colorPalette.contrast" : "colorPalette.fg"}
+          colorPalette={enabled ? "brand" : "gray"}
+          cursor="pointer"
+          data-testid="advanced-search-toggle"
+          display="flex"
+          onClick={() => onToggle(!enabled)}
+          // Keep focus on the FilterPill input so toggling does not collapse the pill.
+          onMouseDown={(event) => event.preventDefault()}
+          px={3}
+        >
+          <LuRegex />
+        </Box>
+      ) : (
+        <IconButton
+          aria-label="Toggle match-anywhere search"
+          aria-pressed={enabled}
+          data-testid="advanced-search-toggle"
+          flexShrink={0}
+          onClick={() => onToggle(!enabled)}
+          onMouseDown={(event) => event.preventDefault()}
+          size={size}
+          variant={enabled ? "solid" : "ghost"}
+        >
+          <LuRegex />
+        </IconButton>
+      )}
     </Tooltip>
   );
```

## Item 93

Commit subject: refactor(examples/react): move 'QueryClient' into '_app' with 'React.useState' (#11993)
File: `examples/react/auto-refetching/src/pages/index.tsx` (TanStack/query)

```diff
diff --git a/examples/react/auto-refetching/src/pages/index.tsx b/examples/react/auto-refetching/src/pages/index.tsx
index 470a6e78f..653a70038 100644
--- a/examples/react/auto-refetching/src/pages/index.tsx
+++ b/examples/react/auto-refetching/src/pages/index.tsx
@@ -1,24 +1,8 @@
 import React from 'react'
 
-import {
-  QueryClient,
-  QueryClientProvider,
-  useMutation,
-  useQuery,
-  useQueryClient,
-} from '@tanstack/react-query'
+import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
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
-function Example() {
+export default function Example() {
   const queryClient = useQueryClient()
   const [intervalMs, setIntervalMs] = React.useState(1000)
```

## Item 94

Commit subject: chore: simplify parser (#18077)
File: `packages/svelte/src/compiler/phases/1-parse/acorn.js` (sveltejs/svelte)

```diff
diff --git a/packages/svelte/src/compiler/phases/1-parse/acorn.js b/packages/svelte/src/compiler/phases/1-parse/acorn.js
index 797ab4ce..45a7c2a5 100644
--- a/packages/svelte/src/compiler/phases/1-parse/acorn.js
+++ b/packages/svelte/src/compiler/phases/1-parse/acorn.js
@@ -5,6 +5,8 @@ import * as acorn from 'acorn';
 import { walk } from 'zimmerframe';
 import { tsPlugin } from '@sveltejs/acorn-typescript';
+import * as e from '../../errors.js';
 
-const ParserWithTS = acorn.Parser.extend(tsPlugin());
+const JSParser = acorn.Parser;
+const TSParser = JSParser.extend(tsPlugin());
 
 /**
@@ -22,5 +24,5 @@ const ParserWithTS = acorn.Parser.extend(tsPlugin());
  */
 export function parse(source, comments, typescript, is_script) {
-	const parser = typescript ? ParserWithTS : acorn.Parser;
+	const acorn = typescript ? TSParser : JSParser;
 
 	const { onComment, add_comments } = get_comment_handlers(
@@ -29,6 +31,6 @@ export function parse(source, comments, typescript, is_script) {
 	);
 
-	// @ts-ignore
-	const parse_statement = parser.prototype.parseStatement;
+	// @ts-expect-error
+	const parse_statement = acorn.prototype.parseStatement;
 
 	// If we're dealing with a <script> then it might contain an export
@@ -38,5 +40,5 @@ export function parse(source, comments, typescript, is_script) {
 	if (is_script) {
 		// @ts-ignore
-		parser.prototype.parseStatement = function (...args) {
+		acorn.prototype.parseStatement = function (...args) {
 			const v = parse_statement.call(this, ...args);
 			// @ts-ignore
@@ -46,8 +48,6 @@ export function parse(source, comments, typescript, is_script) {
 	}
 
-	let ast;
-
 	try {
-		ast = parser.parse(source, {
+		const ast = acorn.parse(source, {
 			onComment,
 			sourceType: 'module',
@@ -55,14 +55,18 @@ export function parse(source, comments, typescript, is_script) {
 			locations: true
 		});
+
+		add_comments(ast);
+
+		return /** @type {Program} */ (ast);
+	} catch (err) {
+		// TODO the `return` in necessary for TS<7 due to a bug; otherwise
+		// the `finally` block is regarded as unreachable
+		return handle_parse_error(err);
 	} finally {
 		if (is_script) {
-			// @ts-ignore
-			parser.prototype.parseStatement = parse_statement;
+			// @ts-expect-error
+			acorn.prototype.parseStatement = parse_statement;
 		}
 	}
-
-	add_comments(ast);
-
-	return /** @type {Program} */ (ast);
 }
 
@@ -74,19 +78,33 @@ export function parse(source, comments, typescript, is_script) {
  */
 export function parse_expression_at(parser, source, index) {
-	const _ = parser.ts ? ParserWithTS : acorn.Parser;
+	const acorn = parser.ts ? TSParser : JSParser;
 
 	const { onComment, add_comments } = get_comment_handlers(source, parser.root.comments, index);
 
-	const ast = _.parseExpressionAt(source, index, {
-		onComment,
-		sourceType: 'module',
-		ecmaVersion: 16,
-		locations: true,
-		preserveParens: true
-	});
+	try {
+		const ast = acorn.parseExpressionAt(source, index, {
+			onComment,
+			sourceType: 'module',
+			ecmaVersion: 16,
+			locations: true,
+			preserveParens: true
+		});
 
-	add_comments(ast);
+		add_comments(ast);
 
-	return ast;
+		return ast;
+	} catch (e) {
+		handle_parse_error(e);
+	}
+}
+
+const regex_position_indicator = / \(\d+:\d+\)$/;
+
+/**
+ * @param {any} err
+ * @returns {never}
+ */
+function handle_parse_error(err) {
+	e.js_parse_error(err.pos, err.message.replace(regex_position_indicator, ''));
 }
```

## Item 95

Commit subject: refactor(examples/solid/astro): type the pokemon responses and move the queries into 'src/lib/api.ts' with 'queryOptions' (#12102)
File: `examples/solid/astro/src/components/SolidApp.tsx` (TanStack/query)

```diff
diff --git a/examples/solid/astro/src/components/SolidApp.tsx b/examples/solid/astro/src/components/SolidApp.tsx
index ae7b791ad..8e6c02ef5 100644
--- a/examples/solid/astro/src/components/SolidApp.tsx
+++ b/examples/solid/astro/src/components/SolidApp.tsx
@@ -17,4 +17,5 @@ import {
 import { isServer } from 'solid-js/web'
 import { getSearchParams, properCase } from '../utils'
+import { pokemonQueryOptions, pokemonsQueryOptions } from '../lib/api'
 import { Link } from './Link'
 
@@ -27,6 +28,4 @@ const usePokemonID = () => {
 }
 
-const MAX_POKEMONS = 100
-
 export const SolidApp = (props: { pokemon?: string }) => {
   const client = new QueryClient()
@@ -74,24 +73,8 @@ const PokemonDetails = () => {
 
 const PokemonDex = (props: { id: string }) => {
-  const pokemon = useQuery(() => ({
-    queryKey: ['pokemon', props.id],
-    queryFn: async () => {
-      const res = await fetch(
-        `https://pokeapi.co/api/v2/pokemon/${props.id}`,
-      ).then((response) => response.json())
-      return res
-    },
-    placeholderData: keepPreviousData,
-  }))
+  const pokemon = useQuery(() => pokemonQueryOptions(props.id))
 
   const pokemon_stats = useQuery(() => ({
-    queryKey: ['pokemon', props.id],
-    queryFn: async () => {
-      const res = await fetch(
-        `https://pokeapi.co/api/v2/pokemon/${props.id}`,
-      ).then((response) => response.json())
-
-      return res
-    },
+    ...pokemonQueryOptions(props.id),
     select(data) {
       const nameMap = {
@@ -103,11 +86,9 @@ const PokemonDex = (props: { id: string }) => {
         speed: 'Speed',
       }
-      const stats = data.stats.map((stat: any) => ({
+      return data.stats.map((stat) => ({
         name: nameMap[stat.stat.name as keyof typeof nameMap],
         value: stat.base_stat,
       }))
-      return stats as Array<{ name: string; value: number }>
     },
-    placeholderData: keepPreviousData,
     reconcile: 'name',
   }))
@@ -126,5 +107,5 @@ const PokemonDex = (props: { id: string }) => {
       <Show when={pokemon.data}>
         <div class="flex justify-center text-3xl font-semibold py-4">
-          {properCase(pokemon.data.name)}
+          {properCase(pokemon.data?.name || '')}
         </div>
         <div class="flex justify-center">
@@ -194,13 +175,5 @@ const SideNav = () => {
 
   const pokemonsList = useQuery(() => ({
-    queryKey: ['pokemons'],
-    queryFn: async () => {
-      const res = await fetch(
-        `https://pokeapi.co/api/v2/pokemon?limit=${MAX_POKEMONS}`,
-      ).then((response) => response.json())
-      return res as {
-        results: Array<{ name: string; url: string }>
-      }
-    },
+    ...pokemonsQueryOptions,
     select(data) {
       return data.results.map((p) => {
```

## Item 96

Commit subject: refactor(query-core): extract context creation to functions and move type assertions (#9210)
File: `packages/query-core/src/infiniteQueryBehavior.ts` (TanStack/query)

```diff
diff --git a/packages/query-core/src/infiniteQueryBehavior.ts b/packages/query-core/src/infiniteQueryBehavior.ts
index 9cb616da2..476d90ce1 100644
--- a/packages/query-core/src/infiniteQueryBehavior.ts
+++ b/packages/query-core/src/infiniteQueryBehavior.ts
@@ -55,20 +55,22 @@ export function infiniteQueryBehavior<TQueryFnData, TError, TData, TPageParam>(
           }
 
-          const queryFnContext: OmitKeyof<
-            QueryFunctionContext<QueryKey, unknown>,
-            'signal'
-          > = {
-            client: context.client,
-            queryKey: context.queryKey,
-            pageParam: param,
-            direction: previous ? 'backward' : 'forward',
-            meta: context.options.meta,
+          const createQueryFnContext = () => {
+            const queryFnContext: OmitKeyof<
+              QueryFunctionContext<QueryKey, unknown>,
+              'signal'
+            > = {
+              client: context.client,
+              queryKey: context.queryKey,
+              pageParam: param,
+              direction: previous ? 'backward' : 'forward',
+              meta: context.options.meta,
+            }
+            addSignalProperty(queryFnContext)
+            return queryFnContext as QueryFunctionContext<QueryKey, unknown>
           }
 
-          addSignalProperty(queryFnContext)
+          const queryFnContext = createQueryFnContext()
 
-          const page = await queryFn(
-            queryFnContext as QueryFunctionContext<QueryKey, unknown>,
-          )
+          const page = await queryFn(queryFnContext)
 
           const { maxPages } = context.options
```

## Item 97

Commit subject: refactor(module-runner): move cjs globals into its own function (#9502)
File: `packages/vitest/src/runtime/moduleRunner/moduleEvaluator.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/vitest/src/runtime/moduleRunner/moduleEvaluator.ts b/packages/vitest/src/runtime/moduleRunner/moduleEvaluator.ts
index 8f156d0c..f5e45ea5 100644
--- a/packages/vitest/src/runtime/moduleRunner/moduleEvaluator.ts
+++ b/packages/vitest/src/runtime/moduleRunner/moduleEvaluator.ts
@@ -178,12 +178,9 @@ export class VitestModuleEvaluator implements ModuleEvaluator {
   }
 
-  private async _runInlinedModule(
+  private _createCJSGlobals(
     context: ModuleRunnerContext,
-    code: string,
     module: Readonly<EvaluatedModuleNode>,
     span: Span,
-  ): Promise<any> {
-    context.__vite_ssr_import_meta__.env = this.env
-
+  ) {
     const { Reflect, Proxy, Object } = this.primitives
 
@@ -255,5 +252,23 @@ export class VitestModuleEvaluator implements ModuleEvaluator {
     }
 
+    const require = this.createRequire(context[ssrImportMetaKey].url)
+
+    return {
+      exports: cjsExports,
+      module: moduleProxy,
+      require,
+      __filename: context[ssrImportMetaKey].filename,
+      __dirname: context[ssrImportMetaKey].dirname,
+    }
+  }
+
+  private async _runInlinedModule(
+    context: ModuleRunnerContext,
+    code: string,
+    module: Readonly<EvaluatedModuleNode>,
+    span: Span,
+  ): Promise<any> {
     const meta = context[ssrImportMetaKey]
+    meta.env = this.env
 
     const testFilepath = this.options.getCurrentTestFilepath?.()
@@ -266,12 +281,5 @@ export class VitestModuleEvaluator implements ModuleEvaluator {
     }
 
-    const filename = meta.filename
-    const dirname = meta.dirname
-
-    span.setAttributes({
-      'code.file.path': filename,
-    })
-
-    const require = this.createRequire(meta.url)
+    span.setAttribute('code.file.path', meta.filename)
 
     const argumentsList = [
@@ -283,5 +291,8 @@ export class VitestModuleEvaluator implements ModuleEvaluator {
       // vite 7 support
       '__vite_ssr_exportName__',
+    ]
 
+    const cjsGlobals = this._createCJSGlobals(context, module, span)
+    argumentsList.push(
       // TODO@discuss deprecate in Vitest 5, remove in Vitest 6(?)
       // backwards compat for vite-node
@@ -291,5 +302,5 @@ export class VitestModuleEvaluator implements ModuleEvaluator {
       'exports',
       'require',
-    ]
+    )
 
     if (this.compiledFunctionArgumentsNames) {
@@ -329,6 +340,6 @@ export class VitestModuleEvaluator implements ModuleEvaluator {
         context[ssrExportAllKey],
         // vite 7 support, remove when vite 7+ is supported
-        (context as any).__vite_ssr_exportName__
-        || ((name: string, getter: () => unknown) => Object.defineProperty(exportsObject, name, {
+        context.__vite_ssr_exportName__
+        || ((name: string, getter: () => unknown) => Object.defineProperty(context[ssrModuleExportsKey], name, {
           enumerable: true,
           configurable: true,
@@ -336,9 +347,9 @@ export class VitestModuleEvaluator implements ModuleEvaluator {
         })),
 
-        filename,
-        dirname,
-        moduleProxy,
-        cjsExports,
-        require,
+        cjsGlobals.__filename,
+        cjsGlobals.__dirname,
+        cjsGlobals.module,
+        cjsGlobals.exports,
+        cjsGlobals.require,
 
         ...this.compiledFunctionArgumentsValues,
@@ -352,8 +363,8 @@ export class VitestModuleEvaluator implements ModuleEvaluator {
   }
 
-  private createRequire(filename: string) {
+  private createRequire(url: string) {
     return this.vm
-      ? this.vm.externalModulesExecutor.createRequire(filename)
-      : createRequire(filename)
+      ? this.vm.externalModulesExecutor.createRequire(url)
+      : createRequire(url)
   }
```

## Item 98

Commit subject: refactor(examples/react/star-wars): type the API responses and share the queries with 'queryOptions' (#12069)
File: `examples/react/star-wars/src/Films.tsx` (TanStack/query)

```diff
diff --git a/examples/react/star-wars/src/Films.tsx b/examples/react/star-wars/src/Films.tsx
index e14c31ff1..4bc10dc0c 100644
--- a/examples/react/star-wars/src/Films.tsx
+++ b/examples/react/star-wars/src/Films.tsx
@@ -1,11 +1,8 @@
 import { Link as RouterLink } from 'react-router-dom'
 import { useQuery } from '@tanstack/react-query'
-import { getFilms } from './api'
+import { filmsQueryOptions } from './api'
 
 export default function Films() {
-  const { data, status } = useQuery({
-    queryKey: ['films'],
-    queryFn: () => getFilms(),
-  })
+  const { data, status } = useQuery(filmsQueryOptions)
 
   if (status === 'pending') {
@@ -19,5 +16,5 @@ export default function Films() {
     <div>
       <h2 className="text-4xl">Films</h2>
-      {data.results.map((film: any) => {
+      {data.results.map((film) => {
         const filmUrlParts = film.url.split('/').filter(Boolean)
         const filmId = filmUrlParts[filmUrlParts.length - 1]
```

## Item 99

Commit subject: refactor(sql-builder): parameterize Functions<QC, RS> for rawSql type narrowing
File: `packages/2-sql/4-lanes/sql-builder/src/types/select-query.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/4-lanes/sql-builder/src/types/select-query.ts b/packages/2-sql/4-lanes/sql-builder/src/types/select-query.ts
index 9555353188..b8f4657984 100644
--- a/packages/2-sql/4-lanes/sql-builder/src/types/select-query.ts
+++ b/packages/2-sql/4-lanes/sql-builder/src/types/select-query.ts
@@ -11,4 +11,5 @@ import type {
   OrderByOptions,
   OrderByScope,
+  RawSqlTag,
 } from '../expression';
 import type { GatedMethod, QueryContext, Scope, ScopeField, Subquery } from '../scope';
@@ -20,6 +21,7 @@ export interface SelectQuery<
   AvailableScope extends Scope,
   RowType extends Record<string, ScopeField>,
+  RS extends RawSqlTag | undefined = undefined,
 > extends Subquery<RowType>,
-    WithSelect<QC, AvailableScope, RowType>,
+    WithSelect<QC, AvailableScope, RowType, RS>,
     WithPagination<QC>,
     WithDistinct,
@@ -36,31 +38,33 @@ export interface SelectQuery<
   annotate<As extends readonly AnnotationValue<unknown, OperationKind>[]>(
     ...annotations: As & ValidAnnotations<'read', As>
-  ): SelectQuery<QC, AvailableScope, RowType>;
+  ): SelectQuery<QC, AvailableScope, RowType, RS>;
 
-  where(expr: ExpressionBuilder<AvailableScope, QC>): SelectQuery<QC, AvailableScope, RowType>;
+  where(
+    expr: ExpressionBuilder<AvailableScope, QC, RS>,
+  ): SelectQuery<QC, AvailableScope, RowType, RS>;
 
   orderBy(
     field: (keyof RowType | keyof AvailableScope['topLevel']) & string,
     options?: OrderByOptions,
-  ): SelectQuery<QC, AvailableScope, RowType>;
+  ): SelectQuery<QC, AvailableScope, RowType, RS>;
 
   orderBy(
     expr: (
       fields: FieldProxy<OrderByScope<AvailableScope, RowType>>,
-      fns: Functions<QC>,
+      fns: Functions<QC, RS>,
     ) => Expression<ScopeField>,
     options?: OrderByOptions,
-  ): SelectQuery<QC, AvailableScope, RowType>;
+  ): SelectQuery<QC, AvailableScope, RowType, RS>;
 
   groupBy(
     ...fields: ((keyof RowType | keyof AvailableScope['topLevel']) & string)[]
-  ): GroupedQuery<QC, AvailableScope, RowType>;
+  ): GroupedQuery<QC, AvailableScope, RowType, RS>;
 
   groupBy(
     expr: (
       fields: FieldProxy<OrderByScope<AvailableScope, RowType>>,
-      fns: Functions<QC>,
+      fns: Functions<QC, RS>,
     ) => Expression<ScopeField>,
-  ): GroupedQuery<QC, AvailableScope, RowType>;
+  ): GroupedQuery<QC, AvailableScope, RowType, RS>;
 
   distinctOn: GatedMethod<
@@ -70,11 +74,11 @@ export interface SelectQuery<
       (
         ...fields: ((keyof RowType | keyof AvailableScope['topLevel']) & string)[]
-      ): SelectQuery<QC, AvailableScope, RowType>;
+      ): SelectQuery<QC, AvailableScope, RowType, RS>;
       (
         expr: (
           fields: FieldProxy<OrderByScope<AvailableScope, RowType>>,
-          fns: Functions<QC>,
+          fns: Functions<QC, RS>,
         ) => Expression<ScopeField>,
-      ): SelectQuery<QC, AvailableScope, RowType>;
+      ): SelectQuery<QC, AvailableScope, RowType, RS>;
     }
   >;
```

## Item 100

Commit subject: Benchmark simplification (#42408)
File: `src/transformers/generation/continuous_batching/requests.py` (huggingface/transformers)

```diff
diff --git a/src/transformers/generation/continuous_batching/requests.py b/src/transformers/generation/continuous_batching/requests.py
index 9d3412f75..0dd1b0b2c 100644
--- a/src/transformers/generation/continuous_batching/requests.py
+++ b/src/transformers/generation/continuous_batching/requests.py
@@ -89,5 +89,6 @@ class GenerationOutput:
     error: str | None = None
     status: RequestStatus = RequestStatus.PENDING
-    created_time: float = field(default_factory=time.time)
+    created_time: float = field(default_factory=time.perf_counter)
+    timestamps: list[float] | None = None  # Timestamps of the generated tokens
 
     def is_finished(self) -> bool:
@@ -116,10 +117,13 @@ class RequestState:
     """
 
-    # Required fields # TODO: come up with better names / not sure prompt_ids and such are not redundant
+    # Required fields
     request_id: str
-    full_prompt_ids: list[int] | None = None  # Full initial prompt
-    prompt_ids: list[int] | None = None  # Tokens IDs currently being processed
-    remaining_prompt_ids: list[int] = field(default_factory=list)  # For split requests, prefill left to process
-    static_outputs: list[int] = field(default_factory=list)  # Generated tokens
+    initial_tokens: list[int]  # Initial prompt tokens
+    # Optional fields
+    record_timestamps: bool = False  # Whether to record timestamps for the generated tokens
+    # Internal fields
+    tokens_to_process: list[int] | None = None  # Tokens IDs currently being processed
+    remaining_prefill_tokens: list[int] = field(default_factory=list)  # For split requests, prefill left to process
+    generated_tokens: list[int] = field(default_factory=list)  # Generated tokens
     allocated_blocks: int = 0  # Number of blocks allocated to the request
     position_offset: int = 0  # Current position in the sequence for position_ids
@@ -128,7 +132,8 @@ class RequestState:
     eos_token_id: int = -1  # ID of the end-of-sequence token
     streaming: bool = False  # Whether to stream tokens as they're generated
-    created_time: float = field(default_factory=time.time)  # Time the request was created
+    created_time: float = field(default_factory=time.perf_counter)  # Time the request was created
     error: str | None = None  # Error message if the request failed
     lifespan: tuple[float, float] = (-1, -1)  # (time request was no longer pending, time request finished)
+    _timestamps: list[float] = field(default_factory=list)  # Timestamps of the generated tokens
 
     @property
@@ -139,12 +144,16 @@ class RequestState:
     def status(self, value: RequestStatus):
         if self._status == RequestStatus.PENDING:
-            self.lifespan = (time.time(), -1)
+            self.lifespan = (time.perf_counter(), -1)
         elif value == RequestStatus.FINISHED:
-            self.lifespan = (self.lifespan[0], time.time())
+            self.lifespan = (self.lifespan[0], time.perf_counter())
             self.log_end_of_request()
         self._status = value
 
+    @property
+    def timestamps(self) -> list[float] | None:
+        return self._timestamps if self.record_timestamps else None
+
     def log_end_of_request(self):
-        prefill_len = len(self.full_prompt_ids)
+        prefill_len = len(self.initial_tokens)
         decode_len = self.generated_len()
         start_time = self.lifespan[0] - self.created_time
@@ -160,5 +169,5 @@ class RequestState:
     def generated_len(self) -> int:
         """Get the number of tokens generated so far."""
-        return len(self.static_outputs)
+        return len(self.generated_tokens)
 
     # TODO: this logic seems one token off, check it out
@@ -177,4 +186,8 @@ class RequestState:
             return False
 
+        # If we're recording timestamps, add timestamp to the list
+        if self.record_timestamps:
+            self._timestamps.append(time.perf_counter())
+
         is_eos = token_id == self.eos_token_id and self.eos_token_id != -1
         is_max_len = self.generated_len() >= self.max_new_tokens
@@ -183,5 +196,5 @@ class RequestState:
         # (EOS tokens should still be added to the output)
         if not (is_max_len and not is_eos):
-            self.static_outputs.extend([token_id])
+            self.generated_tokens.extend([token_id])
 
         if is_eos or is_max_len:
@@ -195,10 +208,10 @@ class RequestState:
             f"status={self._status}",
             f"out_tokens={self.generated_len()}",
-            f"query_length={len(self.prompt_ids)}",
-            f"remaining_tokens={len(self.remaining_prompt_ids)}",
+            f"query_length={len(self.tokens_to_process)}",
+            f"remaining_tokens={len(self.remaining_prefill_tokens)}",
             f"kv_length={self.position_offset}",
-            f"full_prompt_length={len(self.full_prompt_ids)}",
+            f"full_prompt_length={len(self.initial_tokens)}",
             f"allocated_blocks={self.allocated_blocks}",
-            f"generated_tokens={self.static_outputs}",
+            f"generated_tokens={self.generated_tokens}",
         ]
         return "RequestState(\n\t" + ",\n\t".join(msg) + "\n)"
@@ -208,8 +221,9 @@ class RequestState:
         return GenerationOutput(
             request_id=self.request_id,
-            prompt_ids=self.full_prompt_ids,
+            prompt_ids=self.initial_tokens,
             status=self.status,
-            generated_tokens=self.static_outputs,
+            generated_tokens=self.generated_tokens,
             logprobs=[],
             error=self.error,
+            timestamps=self.timestamps,
         )
```

## Item 101

Commit subject: Simplify Mixtral and its modular children (#39252)
File: `src/transformers/models/mixtral/modular_mixtral.py` (huggingface/transformers)

```diff
diff --git a/src/transformers/models/mixtral/modular_mixtral.py b/src/transformers/models/mixtral/modular_mixtral.py
index 15531126c..04b95de41 100644
--- a/src/transformers/models/mixtral/modular_mixtral.py
+++ b/src/transformers/models/mixtral/modular_mixtral.py
@@ -28,11 +28,11 @@ from torch import nn
 
 from ...activations import ACT2FN
-from ...cache_utils import DynamicCache
+from ...cache_utils import Cache, DynamicCache
 from ...masking_utils import create_causal_mask, create_sliding_window_causal_mask
-from ...modeling_flash_attention_utils import FlashAttentionKwargs
 from ...modeling_layers import GradientCheckpointingLayer
 from ...modeling_outputs import MoeCausalLMOutputWithPast, MoeModelOutputWithPast
 from ...processing_utils import Unpack
 from ...utils import TransformersKwargs, logging
+from ...utils.generic import OutputRecorder
 from ..mistral.modeling_mistral import (
     MistralAttention,
@@ -241,36 +241,11 @@ class MixtralDecoderLayer(GradientCheckpointingLayer):
         self,
         hidden_states: torch.Tensor,
+        position_embeddings: tuple[torch.Tensor, torch.Tensor],
         attention_mask: Optional[torch.Tensor] = None,
         position_ids: Optional[torch.LongTensor] = None,
         past_key_value: Optional[tuple[torch.Tensor]] = None,
-        output_attentions: Optional[bool] = False,
-        output_router_logits: Optional[bool] = False,
-        use_cache: Optional[bool] = False,
         cache_position: Optional[torch.LongTensor] = None,
-        position_embeddings: Optional[tuple[torch.Tensor, torch.Tensor]] = None,  # necessary, but kept here for BC
-        **kwargs: Unpack[FlashAttentionKwargs],
-    ) -> tuple[torch.FloatTensor, Optional[tuple[torch.FloatTensor, torch.FloatTensor]]]:
-        """
-        Args:
-            hidden_states (`torch.FloatTensor`): input to the layer of shape `(batch, seq_len, embed_dim)`
-            attention_mask (`torch.FloatTensor`, *optional*): attention mask of size
-                `(batch, sequence_length)` where padding elements are indicated by 0.
-            past_key_value (`Tuple(torch.FloatTensor)`, *optional*): cached past key and value projection states
-            output_attentions (`bool`, *optional*):
-                Whether or not to return the attentions tensors of all attention layers. See `attentions` under
-                returned tensors for more detail.
-            output_router_logits (`bool`, *optional*):
-                Whether or not to return the logits of all the routers. They are useful for computing the router loss, and
-                should not be returned during inference.
-            use_cache (`bool`, *optional*):
-                If set to `True`, `past_key_values` key value states are returned and can be used to speed up decoding
-                (see `past_key_values`).
-            cache_position (`torch.LongTensor` of shape `(sequence_length)`, *optional*):
-                Indices depicting the position of the input sequence tokens in the sequence.
-            kwargs (`dict`, *optional*):
-                Arbitrary kwargs to be ignored, used for FSDP and other methods that injects code
-                into the model
-        """
-
+        **kwargs: Unpack[TransformersKwargs],
+    ) -> torch.FloatTensor:
         residual = hidden_states
 
@@ -278,5 +253,5 @@ class MixtralDecoderLayer(GradientCheckpointingLayer):
 
         # Self Attention
-        hidden_states, self_attn_weights = self.self_attn(
+        hidden_states, _ = self.self_attn(
             hidden_states=hidden_states,
             position_embeddings=position_embeddings,
@@ -284,6 +259,4 @@ class MixtralDecoderLayer(GradientCheckpointingLayer):
             position_ids=position_ids,
             past_key_value=past_key_value,
-            output_attentions=output_attentions,
-            use_cache=use_cache,
             cache_position=cache_position,
             **kwargs,
@@ -294,16 +267,8 @@ class MixtralDecoderLayer(GradientCheckpointingLayer):
         residual = hidden_states
         hidden_states = self.post_attention_layernorm(hidden_states)
-        hidden_states, router_logits = self.block_sparse_moe(hidden_states)
+        hidden_states, _ = self.block_sparse_moe(hidden_states)
         hidden_states = residual + hidden_states
 
-        outputs = (hidden_states,)
-
-        if output_attentions:
-            outputs += (self_attn_weights,)
-
-        if output_router_logits:
-            outputs += (router_logits,)
-
-        return outputs
+        return hidden_states
 
 
@@ -314,4 +279,9 @@ class MixtralRotaryEmbedding(MistralRotaryEmbedding):
 class MixtralPreTrainedModel(MistralPreTrainedModel):
     _supports_static_cache = False  # MoE models don't work with torch.compile (`torch.where(condition)` not supported)
+    _can_record_outputs = {
+        "router_logits": OutputRecorder(MixtralSparseMoeBlock, index=1),
+        "hidden_states": MixtralDecoderLayer,
+        "attentions": MixtralAttention,
+    }
 
 
@@ -322,32 +292,13 @@ class MixtralModel(MistralModel):
         attention_mask: Optional[torch.Tensor] = None,
         position_ids: Optional[torch.LongTensor] = None,
-        past_key_values: Optional[list[torch.FloatTensor]] = None,
+        past_key_values: Optional[Cache] = None,
         inputs_embeds: Optional[torch.FloatTensor] = None,
         use_cache: Optional[bool] = None,
-        output_attentions: Optional[bool] = None,
-        output_hidden_states: Optional[bool] = None,
-        output_router_logits: Optional[bool] = None,
         cache_position: Optional[torch.LongTensor] = None,
         **kwargs: Unpack[TransformersKwargs],
     ) -> MoeModelOutputWithPast:
-        output_attentions = output_attentions if output_attentions is not None else self.config.output_attentions
-        output_router_logits = (
-            output_router_logits if output_router_logits is not None else self.config.output_router_logits
-        )
-        output_hidden_states = (
-            output_hidden_states if output_hidden_states is not None else self.config.output_hidden_states
-        )
-        use_cache = use_cache if use_cache is not None else self.config.use_cache
-
         if (input_ids is None) ^ (inputs_embeds is not None):
             raise ValueError("You must specify exactly one of input_ids or inputs_embeds")
 
-        if self.gradient_checkpointing and self.training:
-            if use_cache:
-                logger.warning_once(
-                    "`use_cache=True` is incompatible with gradient checkpointing. Setting `use_cache=False`..."
-                )
-                use_cache = False
-
         if use_cache and past_key_values is None:
             past_key_values = DynamicCache()
@@ -379,46 +330,21 @@ class MixtralModel(MistralModel):
         position_embeddings = self.rotary_emb(hidden_states, position_ids)
 
-        # decoder layers
-        all_hidden_states = () if output_hidden_states else None
-        all_self_attns = () if output_attentions else None
-        all_router_logits = () if output_router_logits else None
-
-        for decoder_layer in self.layers:
-            if output_hidden_states:
-                all_hidden_states += (hidden_states,)
-
-            layer_outputs = decoder_layer(
+        for decoder_layer in self.layers[: self.config.num_hidden_layers]:
+            hidden_states = decoder_layer(
                 hidden_states,
+                position_embeddings=position_embeddings,
                 attention_mask=causal_mask,
                 position_ids=position_ids,
                 past_key_value=past_key_values,
-                output_attentions=output_attentions,
-                output_router_logits=output_router_logits,
                 use_cache=use_cache,
                 cache_position=cache_position,
-                position_embeddings=position_embeddings,
(diff cut at 160 lines)
```

## Item 102

Commit subject: refactor(target-mongo): move operationClass and label onto OpFactoryCall nodes
File: `packages/3-mongo-target/1-mongo-target/src/core/mongo-planner.ts` (prisma/prisma)

```diff
diff --git a/packages/3-mongo-target/1-mongo-target/src/core/mongo-planner.ts b/packages/3-mongo-target/1-mongo-target/src/core/mongo-planner.ts
index bcdd1bd298..753aa93102 100644
--- a/packages/3-mongo-target/1-mongo-target/src/core/mongo-planner.ts
+++ b/packages/3-mongo-target/1-mongo-target/src/core/mongo-planner.ts
@@ -7,5 +7,5 @@ import type {
   MigrationPlannerResult,
 } from '@prisma-next/framework-components/control';
-import type { MongoContract, MongoIndexKey } from '@prisma-next/mongo-contract';
+import type { MongoContract } from '@prisma-next/mongo-contract';
 import type {
   MongoSchemaCollection,
@@ -17,5 +17,5 @@ import type {
 import { canonicalize, deepEqual } from '@prisma-next/mongo-schema-ir';
 import { contractToMongoSchemaIR } from './contract-to-schema';
-import type { OpFactoryCall, OpFactoryCallVisitor } from './op-factory-call';
+import type { OpFactoryCall } from './op-factory-call';
 import {
   CollModCall,
@@ -97,47 +97,4 @@ function collectionHasOptions(coll: MongoSchemaCollection): boolean {
 }
 
-function formatKeys(keys: ReadonlyArray<MongoIndexKey>): string {
-  return keys.map((k) => `${k.field}:${k.direction}`).join(', ');
-}
-
-const operationClassVisitor: OpFactoryCallVisitor<MigrationOperationClass> = {
-  createIndex() {
-    return 'additive';
-  },
-  createCollection() {
-    return 'additive';
-  },
-  dropIndex() {
-    return 'destructive';
-  },
-  dropCollection() {
-    return 'destructive';
-  },
-  /* v8 ignore next 3 -- planner always provides meta with operationClass */
-  collMod(call) {
-    return call.meta?.operationClass ?? 'destructive';
-  },
-};
-
-/* v8 ignore start -- labelVisitor is only called for policy violations; not all paths exercised */
-const labelVisitor: OpFactoryCallVisitor<string> = {
-  createIndex(call) {
-    return `Create index on ${call.collection} (${formatKeys(call.keys)})`;
-  },
-  dropIndex(call) {
-    return `Drop index on ${call.collection} (${formatKeys(call.keys)})`;
-  },
-  createCollection(call) {
-    return `Create collection ${call.collection}`;
-  },
-  dropCollection(call) {
-    return `Drop collection ${call.collection}`;
-  },
-  collMod(call) {
-    return call.meta?.label ?? `Modify collection ${call.collection}`;
-  },
-};
-/* v8 ignore stop */
-
 export type PlanCallsResult =
   | { readonly kind: 'success'; readonly calls: OpFactoryCall[] }
@@ -247,10 +204,9 @@ export class MongoMigrationPlanner implements MigrationPlanner<'mongo', 'mongo'>
 
     for (const call of allCalls) {
-      const opClass = call.accept(operationClassVisitor);
-      if (!options.policy.allowedOperationClasses.includes(opClass)) {
+      if (!options.policy.allowedOperationClasses.includes(call.operationClass)) {
         conflicts.push({
           kind: 'policy-violation',
-          summary: `${opClass} operation disallowed: ${call.accept(labelVisitor)}`,
-          why: `Policy does not allow '${opClass}' operations`,
+          summary: `${call.operationClass} operation disallowed: ${call.label}`,
+          why: `Policy does not allow '${call.operationClass}' operations`,
         });
       }
```

## Item 103

Commit subject: refactor(examples): drop no-op casts from transaction demo
File: `examples/prisma-next-demo-sqlite/src/transactions/create-user-with-posts.ts` (prisma/prisma)

```diff
diff --git a/examples/prisma-next-demo-sqlite/src/transactions/create-user-with-posts.ts b/examples/prisma-next-demo-sqlite/src/transactions/create-user-with-posts.ts
index dfcfca0fe0..a39a7cd4c8 100644
--- a/examples/prisma-next-demo-sqlite/src/transactions/create-user-with-posts.ts
+++ b/examples/prisma-next-demo-sqlite/src/transactions/create-user-with-posts.ts
@@ -1,9 +1,4 @@
-import type { DefaultModelRow } from '@prisma-next/sql-orm-client';
-import { blindCast } from '@prisma-next/utils/casts';
-import type { Contract } from '../prisma/contract.d';
 import { db } from '../prisma/db';
 
-type UserRow = DefaultModelRow<Contract, 'User'>;
-
 export interface CreateUserWithPostsInput {
   readonly id: string;
@@ -17,10 +12,8 @@ export async function createUserWithPosts(input: CreateUserWithPostsInput) {
   return db.transaction(async (tx) => {
     const user = await tx.orm.User.select('id', 'email', 'displayName').create({
-      id: blindCast<UserRow['id'], 'opaque UUID brand over string input'>(input.id),
+      id: input.id,
       email: input.email,
       displayName: input.displayName,
-      createdAt: blindCast<UserRow['createdAt'], 'opaque datetime brand over Date input'>(
-        new Date(),
-      ),
+      createdAt: new Date(),
     });
```

## Item 104

Commit subject: Refactor HITL details fetching to use exact dagId and taskId (#54319)
File: `airflow-core/src/airflow/ui/src/pages/HITLTaskInstances/HITLTaskInstances.tsx` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/ui/src/pages/HITLTaskInstances/HITLTaskInstances.tsx b/airflow-core/src/airflow/ui/src/pages/HITLTaskInstances/HITLTaskInstances.tsx
index 403d7b2d17..a20175d2c5 100644
--- a/airflow-core/src/airflow/ui/src/pages/HITLTaskInstances/HITLTaskInstances.tsx
+++ b/airflow-core/src/airflow/ui/src/pages/HITLTaskInstances/HITLTaskInstances.tsx
@@ -134,7 +134,9 @@ export const HITLTaskInstances = () => {
   const { data, error, isLoading } = useHumanInTheLoopServiceGetHitlDetails(
     {
-      dagIdPattern: dagId,
+      dagId,
       dagRunId: runId,
       responseReceived: Boolean(responseReceived) ? responseReceived === "true" : undefined,
+      taskId: Boolean(groupId) ? undefined : taskId,
+      taskIdPattern: groupId,
     },
     undefined,
@@ -145,19 +147,9 @@ export const HITLTaskInstances = () => {
   );
 
-  const filteredData = data?.hitl_details.filter((hitl) => {
-    if (taskId !== undefined) {
-      return hitl.task_instance.task_id === taskId;
-    } else if (groupId !== undefined) {
-      return hitl.task_instance.task_id.includes(groupId);
-    }
-
-    return true;
-  });
-
   return (
     <Box>
       {!Boolean(dagId) && !Boolean(runId) && !Boolean(taskId) ? (
         <Heading size="md">
-          {filteredData?.length} {translate("requiredAction", { count: filteredData?.length })}
+          {data?.total_entries} {translate("requiredAction", { count: data?.total_entries })}
         </Heading>
       ) : undefined}
@@ -169,5 +161,5 @@ export const HITLTaskInstances = () => {
           translate,
         })}
-        data={filteredData ?? []}
+        data={data?.hitl_details ?? []}
         errorMessage={<ErrorAlert error={error} />}
         initialState={tableURLState}
@@ -175,5 +167,5 @@ export const HITLTaskInstances = () => {
         modelName={translate("requiredAction_other")}
         onStateChange={setTableURLState}
-        total={filteredData?.length}
+        total={data?.total_entries}
       />
     </Box>
```

## Item 105

Commit subject: refactor(examples/lit/basic): infer the controller types from the query and mutation functions instead of passing generics (#12184)
File: `examples/lit/basic/src/mutation.ts` (TanStack/query)

```diff
diff --git a/examples/lit/basic/src/mutation.ts b/examples/lit/basic/src/mutation.ts
index 422be6606..785369579 100644
--- a/examples/lit/basic/src/mutation.ts
+++ b/examples/lit/basic/src/mutation.ts
@@ -7,5 +7,5 @@ import {
 } from '@tanstack/lit-query'
 import { addTodoOnServer, fetchTodosFromServer, resetTodoApi } from './todoApi'
-import type { Todo, TodosResponse } from './todoApi'
+import type { TodosResponse } from './todoApi'
 
 resetTodoApi()
@@ -38,33 +38,30 @@ class MutationExample extends LitElement {
   private nextTitle = 'Created from mutation example'
 
-  private readonly todos = createQueryController<TodosResponse, Error>(this, {
+  private readonly todos = createQueryController(this, {
     queryKey: ['todos'],
     queryFn: fetchTodosFromServer,
   })
 
-  private readonly addTodo = createMutationController<Todo, Error, string>(
-    this,
-    {
-      mutationKey: ['create-todo'],
-      mutationFn: addTodoOnServer,
-      onSuccess: (created) => {
-        queryClient.setQueryData<TodosResponse>(['todos'], (existing) => {
-          if (!existing) {
-            return {
-              items: [created],
-              requestCount: 0,
-              source: 'cache',
-            }
-          }
-
+  private readonly addTodo = createMutationController(this, {
+    mutationKey: ['create-todo'],
+    mutationFn: addTodoOnServer,
+    onSuccess: (created) => {
+      queryClient.setQueryData<TodosResponse>(['todos'], (existing) => {
+        if (!existing) {
           return {
-            items: [...existing.items, created],
-            requestCount: existing.requestCount,
+            items: [created],
+            requestCount: 0,
             source: 'cache',
           }
-        })
-      },
+        }
+
+        return {
+          items: [...existing.items, created],
+          requestCount: existing.requestCount,
+          source: 'cache',
+        }
+      })
     },
-  )
+  })
 
   protected override createRenderRoot(): HTMLElement | DocumentFragment {
```

## Item 106

Commit subject: Refactor Aya Vision with modular (#36688)
File: `src/transformers/models/aya_vision/modeling_aya_vision.py` (huggingface/transformers)

```diff
diff --git a/src/transformers/models/aya_vision/modeling_aya_vision.py b/src/transformers/models/aya_vision/modeling_aya_vision.py
index f2ae7b885..021898931 100644
--- a/src/transformers/models/aya_vision/modeling_aya_vision.py
+++ b/src/transformers/models/aya_vision/modeling_aya_vision.py
@@ -1,2 +1,8 @@
+#                🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨
+#           This file was automatically generated from src/transformers/models/aya_vision/modular_aya_vision.py.
+#               Do NOT edit this file manually as any edits will be overwritten by the generation of
+#             the file from the modular. If any change should be done, please apply the change to the
+#                          modular_aya_vision.py file directly. One of our CI enforces this.
+#                🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨🚨
 # coding=utf-8
 # Copyright 2025 the Cohere Inc. team. All rights reserved.
@@ -13,5 +19,4 @@
 # See the License for the specific language governing permissions and
 # limitations under the License.
-"""PyTorch AyaVision model."""
 
 from dataclasses import dataclass
@@ -19,5 +24,4 @@ from typing import List, Optional, Tuple, Union
 
 import torch
-import torch.utils.checkpoint
 from torch import nn
 
@@ -30,57 +34,14 @@ from ...utils import (
     add_start_docstrings_to_model_forward,
     is_torchdynamo_compiling,
-    logging,
     replace_return_docstrings,
 )
+from ...utils.deprecation import deprecate_kwarg
 from ..auto import AutoModel, AutoModelForCausalLM
 from .configuration_aya_vision import AyaVisionConfig
 
 
-logger = logging.get_logger(__name__)
-
 _CONFIG_FOR_DOC = "AyaVisionConfig"
 
 
-# copied from transformers.models.Llava.modeling_llava.LlavaCausalLMOutputWithPast
-@dataclass
-class AyaVisionCausalLMOutputWithPast(ModelOutput):
-    """
-    Base class for AyaVision causal language model (or autoregressive) outputs.
-
-    Args:
-        loss (`torch.FloatTensor` of shape `(1,)`, *optional*, returned when `labels` is provided):
-            Language modeling loss (for next-token prediction).
-        logits (`torch.FloatTensor` of shape `(batch_size, sequence_length, config.vocab_size)`):
-            Prediction scores of the language modeling head (scores for each vocabulary token before SoftMax).
-        past_key_values (`tuple(tuple(torch.FloatTensor))`, *optional*, returned when `use_cache=True` is passed or when `config.use_cache=True`):
-            Tuple of `tuple(torch.FloatTensor)` of length `config.n_layers`, with each tuple having 2 tensors of shape
-            `(batch_size, num_heads, sequence_length, embed_size_per_head)`)
-
-            Contains pre-computed hidden-states (key and values in the self-attention blocks) that can be used (see
-            `past_key_values` input) to speed up sequential decoding.
-        hidden_states (`tuple(torch.FloatTensor)`, *optional*, returned when `output_hidden_states=True` is passed or when `config.output_hidden_states=True`):
-            Tuple of `torch.FloatTensor` (one for the output of the embeddings, if the model has an embedding layer, +
-            one for the output of each layer) of shape `(batch_size, sequence_length, hidden_size)`.
-
-            Hidden-states of the model at the output of each layer plus the optional initial embedding outputs.
-        attentions (`tuple(torch.FloatTensor)`, *optional*, returned when `output_attentions=True` is passed or when `config.output_attentions=True`):
-            Tuple of `torch.FloatTensor` (one for each layer) of shape `(batch_size, num_heads, sequence_length,
-            sequence_length)`.
-
-            Attentions weights after the attention softmax, used to compute the weighted average in the self-attention
-            heads.
-        image_hidden_states (`torch.FloatTensor`, *optional*):
-            A `torch.FloatTensor` of size (batch_size * num_patches, num_images, sequence_length, hidden_size)`.
-            image_hidden_states of the model produced by the vision encoder and after projecting the last hidden state.
-    """
-
-    loss: Optional[torch.FloatTensor] = None
-    logits: torch.FloatTensor = None
-    past_key_values: Optional[List[torch.FloatTensor]] = None
-    hidden_states: Optional[Tuple[torch.FloatTensor]] = None
-    attentions: Optional[Tuple[torch.FloatTensor]] = None
-    image_hidden_states: Optional[torch.FloatTensor] = None
-
-
 class AyaVisionMultiModalProjector(nn.Module):
     def __init__(self, config: AyaVisionConfig):
@@ -163,8 +124,11 @@ class AyaVisionPreTrainedModel(PreTrainedModel):
     _supports_flash_attn_2 = True
     _supports_sdpa = True
+    _supports_quantized_cache = False
+    _supports_static_cache = False
 
     def _init_weights(self, module):
         # important: this ported version of AyaVision isn't meant for training from scratch - only
         # inference and fine-tuning - so the proper init weights code has been removed - the original codebase
+        # https://github.com/haotian-liu/AyaVision/tree/main/aya_vision should serve for that purpose
         std = (
             self.config.initializer_range
@@ -186,5 +150,45 @@ class AyaVisionPreTrainedModel(PreTrainedModel):
 
 
-AYA_VISION_INPUTS_DOCSTRING = r"""
+@dataclass
+class AyaVisionCausalLMOutputWithPast(ModelOutput):
+    """
+    Base class for AyaVision causal language model (or autoregressive) outputs.
+
+    Args:
+        loss (`torch.FloatTensor` of shape `(1,)`, *optional*, returned when `labels` is provided):
+            Language modeling loss (for next-token prediction).
+        logits (`torch.FloatTensor` of shape `(batch_size, sequence_length, config.vocab_size)`):
+            Prediction scores of the language modeling head (scores for each vocabulary token before SoftMax).
+        past_key_values (`tuple(tuple(torch.FloatTensor))`, *optional*, returned when `use_cache=True` is passed or when `config.use_cache=True`):
+            Tuple of `tuple(torch.FloatTensor)` of length `config.n_layers`, with each tuple having 2 tensors of shape
+            `(batch_size, num_heads, sequence_length, embed_size_per_head)`)
+
+            Contains pre-computed hidden-states (key and values in the self-attention blocks) that can be used (see
+            `past_key_values` input) to speed up sequential decoding.
+        hidden_states (`tuple(torch.FloatTensor)`, *optional*, returned when `output_hidden_states=True` is passed or when `config.output_hidden_states=True`):
+            Tuple of `torch.FloatTensor` (one for the output of the embeddings, if the model has an embedding layer, +
+            one for the output of each layer) of shape `(batch_size, sequence_length, hidden_size)`.
+
+            Hidden-states of the model at the output of each layer plus the optional initial embedding outputs.
+        attentions (`tuple(torch.FloatTensor)`, *optional*, returned when `output_attentions=True` is passed or when `config.output_attentions=True`):
+            Tuple of `torch.FloatTensor` (one for each layer) of shape `(batch_size, num_heads, sequence_length,
+            sequence_length)`.
+
+            Attentions weights after the attention softmax, used to compute the weighted average in the self-attention
+            heads.
+        image_hidden_states (`torch.FloatTensor`, *optional*):
+            A `torch.FloatTensor` of size (batch_size, num_images, sequence_length, hidden_size)`.
+            image_hidden_states of the model produced by the vision encoder and after projecting the last hidden state.
+    """
+
+    loss: Optional[torch.FloatTensor] = None
+    logits: torch.FloatTensor = None
+    past_key_values: Optional[List[torch.FloatTensor]] = None
+    hidden_states: Optional[Tuple[torch.FloatTensor]] = None
+    attentions: Optional[Tuple[torch.FloatTensor]] = None
+    image_hidden_states: Optional[torch.FloatTensor] = None
+
+
+AYA_VISION_INPUTS_DOCSTRING = """
     Args:
         input_ids (`torch.LongTensor` of shape `(batch_size, sequence_length)`):
@@ -198,5 +202,5 @@ AYA_VISION_INPUTS_DOCSTRING = r"""
         pixel_values (`torch.FloatTensor` of shape `(batch_size, num_channels, image_size, image_size)):
             The tensors corresponding to the input images. Pixel values can be obtained using
-            [`AutoImageProcessor`]. See [`GotOcr2ImageProcessor.__call__`] for details. [`CohereProcessor`] uses
+            [`AutoImageProcessor`]. See [`GotOcr2ImageProcessor.__call__`] for details. [`AyaVisionProcessor`] uses
             [`GotOcr2ImageProcessor`] for processing images.
         attention_mask (`torch.Tensor` of shape `(batch_size, sequence_length)`, *optional*):
@@ -238,10 +242,11 @@ AYA_VISION_INPUTS_DOCSTRING = r"""
             is useful if you want more control over how to convert `input_ids` indices into associated vectors than the
             model's internal embedding lookup matrix.
-        vision_feature_layer (`int`, *optional*, defaults to -2):
-            The index of the layer to select the vision feature.
+        vision_feature_layer (`Union[int, List[int]], *optional*, defaults to -2`):
+            The index of the layer to select the vision feature. If multiple indices are provided,
+            the vision feature of the corresponding indices will be concatenated to form the
+            vision features.
         vision_feature_select_strategy (`str`, *optional*, defaults to `"default"`):
(diff cut at 160 lines)
```

## Item 107

Commit subject: Refactor `Variable.set` to use shared upsert helper for repeated code (#65936)
File: `airflow-core/src/airflow/models/variable.py` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/models/variable.py b/airflow-core/src/airflow/models/variable.py
index 48fa014879..9bc2ba9be9 100644
--- a/airflow-core/src/airflow/models/variable.py
+++ b/airflow-core/src/airflow/models/variable.py
@@ -47,4 +47,31 @@ log = logging.getLogger(__name__)
 
 
+def _build_variable_upsert_stmt(
+    dialect: str | None,
+    model: type[Variable],
+    conflict_cols: list[str],
+    values: dict[str, Any],
+    update_fields: dict[str, Any],
+) -> MySQLInsert | PostgreSQLInsert | SQLiteInsert:
+    """Return a dialect-specific INSERT ... ON CONFLICT UPDATE statement."""
+    stmt: MySQLInsert | PostgreSQLInsert | SQLiteInsert
+    if dialect == "postgresql":
+        from sqlalchemy.dialects.postgresql import insert as pg_insert
+
+        stmt = pg_insert(model).values(**values)
+        stmt = stmt.on_conflict_do_update(index_elements=conflict_cols, set_=update_fields)
+    elif dialect == "mysql":
+        from sqlalchemy.dialects.mysql import insert as mysql_insert
+
+        stmt = mysql_insert(model).values(**values)
+        stmt = stmt.on_duplicate_key_update(**update_fields)
+    else:
+        from sqlalchemy.dialects.sqlite import insert as sqlite_insert
+
+        stmt = sqlite_insert(model).values(**values)
+        stmt = stmt.on_conflict_do_update(index_elements=conflict_cols, set_=update_fields)
+    return stmt
+
+
 class Variable(Base, LoggingMixin):
     """A generic way to store and retrieve arbitrary content or settings as a simple key/value store."""
@@ -258,63 +285,20 @@ class Variable(Base, LoggingMixin):
             is_encrypted = new_variable.is_encrypted
 
-            # Create dialect-specific upsert statement
-            dialect_name = get_dialect_name(session)
-            stmt: MySQLInsert | PostgreSQLInsert | SQLiteInsert
-
-            if dialect_name == "postgresql":
-                from sqlalchemy.dialects.postgresql import insert as pg_insert
-
-                pg_stmt = pg_insert(Variable).values(
-                    key=key,
-                    val=val,
-                    description=description,
-                    is_encrypted=is_encrypted,
-                    team_name=team_name,
-                )
-                stmt = pg_stmt.on_conflict_do_update(
-                    index_elements=["key"],
-                    set_=dict(
-                        val=val,
-                        description=description,
-                        is_encrypted=is_encrypted,
-                        team_name=team_name,
-                    ),
-                )
-            elif dialect_name == "mysql":
-                from sqlalchemy.dialects.mysql import insert as mysql_insert
-
-                mysql_stmt = mysql_insert(Variable).values(
-                    key=key,
-                    val=val,
-                    description=description,
-                    is_encrypted=is_encrypted,
-                    team_name=team_name,
-                )
-                stmt = mysql_stmt.on_duplicate_key_update(
-                    val=val,
-                    description=description,
-                    is_encrypted=is_encrypted,
-                    team_name=team_name,
-                )
-            else:
-                from sqlalchemy.dialects.sqlite import insert as sqlite_insert
-
-                sqlite_stmt = sqlite_insert(Variable).values(
-                    key=key,
-                    val=val,
-                    description=description,
-                    is_encrypted=is_encrypted,
-                    team_name=team_name,
-                )
-                stmt = sqlite_stmt.on_conflict_do_update(
-                    index_elements=["key"],
-                    set_=dict(
-                        val=val,
-                        description=description,
-                        is_encrypted=is_encrypted,
-                        team_name=team_name,
-                    ),
-                )
-
+            upsert_values = dict(
+                key=key,
+                val=val,
+                description=description,
+                is_encrypted=is_encrypted,
+                team_name=team_name,
+            )
+            update_fields = dict(
+                val=val,
+                description=description,
+                is_encrypted=is_encrypted,
+                team_name=team_name,
+            )
+            stmt = _build_variable_upsert_stmt(
+                get_dialect_name(session), Variable, ["key"], upsert_values, update_fields
+            )
             session.execute(stmt)
             # invalidate key in cache for faster propagation
```

## Item 108

Commit subject: refactor: remove canary release workflows (#13794)
File: `scripts/release.js` (vuejs/core)

```diff
diff --git a/scripts/release.js b/scripts/release.js
index cd287df..ec166c0 100644
--- a/scripts/release.js
+++ b/scripts/release.js
@@ -37,7 +37,4 @@ const { values: args, positionals } = parseArgs({
       type: 'string',
     },
-    canary: {
-      type: 'boolean',
-    },
     skipBuild: {
       type: 'boolean',
@@ -70,7 +67,6 @@ const isDryRun = args.dry
 let skipTests = args.skipTests
 const skipBuild = args.skipBuild
-const isCanary = args.canary
-const skipPrompts = args.skipPrompts || args.canary
-const skipGit = args.skipGit || args.canary
+const skipPrompts = args.skipPrompts
+const skipGit = args.skipGit
 
 const packages = fs
@@ -99,16 +95,4 @@ const isCorePackage = (/** @type {string} */ pkgName) => {
 }
 
-const renamePackageToCanary = (/** @type {string} */ pkgName) => {
-  if (pkgName === 'vue') {
-    return '@vue/canary'
-  }
-
-  if (isCorePackage(pkgName)) {
-    return `${pkgName}-canary`
-  }
-
-  return pkgName
-}
-
 const keepThePackageName = (/** @type {string} */ pkgName) => pkgName
 
@@ -152,55 +136,4 @@ async function main() {
   let targetVersion = positionals[0]
 
-  if (isCanary) {
-    // The canary version string format is `3.yyyyMMdd.0` (or `3.yyyyMMdd.0-minor.0` for minor)
-    // Use UTC date so that it's consistent across CI and maintainers' machines
-    const date = new Date()
-    const yyyy = date.getUTCFullYear()
-    const MM = (date.getUTCMonth() + 1).toString().padStart(2, '0')
-    const dd = date.getUTCDate().toString().padStart(2, '0')
-
-    const major = semver.major(currentVersion)
-    const datestamp = `${yyyy}${MM}${dd}`
-    let canaryVersion
-
-    canaryVersion = `${major}.${datestamp}.0`
-    if (args.tag && args.tag !== 'latest') {
-      canaryVersion = `${major}.${datestamp}.0-${args.tag}.0`
-    }
-
-    // check the registry to avoid version collision
-    // in case we need to publish more than one canary versions in a day
-    try {
-      const pkgName = renamePackageToCanary('vue')
-      const { stdout } = await run(
-        'pnpm',
-        ['view', `${pkgName}@~${canaryVersion}`, 'version', '--json'],
-        { stdio: 'pipe' },
-      )
-      let versions = JSON.parse(/** @type {string} */ (stdout))
-      versions = Array.isArray(versions) ? versions : [versions]
-      const latestSameDayPatch = /** @type {string} */ (
-        semver.maxSatisfying(versions, `~${canaryVersion}`)
-      )
-
-      canaryVersion = /** @type {string} */ (
-        semver.inc(latestSameDayPatch, 'patch')
-      )
-      if (args.tag && args.tag !== 'latest') {
-        canaryVersion = /** @type {string} */ (
-          semver.inc(latestSameDayPatch, 'prerelease', args.tag)
-        )
-      }
-    } catch (/** @type {any} */ e) {
-      if (/E404/.test(e.message)) {
-        // the first patch version on that day
-      } else {
-        throw e
-      }
-    }
-
-    targetVersion = canaryVersion
-  }
-
   if (!targetVersion) {
     // no explicit version, offer suggestions
@@ -240,9 +173,5 @@ async function main() {
 
   if (skipPrompts) {
-    step(
-      isCanary
-        ? `Releasing canary version v${targetVersion}...`
-        : `Releasing v${targetVersion}...`,
-    )
+    step(`Releasing v${targetVersion}...`)
   } else {
     /** @type {{ yes: boolean }} */
@@ -262,8 +191,5 @@ async function main() {
   // update all package versions and inter-dependencies
   step('\nUpdating cross dependencies...')
-  updateVersions(
-    targetVersion,
-    isCanary ? renamePackageToCanary : keepThePackageName,
-  )
+  updateVersions(targetVersion, keepThePackageName)
   versionUpdated = true
 
@@ -286,9 +212,6 @@ async function main() {
 
   // update pnpm-lock.yaml
-  // skipped during canary release because the package names changed and installing with `workspace:*` would fail
-  if (!isCanary) {
-    step('\nUpdating lockfile...')
-    await run(`pnpm`, ['install', '--prefer-offline'])
-  }
+  step('\nUpdating lockfile...')
+  await run(`pnpm`, ['install', '--prefer-offline'])
 
   if (!skipGit) {
@@ -458,32 +381,7 @@ function updatePackage(pkgRoot, version, getNewPackageName) {
   pkg.name = getNewPackageName(pkg.name)
   pkg.version = version
-  if (isCanary) {
-    updateDeps(pkg, 'dependencies', version, getNewPackageName)
-    updateDeps(pkg, 'peerDependencies', version, getNewPackageName)
-  }
   fs.writeFileSync(pkgPath, JSON.stringify(pkg, null, 2) + '\n')
 }
 
-/**
- * @param {Package} pkg
- * @param {'dependencies' | 'peerDependencies'} depType
- * @param {string} version
- * @param {(pkgName: string) => string} getNewPackageName
- */
-function updateDeps(pkg, depType, version, getNewPackageName) {
-  const deps = pkg[depType]
-  if (!deps) return
-  Object.keys(deps).forEach(dep => {
-    if (isCorePackage(dep)) {
-      const newName = getNewPackageName(dep)
-      const newVersion = newName === dep ? version : `npm:${newName}@${version}`
-      console.log(
-        pico.yellow(`${pkg.name} -> ${depType} -> ${dep}@${newVersion}`),
-      )
-      deps[dep] = newVersion
-    }
-  })
-}
-
 async function buildPackages() {
(diff cut at 160 lines)
```

## Item 109

Commit subject: refactor(examples/react/react-native): pass the movie title in route params and show the cached list item as 'placeholderData' (#12037)
File: `examples/react/react-native/src/screens/MovieDetailsScreen.tsx` (TanStack/query)

```diff
diff --git a/examples/react/react-native/src/screens/MovieDetailsScreen.tsx b/examples/react/react-native/src/screens/MovieDetailsScreen.tsx
index 62cc0288e..763803198 100644
--- a/examples/react/react-native/src/screens/MovieDetailsScreen.tsx
+++ b/examples/react/react-native/src/screens/MovieDetailsScreen.tsx
@@ -2,10 +2,10 @@ import * as React from 'react'
 import { RefreshControl, ScrollView, StyleSheet, View } from 'react-native'
 import { Paragraph, Title } from 'react-native-paper'
-import { useQuery } from '@tanstack/react-query'
+import { useQuery, useQueryClient } from '@tanstack/react-query'
 import { LoadingIndicator } from '../components/LoadingIndicator'
 import { ErrorMessage } from '../components/ErrorMessage'
 import { useRefreshByUser } from '../hooks/useRefreshByUser'
 import { fetchMovie } from '../lib/api'
-import type { MovieDetails } from '../lib/api'
+import type { Movie, MovieDetails } from '../lib/api'
 import type { MoviesStackNavigator } from '../navigation/types'
 import type { StackNavigationProp } from '@react-navigation/stack'
@@ -23,8 +23,15 @@ type Props = {
 
 export function MovieDetailsScreen({ route }: Props) {
-  const { isPending, error, data, refetch } = useQuery<MovieDetails, Error>({
-    queryKey: ['movie', route.params.movie.title],
-    queryFn: () => fetchMovie(route.params.movie.title),
-    initialData: route.params.movie as MovieDetails,
+  const { title } = route.params
+  const queryClient = useQueryClient()
+  const { isPending, isError, error, data, refetch } = useQuery<
+    Movie | MovieDetails
+  >({
+    queryKey: ['movie', title],
+    queryFn: () => fetchMovie(title),
+    placeholderData: () =>
+      queryClient
+        .getQueryData<Array<Movie>>(['movies'])
+        ?.find((movie) => movie.title === title),
   })
 
@@ -32,6 +39,5 @@ export function MovieDetailsScreen({ route }: Props) {
 
   if (isPending) return <LoadingIndicator />
-  if (error) return <ErrorMessage message={error.message}></ErrorMessage>
-  if (!data) return null
+  if (isError) return <ErrorMessage message={error.message}></ErrorMessage>
 
   return (
@@ -49,5 +55,5 @@ export function MovieDetailsScreen({ route }: Props) {
         </Title>
       </View>
-      {data.info ? (
+      {'info' in data ? (
         <>
           <View style={styles.infoRow}>
```

## Item 110

Commit subject: refactor(langchain): resolve pydantic deprecation warnings (#33125)
File: `libs/langchain/langchain/output_parsers/yaml.py` (langchain-ai/langchain)

```diff
diff --git a/libs/langchain/langchain/output_parsers/yaml.py b/libs/langchain/langchain/output_parsers/yaml.py
index 297a24498..75f82eb5c 100644
--- a/libs/langchain/langchain/output_parsers/yaml.py
+++ b/libs/langchain/langchain/output_parsers/yaml.py
@@ -35,7 +35,5 @@ class YamlOutputParser(BaseOutputParser[T]):
 
             json_object = yaml.safe_load(yaml_str)
-            if hasattr(self.pydantic_object, "model_validate"):
-                return self.pydantic_object.model_validate(json_object)
-            return self.pydantic_object.parse_obj(json_object)
+            return self.pydantic_object.model_validate(json_object)
 
         except (yaml.YAMLError, ValidationError) as e:
@@ -47,13 +45,5 @@ class YamlOutputParser(BaseOutputParser[T]):
     def get_format_instructions(self) -> str:
         # Copy schema to avoid altering original Pydantic schema.
-        if hasattr(self.pydantic_object, "model_json_schema"):
-            # Pydantic v2
-            schema = dict(self.pydantic_object.model_json_schema().items())
-        elif hasattr(self.pydantic_object, "schema"):
-            # Pydantic v1
-            schema = dict(self.pydantic_object.schema().items())
-        else:
-            msg = "Pydantic object must have either model_json_schema or schema method"
-            raise ValueError(msg)
+        schema = dict(self.pydantic_object.model_json_schema().items())
 
         # Remove extraneous fields.
```

## Item 111

Commit subject: [internal] Refactor `useForkRef` TS types: tighten `cleanupRef` and simplify ref typing (#46967)
File: `packages/mui-utils/src/useForkRef/useForkRef.ts` (mui/material-ui)

```diff
diff --git a/packages/mui-utils/src/useForkRef/useForkRef.ts b/packages/mui-utils/src/useForkRef/useForkRef.ts
index dd1db1a23..16aad38df 100644
--- a/packages/mui-utils/src/useForkRef/useForkRef.ts
+++ b/packages/mui-utils/src/useForkRef/useForkRef.ts
@@ -20,7 +20,7 @@ export default function useForkRef<Instance>(
   ...refs: Array<React.Ref<Instance> | undefined>
 ): React.RefCallback<Instance> | null {
-  const cleanupRef = React.useRef<void | (() => void)>(undefined);
+  const cleanupRef = React.useRef<() => void>(undefined);
 
-  const refEffect = React.useCallback((instance: Instance | null) => {
+  const refEffect = React.useCallback((instance: Instance) => {
     const cleanups = refs.map((ref) => {
       if (ref == null) {
@@ -38,7 +38,7 @@ export default function useForkRef<Instance>(
       }
 
-      (ref as React.RefObject<Instance | null>).current = instance;
+      ref.current = instance;
       return () => {
-        (ref as React.RefObject<Instance | null>).current = null;
+        ref.current = null;
       };
     });
@@ -58,9 +58,9 @@ export default function useForkRef<Instance>(
       if (cleanupRef.current) {
         cleanupRef.current();
-        (cleanupRef as React.RefObject<void | (() => void)>).current = undefined;
+        cleanupRef.current = undefined;
       }
 
       if (value != null) {
-        (cleanupRef as React.RefObject<void | (() => void)>).current = refEffect(value);
+        cleanupRef.current = refEffect(value);
       }
     };
```

## Item 112

Commit subject: refactor(pattern-router): reduce bundle size and remove outdated comments (#3936)
File: `src/router/pattern-router/router.ts` (honojs/hono)

```diff
diff --git a/src/router/pattern-router/router.ts b/src/router/pattern-router/router.ts
index 5f59947..d52c440 100644
--- a/src/router/pattern-router/router.ts
+++ b/src/router/pattern-router/router.ts
@@ -2,5 +2,5 @@ import type { Params, Result, Router } from '../../router'
 import { METHOD_NAME_ALL, UnsupportedPathError } from '../../router'
 
-type Route<T> = [RegExp, string, T] // [pattern, method, handler, path]
+type Route<T> = [RegExp, string, T] // [pattern, method, handler]
 
 const emptyParams = Object.create(null)
@@ -31,11 +31,13 @@ export class PatternRouter<T> implements Router<T> {
     )
 
-    let re
     try {
-      re = new RegExp(`^${parts.join('')}${endsWithWildcard ? '' : '/?$'}`)
+      this.#routes.push([
+        new RegExp(`^${parts.join('')}${endsWithWildcard ? '' : '/?$'}`),
+        method,
+        handler,
+      ])
     } catch {
       throw new UnsupportedPathError()
     }
-    this.#routes.push([re, method, handler])
   }
```

## Item 113

Commit subject: refactor(ui): consolidate ws handlers definition and remove unused code (#10946)
File: `packages/ui/client/composables/client/index.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/ui/client/composables/client/index.ts b/packages/ui/client/composables/client/index.ts
index 110a2ebb..ba2f4715 100644
--- a/packages/ui/client/composables/client/index.ts
+++ b/packages/ui/client/composables/client/index.ts
@@ -10,5 +10,5 @@ import type {
 import type { BrowserRunnerState } from '../../../types'
 import type { VitestClient } from './ws'
-import { computed, reactive as reactiveVue, ref, shallowRef, watch } from 'vue'
+import { computed, ref, shallowRef, watch } from 'vue'
 import { explorerTree } from '~/composables/explorer'
 import { isFileNode } from '~/composables/explorer/utils'
@@ -25,13 +25,11 @@ import { createWsClient } from './ws'
 export { isReport } from '../../constants'
 
-export const client: VitestClient = (function createVitestClient() {
+function createVitestClient(): VitestClient {
+  let client: VitestClient
   if (isReport) {
-    return createStaticClient()
+    client = createStaticClient()
   }
   else {
-    return createWsClient(ENTRY_URL, {
-      reactive: (data, ctxKey) => {
-        return ctxKey === 'state' ? reactiveVue(data as any) as any : shallowRef(data)
-      },
+    client = createWsClient(ENTRY_URL, {
       handlers: {
         onTestAnnotate(testId: string, annotation: TestAnnotation) {
@@ -41,10 +39,20 @@ export const client: VitestClient = (function createVitestClient() {
           explorerTree.recordTestArtifact(testId, artifact)
         },
+        onSpecsCollected(specs, startTime) {
+          specs?.forEach(([config, file]) => {
+            client.state.clearFiles({ config }, [file])
+          })
+          explorerTree.startTime = startTime || performance.now()
+        },
+        onCollected(files) {
+          client.state.collectFiles(files)
+        },
         onTaskUpdate(packs: RunnerTaskResultPack[], events: RunnerTaskEventPack[]) {
+          client.state.updateTasks(packs)
           explorerTree.resumeRun(packs, events)
           testRunState.value = 'running'
         },
-        onSpecsCollected(_specs, startTime) {
-          explorerTree.startTime = startTime || performance.now()
+        onUserConsoleLog(log) {
+          client.state.updateUserLog(log)
         },
         onFinished(_files, errors, _coverage, executionTime) {
@@ -67,5 +75,8 @@ export const client: VitestClient = (function createVitestClient() {
     })
   }
-})()
+  return client
+}
+
+export const client: VitestClient = createVitestClient()
 
 export const config = shallowRef<Partial<SerializedRootConfig>>({} as any)
```

## Item 114

Commit subject: refactor: emit the content data store as a JSON string (#17430)
File: `packages/astro/src/content/vite-plugin-content-virtual-mod.ts` (withastro/astro)

```diff
diff --git a/packages/astro/src/content/vite-plugin-content-virtual-mod.ts b/packages/astro/src/content/vite-plugin-content-virtual-mod.ts
index d871d5508..0246296f0 100644
--- a/packages/astro/src/content/vite-plugin-content-virtual-mod.ts
+++ b/packages/astro/src/content/vite-plugin-content-virtual-mod.ts
@@ -1,5 +1,4 @@
 import nodeFs from 'node:fs';
 import { fileURLToPath } from 'node:url';
-import { dataToEsm } from '@rollup/pluginutils';
 import { isRunnableDevEnvironment, normalizePath, type Plugin, type ViteDevServer } from 'vite';
 import { ASTRO_VITE_ENVIRONMENT_NAMES } from '../core/constants.js';
@@ -32,20 +31,4 @@ import { getDataStoreChunkSize, getDataStoreDir, getDataStoreFile } from './path
 import { getContentPaths, isDeferredModule } from './utils.js';
 
-/**
- * Above this serialized data store size (in bytes), the dev server emits the
- * store as a JSON string parsed at runtime instead of a JS object literal.
- *
- * In dev, Vite's `ssrTransformScript` parses the module via rolldown/oxc-parser
- * across the NAPI bridge, which fails for very large object literals (the AST is
- * too big to convert), silently yielding an empty store (#17220). A string literal
- * keeps the AST tiny regardless of collection size. Normal-sized stores stay on the
- * object-literal path so dev matches production for the common case.
- *
- * Measured in UTF-8 bytes (not `String.length`, which counts UTF-16 code units and
- * undercounts multi-byte content like CJK), so the trigger tracks the actual data
- * volume oxc has to parse regardless of the alphabet used.
- */
-const LARGE_DATA_STORE_THRESHOLD = 5 * 1024 * 1024; // 5 MB
-
 interface AstroContentVirtualModPluginParams {
 	settings: AstroSettings;
@@ -282,22 +265,27 @@ export function astroContentVirtualModPlugin({
 
 					try {
-						const parsed = JSON.parse(jsonData);
-						// For large stores in dev, emit a JSON string parsed at runtime to
-						// avoid a huge object-literal AST that the NAPI bridge can't convert
-						// (#17220). Otherwise keep dataToEsm() so dev matches production.
-						const useRuntimeJsonParse =
-							isDev && Buffer.byteLength(jsonData) > LARGE_DATA_STORE_THRESHOLD;
-						return {
-							code: useRuntimeJsonParse
-								? `export default JSON.parse(${JSON.stringify(jsonData)})`
-								: dataToEsm(parsed, {
-										compact: true,
-									}),
-							map: { mappings: '' },
-						};
+						// Validate here so a corrupt store fails loudly with this error
+						// instead of being swallowed by the runtime's fallback to an
+						// empty store.
+						JSON.parse(jsonData);
 					} catch (err) {
 						const message = 'Could not parse JSON file';
 						this.error({ message, id, cause: err });
 					}
+
+					// A JSON string parsed at runtime keeps the module's AST tiny; an
+					// object literal grows with the store and can exceed what the
+					// NAPI bridge can convert during dev SSR transforms (#17220),
+					// and is slower for V8 to parse than JSON.parse.
+					//
+					// > Quoted from https://v8.dev/blog/cost-of-javascript-2019
+					// >
+					// > JSON.parse('…') is much faster to parse, compile, and execute
+					// compared to an equivalent JavaScript literal — not just in V8
+					// (1.7× as fast), but in all major JavaScript engines.
+					return {
+						code: `export default JSON.parse(${JSON.stringify(jsonData)})`,
+						map: { mappings: '' },
+					};
 				}
```

## Item 115

Commit subject: chore(dev-overlay): Minor cleanups to useDelayedRender hook (#79119)
File: `packages/next/src/client/components/react-dev-overlay/ui/hooks/use-delayed-render.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/client/components/react-dev-overlay/ui/hooks/use-delayed-render.ts b/packages/next/src/client/components/react-dev-overlay/ui/hooks/use-delayed-render.ts
index b790972670..4653f2d83b 100644
--- a/packages/next/src/client/components/react-dev-overlay/ui/hooks/use-delayed-render.ts
+++ b/packages/next/src/client/components/react-dev-overlay/ui/hooks/use-delayed-render.ts
@@ -1,3 +1,3 @@
-import { useState, useRef, useCallback, useEffect } from 'react'
+import { useState, useEffect } from 'react'
 
 interface Options {
@@ -7,4 +7,6 @@ interface Options {
 }
 
+type Timeout = ReturnType<typeof setTimeout>
+
 /**
  * Useful to perform CSS transitions on React components without
@@ -35,22 +37,9 @@ export function useDelayedRender(active = false, options: Options = {}) {
   const [mounted, setMounted] = useState(active)
   const [rendered, setRendered] = useState(false)
-  const renderTimerRef = useRef<number | null>(null)
-  const unmountTimerRef = useRef<number | null>(null)
-
-  const clearTimers = useCallback(() => {
-    if (renderTimerRef.current !== null) {
-      window.clearTimeout(renderTimerRef.current)
-      renderTimerRef.current = null
-    }
-    if (unmountTimerRef.current !== null) {
-      window.clearTimeout(unmountTimerRef.current)
-      unmountTimerRef.current = null
-    }
-  }, [])
 
+  const { enterDelay = 1, exitDelay = 0 } = options
   useEffect(() => {
-    const { enterDelay = 1, exitDelay = 0 } = options
-
-    clearTimers()
+    let renderTimeout: Timeout | undefined
+    let unmountTimeout: Timeout | undefined
 
     if (active) {
@@ -59,5 +48,5 @@ export function useDelayedRender(active = false, options: Options = {}) {
         setRendered(true)
       } else {
-        renderTimerRef.current = window.setTimeout(() => {
+        renderTimeout = setTimeout(() => {
           setRendered(true)
         }, enterDelay)
@@ -68,5 +57,5 @@ export function useDelayedRender(active = false, options: Options = {}) {
         setMounted(false)
       } else {
-        unmountTimerRef.current = window.setTimeout(() => {
+        unmountTimeout = setTimeout(() => {
           setMounted(false)
         }, exitDelay)
@@ -74,6 +63,9 @@ export function useDelayedRender(active = false, options: Options = {}) {
     }
 
-    return clearTimers
-  }, [active, options, clearTimers])
+    return () => {
+      clearTimeout(renderTimeout)
+      clearTimeout(unmountTimeout)
+    }
+  }, [active, enterDelay, exitDelay])
 
   return { mounted, rendered }
```

## Item 116

Commit subject: refactor(examples/react/star-wars): type the API responses and share the queries with 'queryOptions' (#12069)
File: `examples/react/star-wars/src/Film.tsx` (TanStack/query)

```diff
diff --git a/examples/react/star-wars/src/Film.tsx b/examples/react/star-wars/src/Film.tsx
index d13df7e9d..b9c687c1b 100644
--- a/examples/react/star-wars/src/Film.tsx
+++ b/examples/react/star-wars/src/Film.tsx
@@ -1,13 +1,10 @@
 import { Link as RouterLink, useParams } from 'react-router-dom'
-import { skipToken, useQuery } from '@tanstack/react-query'
-import { getCharacter, getFilm } from './api'
+import { useQuery } from '@tanstack/react-query'
+import { characterQueryOptions, filmQueryOptions } from './api'
 
 export default function Film() {
   const { filmId } = useParams()
 
-  const { data, status } = useQuery({
-    queryKey: ['film', filmId],
-    queryFn: filmId ? () => getFilm(filmId) : skipToken,
-  })
+  const { data, status } = useQuery(filmQueryOptions(filmId))
 
   if (!filmId) {
@@ -25,5 +22,5 @@ export default function Film() {
       <br />
       <h4 className="text-2xl">Characters</h4>
-      {data.characters.map((character: string) => {
+      {data.characters.map((character) => {
         const characterUrlParts = character.split('/').filter(Boolean)
         const characterId = characterUrlParts[characterUrlParts.length - 1]
@@ -35,8 +32,5 @@ export default function Film() {
 
 function Character({ characterId }: { characterId: string }) {
-  const { data, status } = useQuery({
-    queryKey: ['character', characterId],
-    queryFn: () => getCharacter(characterId),
-  })
+  const { data, status } = useQuery(characterQueryOptions(characterId))
 
   if (status !== 'success') {
```

## Item 117

Commit subject: refactor: include optional `bundledDev` in `DevEnvironment` instead of having a separate FBM `DevEnvironment` (#22587)
File: `packages/vite/src/node/server/middlewares/memoryFiles.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/server/middlewares/memoryFiles.ts b/packages/vite/src/node/server/middlewares/memoryFiles.ts
index 152989eb..4876dc66 100644
--- a/packages/vite/src/node/server/middlewares/memoryFiles.ts
+++ b/packages/vite/src/node/server/middlewares/memoryFiles.ts
@@ -3,13 +3,9 @@ import type { Connect } from '#dep-types/connect'
 import { cleanUrl } from '../../../shared/utils'
 import type { ViteDevServer } from '..'
-import { FullBundleDevEnvironment } from '../environments/fullBundleEnvironment'
 
 export function memoryFilesMiddleware(
   server: ViteDevServer,
 ): Connect.NextHandleFunction {
-  const memoryFiles =
-    server.environments.client instanceof FullBundleDevEnvironment
-      ? server.environments.client.memoryFiles
-      : undefined
+  const memoryFiles = server.environments.client.bundledDev?.memoryFiles
   if (!memoryFiles) {
     throw new Error('memoryFilesMiddleware can only be used for fullBundleMode')
```

## Item 118

Commit subject: chore: simplify parser (#18077)
File: `packages/svelte/src/compiler/phases/1-parse/read/context.js` (sveltejs/svelte)

```diff
diff --git a/packages/svelte/src/compiler/phases/1-parse/read/context.js b/packages/svelte/src/compiler/phases/1-parse/read/context.js
index 24b7e2c6..cdb239ef 100644
--- a/packages/svelte/src/compiler/phases/1-parse/read/context.js
+++ b/packages/svelte/src/compiler/phases/1-parse/read/context.js
@@ -36,34 +36,30 @@ export default function read_pattern(parser) {
 	const pattern_string = parser.template.slice(start, i);
 
-	try {
-		// the length of the `space_with_newline` has to be start - 1
-		// because we added a `(` in front of the pattern_string,
-		// which shifted the entire string to right by 1
-		// so we offset it by removing 1 character in the `space_with_newline`
-		// to achieve that, we remove the 1st space encountered,
-		// so it will not affect the `column` of the node
-		let space_with_newline = parser.template
-			.slice(0, start)
-			.replace(regex_not_newline_characters, ' ');
-		const first_space = space_with_newline.indexOf(' ');
-		space_with_newline =
-			space_with_newline.slice(0, first_space) + space_with_newline.slice(first_space + 1);
-
-		/** @type {any} */
-		let expression = remove_parens(
-			parse_expression_at(parser, `${space_with_newline}(${pattern_string} = 1)`, start - 1)
-		);
-
-		expression = expression.left;
-
-		expression.typeAnnotation = read_type_annotation(parser);
-		if (expression.typeAnnotation) {
-			expression.end = expression.typeAnnotation.end;
-		}
-
-		return expression;
-	} catch (error) {
-		parser.acorn_error(error);
+	// the length of the `space_with_newline` has to be start - 1
+	// because we added a `(` in front of the pattern_string,
+	// which shifted the entire string to right by 1
+	// so we offset it by removing 1 character in the `space_with_newline`
+	// to achieve that, we remove the 1st space encountered,
+	// so it will not affect the `column` of the node
+	let space_with_newline = parser.template
+		.slice(0, start)
+		.replace(regex_not_newline_characters, ' ');
+	const first_space = space_with_newline.indexOf(' ');
+	space_with_newline =
+		space_with_newline.slice(0, first_space) + space_with_newline.slice(first_space + 1);
+
+	/** @type {any} */
+	let expression = remove_parens(
+		parse_expression_at(parser, `${space_with_newline}(${pattern_string} = 1)`, start - 1)
+	);
+
+	expression = expression.left;
+
+	expression.typeAnnotation = read_type_annotation(parser);
+	if (expression.typeAnnotation) {
+		expression.end = expression.typeAnnotation.end;
 	}
+
+	return expression;
 }
```

## Item 119

Commit subject: Refactor devel-common/tests_common to use SQLA2 (#59849)
File: `devel-common/src/tests_common/test_utils/api_fastapi.py` (apache/airflow)

```diff
diff --git a/devel-common/src/tests_common/test_utils/api_fastapi.py b/devel-common/src/tests_common/test_utils/api_fastapi.py
index 8dffe1c980..eee7f48aec 100644
--- a/devel-common/src/tests_common/test_utils/api_fastapi.py
+++ b/devel-common/src/tests_common/test_utils/api_fastapi.py
@@ -50,6 +50,8 @@ def _masked_value_check(data, sensitive_fields):
 
 def _check_last_log(session, dag_id, event, logical_date, expected_extra=None, check_masked=False):
-    logs = (
-        session.query(
+    from sqlalchemy import select
+
+    logs = session.execute(
+        select(
             Log.dag_id,
             Log.task_id,
@@ -59,5 +61,5 @@ def _check_last_log(session, dag_id, event, logical_date, expected_extra=None, c
             Log.extra,
         )
-        .filter(
+        .where(
             Log.dag_id == dag_id,
             Log.event == event,
@@ -66,6 +68,5 @@ def _check_last_log(session, dag_id, event, logical_date, expected_extra=None, c
         .order_by(Log.dttm.desc())
         .limit(1)
-        .all()
-    )
+    ).all()
     assert len(logs) == 1
     assert logs[0].extra
@@ -78,9 +79,8 @@ def _check_last_log(session, dag_id, event, logical_date, expected_extra=None, c
 
 def _check_dag_run_note(session, dr_id, note_data):
-    dr_note = (
-        session.query(DagRunNote)
-        .join(DagRun, DagRunNote.dag_run_id == DagRun.id)
-        .filter(DagRun.run_id == dr_id)
-        .one_or_none()
+    from sqlalchemy import select
+
+    dr_note = session.scalar(
+        select(DagRunNote).join(DagRun, DagRunNote.dag_run_id == DagRun.id).where(DagRun.run_id == dr_id)
     )
     if note_data is None:
@@ -92,5 +92,7 @@ def _check_dag_run_note(session, dr_id, note_data):
 
 def _check_task_instance_note(session, ti_id, note_data):
-    ti_note = session.query(TaskInstanceNote).filter_by(ti_id=ti_id).one_or_none()
+    from sqlalchemy import select
+
+    ti_note = session.scalar(select(TaskInstanceNote).where(TaskInstanceNote.ti_id == ti_id))
     if note_data is None:
         assert ti_note is None
```

## Item 120

Commit subject: refactor(mongo-query-builder): tighten foldUpdateOps types and drop blind MongoValue casts
File: `packages/2-mongo-family/5-query-builders/query-builder/src/update-ops.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo-family/5-query-builders/query-builder/src/update-ops.ts b/packages/2-mongo-family/5-query-builders/query-builder/src/update-ops.ts
index ebcb9caf68..cb3a3c1c2b 100644
--- a/packages/2-mongo-family/5-query-builders/query-builder/src/update-ops.ts
+++ b/packages/2-mongo-family/5-query-builders/query-builder/src/update-ops.ts
@@ -1,3 +1,6 @@
-import type { MongoUpdatePipelineStage } from '@prisma-next/mongo-query-ast/execution';
+import type {
+  MongoUpdatePipelineStage,
+  MongoUpdateSpec,
+} from '@prisma-next/mongo-query-ast/execution';
 import type { MongoValue } from '@prisma-next/mongo-value';
 
@@ -92,17 +95,31 @@ export const setOnInsertOp = (path: string, value: MongoValue): TypedUpdateOp =>
 
 /**
- * Fold an array of `TypedUpdateOp` into the `Record<string, MongoValue>`
- * shape that `MongoUpdateSpec` accepts as the non-pipeline form.
- *
- * Result: `{ $set: { 'foo': 1, 'bar.baz': 2 }, $inc: { 'count': 1 }, … }`.
+ * Per-operator bucket: `{ '<fieldPath>': <operatorValue> }`. Every value is
+ * already a `MongoValue` (operators store numbers/strings/booleans/arrays
+ * directly), so no blind casts are needed at assignment sites.
+ */
+type UpdateOpBucket = Record<string, MongoValue>;
+
+/**
+ * The full nested shape that `foldUpdateOps` accumulates before returning a
+ * `MongoUpdateSpec`: `operator → fieldPath → value`. Each inner bucket is
+ * itself a `MongoDocument`-compatible record, which is why the outer map is
+ * structurally a `MongoUpdateSpec` (`Record<string, MongoValue>` where every
+ * value is a document).
+ */
+type UpdateOpBuckets = Record<string, UpdateOpBucket>;
+
+/**
+ * Fold an array of `TypedUpdateOp` into the non-pipeline variant of
+ * `MongoUpdateSpec` (`{ $set: { … }, $inc: { … }, … }`).
  *
  * Throws if the same operator targets the same path twice — a clear authoring
  * error that Mongo would otherwise silently coalesce.
  */
-export function foldUpdateOps(ops: ReadonlyArray<TypedUpdateOp>): Record<string, MongoValue> {
-  const buckets: Record<string, Record<string, MongoValue>> = {};
+export function foldUpdateOps(ops: ReadonlyArray<TypedUpdateOp>): MongoUpdateSpec {
+  const buckets: UpdateOpBuckets = {};
   const seen = new Set<string>();
 
-  const ensure = (key: string): Record<string, MongoValue> => {
+  const ensure = (key: string): UpdateOpBucket => {
     let bucket = buckets[key];
     if (!bucket) {
@@ -136,8 +153,8 @@ export function foldUpdateOps(ops: ReadonlyArray<TypedUpdateOp>): Record<string,
         break;
       case '$unset':
-        ensure('$unset')[entry.path] = '' as unknown as MongoValue;
+        ensure('$unset')[entry.path] = '';
         break;
       case '$rename':
-        ensure('$rename')[entry.path] = entry.newName as unknown as MongoValue;
+        ensure('$rename')[entry.path] = entry.newName;
         break;
       case '$inc':
@@ -151,13 +168,13 @@ export function foldUpdateOps(ops: ReadonlyArray<TypedUpdateOp>): Record<string,
         break;
       case '$pullAll':
-        ensure('$pullAll')[entry.path] = entry.values as unknown as MongoValue;
+        ensure('$pullAll')[entry.path] = entry.values;
         break;
       case '$currentDate':
-        ensure('$currentDate')[entry.path] = true as unknown as MongoValue;
+        ensure('$currentDate')[entry.path] = true;
         break;
     }
   }
 
-  return buckets as unknown as Record<string, MongoValue>;
+  return buckets;
 }
 
@@ -179,7 +196,5 @@ export type UpdaterResult = ReadonlyArray<TypedUpdateOp> | ReadonlyArray<MongoUp
  * - Mixed → throw (also a type error at the call site via the union shape)
  */
-export function resolveUpdaterResult(
-  items: ReadonlyArray<UpdaterItem>,
-): Record<string, MongoValue> | ReadonlyArray<MongoUpdatePipelineStage> {
+export function resolveUpdaterResult(items: ReadonlyArray<UpdaterItem>): MongoUpdateSpec {
   if (items.length === 0) {
     throw new Error(
```
