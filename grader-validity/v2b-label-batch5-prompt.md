# V2b labels, batch 5: 40 'refactor' file changes

You are reviewing commits from open-source projects. For each item below, read the commit subject and the diff of one file, then decide:

**Is this a change that keeps the program's behaviour and aims at clearer or simpler code?**

- Answer **Y** if the change is a behaviour-preserving restructuring, renaming, simplification, deduplication or clean-up of this file.
- Answer **N** if it adds or removes a feature, fixes a bug, changes output, API or behaviour, or is mainly something else (dependency bump, formatting only, moving code to another file without improving it).
- Judge only from what you see. If the diff is cut, judge from the visible part.

Reply with a table only: `| item | Y/N | one-line reason |`, one row per item, all 40 rows. Use the item numbers as written.

## Item 161

Commit subject: Refactor `structuredLog` structure and layout (#51567)
File: `airflow-core/src/airflow/ui/src/components/renderStructuredLog.tsx` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/ui/src/components/renderStructuredLog.tsx b/airflow-core/src/airflow/ui/src/components/renderStructuredLog.tsx
index bbef27b9e1..6abae7a0a0 100644
--- a/airflow-core/src/airflow/ui/src/components/renderStructuredLog.tsx
+++ b/airflow-core/src/airflow/ui/src/components/renderStructuredLog.tsx
@@ -128,23 +128,4 @@ export const renderStructuredLog = ({
   }
 
-  elements.push(
-    <RouterLink
-      id={index.toString()}
-      key={`line_${index}`}
-      style={{
-        display: "inline-block",
-        marginRight: "10px",
-        paddingRight: "5px",
-        textAlign: "right",
-        userSelect: "none",
-        WebkitUserSelect: "none",
-        width: "3em",
-      }}
-      to={`${logLink}#${index}`}
-    >
-      {index}
-    </RouterLink>,
-  );
-
   if (Boolean(timestamp)) {
     elements.push("[", <Time datetime={timestamp} key={0} />, "] ");
@@ -180,12 +161,12 @@ export const renderStructuredLog = ({
 
       return (
-        <details key={error.exc_type} open={true} style={{ marginLeft: "20em" }}>
-          <summary data-testid={`summary-${error.exc_type}`}>
+        <chakra.details key={error.exc_type} ml="20em" open={true}>
+          <chakra.summary data-testid={`summary-${error.exc_type}`}>
             <chakra.span color="fg.info" cursor="pointer">
               {error.exc_type}: {error.exc_value}
             </chakra.span>
-          </summary>
+          </chakra.summary>
           {errorLines}
-        </details>
+        </chakra.details>
       );
     });
@@ -193,5 +174,5 @@ export const renderStructuredLog = ({
 
   elements.push(
-    <chakra.span className="event" key={2} style={{ whiteSpace: "pre-wrap" }}>
+    <chakra.span className="event" key={2} whiteSpace="pre-wrap">
       {addLinks(event)}
     </chakra.span>,
@@ -210,5 +191,5 @@ export const renderStructuredLog = ({
 
   elements.push(
-    <chakra.span className="event" key={3} style={{ whiteSpace: "pre-wrap" }}>
+    <chakra.span className="event" key={3} whiteSpace="pre-wrap">
       {details}
     </chakra.span>,
@@ -216,6 +197,25 @@ export const renderStructuredLog = ({
 
   return (
-    <chakra.div key={index} lineHeight={1.5}>
-      {elements}
+    <chakra.div display="flex" key={index} lineHeight={1.5}>
+      <RouterLink
+        id={index.toString()}
+        key={`line_${index}`}
+        style={{
+          display: "inline-block",
+          flexShrink: 0,
+          marginRight: "10px",
+          paddingRight: "5px",
+          textAlign: "right",
+          userSelect: "none",
+          WebkitUserSelect: "none",
+          width: "3em",
+        }}
+        to={`${logLink}#${index}`}
+      >
+        {index}
+      </RouterLink>
+      <chakra.span overflow="auto" whiteSpace="pre-wrap" width="100%">
+        {elements}
+      </chakra.span>
     </chakra.div>
   );
```

## Item 162

Commit subject: refactor[devtools]: update css for settings and support css variables in shadow dom scnenario (#33487)
File: `packages/react-devtools-shared/src/devtools/views/Settings/ProfilerSettings.js` (facebook/react)

```diff
diff --git a/packages/react-devtools-shared/src/devtools/views/Settings/ProfilerSettings.js b/packages/react-devtools-shared/src/devtools/views/Settings/ProfilerSettings.js
index 25bc08d7..604fe4cb 100644
--- a/packages/react-devtools-shared/src/devtools/views/Settings/ProfilerSettings.js
+++ b/packages/react-devtools-shared/src/devtools/views/Settings/ProfilerSettings.js
@@ -70,33 +70,35 @@ export default function ProfilerSettings(_: {}): React.Node {
 
   return (
-    <div className={styles.Settings}>
-      <div className={styles.Setting}>
-        <label>
+    <div className={styles.SettingList}>
+      <div className={styles.SettingWrapper}>
+        <label className={styles.SettingRow}>
           <input
             type="checkbox"
             checked={recordChangeDescriptions}
             onChange={updateRecordChangeDescriptions}
-          />{' '}
-          Record why each component rendered while profiling.
+            className={styles.SettingRowCheckbox}
+          />
+          Record why each component rendered while profiling
         </label>
       </div>
 
-      <div className={styles.Setting}>
-        <label>
+      <div className={styles.SettingWrapper}>
+        <label className={styles.SettingRow}>
           <input
             checked={isCommitFilterEnabled}
             onChange={updateIsCommitFilterEnabled}
             type="checkbox"
-          />{' '}
+            className={styles.SettingRowCheckbox}
+          />
           Hide commits below
-        </label>{' '}
-        <input
-          className={styles.Input}
-          onChange={updateMinCommitDuration}
-          ref={minCommitDurationInputRef}
-          type="number"
-          value={minCommitDuration}
-        />{' '}
-        (ms)
+          <input
+            className={styles.Input}
+            onChange={updateMinCommitDuration}
+            ref={minCommitDurationInputRef}
+            type="number"
+            value={minCommitDuration}
+          />
+          &nbsp;(ms)
+        </label>
       </div>
     </div>
```

## Item 163

Commit subject: refactor(cli): drop draft handling from migration commands; rehash on apply
File: `packages/1-framework/3-tooling/cli/src/commands/migration-plan.ts` (prisma/prisma)

```diff
diff --git a/packages/1-framework/3-tooling/cli/src/commands/migration-plan.ts b/packages/1-framework/3-tooling/cli/src/commands/migration-plan.ts
index 4fe6c7aa4c..b3fd9789ff 100644
--- a/packages/1-framework/3-tooling/cli/src/commands/migration-plan.ts
+++ b/packages/1-framework/3-tooling/cli/src/commands/migration-plan.ts
@@ -2,5 +2,9 @@ import { readFile } from 'node:fs/promises';
 import type { Contract } from '@prisma-next/contract/types';
 import { getEmittedArtifactPaths } from '@prisma-next/emitter';
-import { createControlStack } from '@prisma-next/framework-components/control';
+import {
+  createControlStack,
+  type MigrationPlanOperation,
+} from '@prisma-next/framework-components/control';
+import { computeMigrationId } from '@prisma-next/migration-tools/attestation';
 import { EMPTY_CONTRACT_HASH } from '@prisma-next/migration-tools/constants';
 import { findLatestMigration } from '@prisma-next/migration-tools/dag';
@@ -174,16 +178,5 @@ async function executeMigrationPlanCommand(
 
   try {
-    const { attested: bundles, drafts, graph } = await loadAllBundles(migrationsDir);
-
-    // Check if a draft migration already targets this contract
-    const existingDraft = drafts.find((d) => d.manifest.to === toStorageHash);
-    if (existingDraft) {
-      return notOk(
-        errorRuntime('A draft migration to this contract already exists', {
-          why: `Draft migration at "${existingDraft.dirName}" already targets ${toStorageHash}`,
-          fix: `Run 'node ${migrationsRelative}/${existingDraft.dirName}/migration.ts' to self-emit and attest it, or delete it and re-plan.`,
-        }),
-      );
-    }
+    const { bundles, graph } = await loadAllBundles(migrationsDir);
 
     if (options.from) {
@@ -259,8 +252,7 @@ async function executeMigrationPlanCommand(
   const packageDir = join(migrationsDir, dirName);
 
-  const manifest: MigrationManifest = {
+  const baseManifest: Omit<MigrationManifest, 'migrationId'> = {
     from: fromHash,
     to: toStorageHash,
-    migrationId: null,
     kind: 'regular',
     fromContract,
@@ -276,6 +268,4 @@ async function executeMigrationPlanCommand(
 
   try {
-    let hasPlaceholders = false;
-
     const stack = createControlStack(config);
     const familyInstance = config.family.create(stack);
@@ -297,10 +287,15 @@ async function executeMigrationPlanCommand(
       );
     }
+
     // Accessing .operations triggers toOp() on each call. If any call
     // is a DataTransformCall with an unfilled placeholder stub, toOp()
-    // throws PN-MIG-2001. That means there ARE operations — they just
-    // need the user to fill in the placeholder before emit can succeed.
+    // throws PN-MIG-2001. We catch that here so the migration can still
+    // be scaffolded with `ops: []`; the user fills the placeholder, then
+    // re-runs `node migration.ts` to attest with the real ops.
+    let plannedOps: readonly MigrationPlanOperation[] = [];
+    let hasPlaceholders = false;
     try {
-      if (plannerResult.plan.operations.length === 0) {
+      plannedOps = plannerResult.plan.operations;
+      if (plannedOps.length === 0) {
         return notOk(
           errorMigrationPlanningFailed({
@@ -323,7 +318,19 @@ async function executeMigrationPlanCommand(
       }
     }
+
     const migrationTsContent = plannerResult.plan.renderTypeScript();
 
-    await writeMigrationPackage(packageDir, manifest, []);
+    // Always-attest: compute migrationId over (manifest, ops). When
+    // placeholders blocked lowering, ops is `[]` and the id hashes over
+    // the empty list — re-emitting after the user fills the placeholder
+    // produces a different id (over the real ops). This is intentional;
+    // there is no on-disk "draft" state.
+    const opsForWrite = hasPlaceholders ? [] : plannedOps;
+    const manifest: MigrationManifest = {
+      ...baseManifest,
+      migrationId: computeMigrationId(baseManifest, opsForWrite),
+    };
+
+    await writeMigrationPackage(packageDir, manifest, opsForWrite);
     const destinationArtifacts = getEmittedArtifactPaths(contractPathAbsolute);
     await copyFilesWithRename(packageDir, [
@@ -358,12 +365,5 @@ async function executeMigrationPlanCommand(
     }
 
-    // The planner's operations list is the source of truth for the CLI
-    // display. Users attest the migration (`ops.json` + `migrationId`)
-    // by running `node migration.ts` from the package directory; that
-    // self-emit path also surfaces any `errorUnfilledPlaceholder`
-    // (PN-MIG-2001) when a hand-authored slot is still empty.
-    const operations = plannerResult.plan.operations;
-
-    const sql = extractSqlDdl(operations);
+    const sql = extractSqlDdl(plannedOps);
     const result: MigrationPlanResult = {
       ok: true,
@@ -372,5 +372,5 @@ async function executeMigrationPlanCommand(
       to: toStorageHash,
       dir: relative(process.cwd(), packageDir),
-      operations: operations.map((op) => ({
+      operations: plannedOps.map((op) => ({
         id: op.id,
         label: op.label,
@@ -378,5 +378,5 @@ async function executeMigrationPlanCommand(
       })),
       sql,
-      summary: `Planned ${operations.length} operation(s)`,
+      summary: `Planned ${plannedOps.length} operation(s)`,
       timings: { total: Date.now() - startTime },
     };
```

## Item 164

Commit subject: refactor: extract no unmodified loop condition (#20679)
File: `lib/rules/no-unmodified-loop-condition.js` (eslint/eslint)

```diff
diff --git a/lib/rules/no-unmodified-loop-condition.js b/lib/rules/no-unmodified-loop-condition.js
index c7a27c8..a159889 100644
--- a/lib/rules/no-unmodified-loop-condition.js
+++ b/lib/rules/no-unmodified-loop-condition.js
@@ -129,4 +129,33 @@ function getEncloseFunctionDeclaration(reference) {
 }
 
+/**
+ * Checks whether a given modifier is in a loop.
+ *
+ * Besides checking for the condition being in the loop, this also checks
+ * whether the function that this modifier is belonging to is called
+ * in the loop.
+ * @param {LoopConditionInfo} condition The condition to check.
+ * @param {Reference} modifier The modifier to check.
+ * @returns {boolean} `true` if the modifier is in a loop.
+ */
+function hasModifierInLoop(condition, modifier) {
+	if (condition.isInLoop(modifier)) {
+		return true;
+	}
+
+	const funcNode = getEncloseFunctionDeclaration(modifier);
+
+	if (!funcNode) {
+		return false;
+	}
+
+	const funcVar = astUtils.getVariableByName(
+		modifier.from.upper,
+		funcNode.id.name,
+	);
+
+	return Boolean(funcVar && funcVar.references.some(condition.isInLoop));
+}
+
 /**
  * Updates the "modified" flags of given loop conditions with given modifiers.
@@ -141,24 +170,6 @@ function updateModifiedFlag(conditions, modifiers) {
 		for (let j = 0; !condition.modified && j < modifiers.length; ++j) {
 			const modifier = modifiers[j];
-			let funcNode, funcVar;
 
-			/*
-			 * Besides checking for the condition being in the loop, we want to
-			 * check the function that this modifier is belonging to is called
-			 * in the loop.
-			 * FIXME: This should probably be extracted to a function.
-			 */
-			const inLoop =
-				condition.isInLoop(modifier) ||
-				Boolean(
-					(funcNode = getEncloseFunctionDeclaration(modifier)) &&
-					(funcVar = astUtils.getVariableByName(
-						modifier.from.upper,
-						funcNode.id.name,
-					)) &&
-					funcVar.references.some(condition.isInLoop),
-				);
-
-			condition.modified = inLoop;
+			condition.modified = hasModifierInLoop(condition, modifier);
 		}
 	}
```

## Item 165

Commit subject: refactor(sql-builder): parameterize Functions<QC, RS> for rawSql type narrowing
File: `packages/2-sql/4-lanes/sql-builder/src/types/grouped-query.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/4-lanes/sql-builder/src/types/grouped-query.ts b/packages/2-sql/4-lanes/sql-builder/src/types/grouped-query.ts
index 1fb0320be5..f46cfe28fd 100644
--- a/packages/2-sql/4-lanes/sql-builder/src/types/grouped-query.ts
+++ b/packages/2-sql/4-lanes/sql-builder/src/types/grouped-query.ts
@@ -12,4 +12,5 @@ import type {
   OrderByOptions,
   OrderByScope,
+  RawSqlTag,
 } from '../expression';
 import type { GatedMethod, QueryContext, Scope, ScopeField, Subquery } from '../scope';
@@ -20,4 +21,5 @@ export interface GroupedQuery<
   AvailableScope extends Scope,
   RowType extends Record<string, ScopeField>,
+  RS extends RawSqlTag | undefined = undefined,
 > extends Subquery<RowType>,
     WithPagination<QC>,
@@ -35,36 +37,36 @@ export interface GroupedQuery<
   annotate<As extends readonly AnnotationValue<unknown, OperationKind>[]>(
     ...annotations: As & ValidAnnotations<'read', As>
-  ): GroupedQuery<QC, AvailableScope, RowType>;
+  ): GroupedQuery<QC, AvailableScope, RowType, RS>;
 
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
 
   having(
     expr: (
       fields: FieldProxy<OrderByScope<AvailableScope, RowType>>,
-      fns: AggregateFunctions<QC>,
+      fns: AggregateFunctions<QC, RS>,
     ) => Expression<BooleanCodecType>,
-  ): GroupedQuery<QC, AvailableScope, RowType>;
+  ): GroupedQuery<QC, AvailableScope, RowType, RS>;
 
   orderBy(
     field: (keyof RowType | keyof AvailableScope['topLevel']) & string,
     options?: OrderByOptions,
-  ): GroupedQuery<QC, AvailableScope, RowType>;
+  ): GroupedQuery<QC, AvailableScope, RowType, RS>;
 
   orderBy(
     expr: (
       fields: FieldProxy<OrderByScope<AvailableScope, RowType>>,
-      fns: AggregateFunctions<QC>,
+      fns: AggregateFunctions<QC, RS>,
     ) => Expression<ScopeField>,
     options?: OrderByOptions,
-  ): GroupedQuery<QC, AvailableScope, RowType>;
+  ): GroupedQuery<QC, AvailableScope, RowType, RS>;
 
   distinctOn: GatedMethod<
@@ -74,11 +76,11 @@ export interface GroupedQuery<
       (
         ...fields: ((keyof RowType | keyof AvailableScope['topLevel']) & string)[]
-      ): GroupedQuery<QC, AvailableScope, RowType>;
+      ): GroupedQuery<QC, AvailableScope, RowType, RS>;
       (
         expr: (
           fields: FieldProxy<OrderByScope<AvailableScope, RowType>>,
-          fns: Functions<QC>,
+          fns: Functions<QC, RS>,
         ) => Expression<ScopeField>,
-      ): GroupedQuery<QC, AvailableScope, RowType>;
+      ): GroupedQuery<QC, AvailableScope, RowType, RS>;
     }
   >;
```

## Item 166

Commit subject: refactor(target-{postgres,sqlite}): emit facade migration specifier
File: `packages/3-targets/3-targets/postgres/src/exports/migration.ts` (prisma/prisma)

```diff
diff --git a/packages/3-targets/3-targets/postgres/src/exports/migration.ts b/packages/3-targets/3-targets/postgres/src/exports/migration.ts
index 9207330548..4d831c602a 100644
--- a/packages/3-targets/3-targets/postgres/src/exports/migration.ts
+++ b/packages/3-targets/3-targets/postgres/src/exports/migration.ts
@@ -1,10 +1,10 @@
 // Re-exported so a Postgres `migration.ts` only needs the single
-// `@prisma-next/target-postgres/migration` import for its base class
-// and the CLI entrypoint, mirroring how `placeholder` is surfaced
-// here. The renderer emits the entrypoint call as
+// `@prisma-next/postgres/migration` import for its base class and the
+// CLI entrypoint, mirroring how `placeholder` is surfaced here. The
+// renderer emits the entrypoint call as
 // `MigrationCLI.run(import.meta.url, M)`.
 export { MigrationCLI } from '@prisma-next/cli/migration-cli';
 // Re-exported so user-edited migration.ts files only need to depend on
-// `@prisma-next/target-postgres/migration` to fill in planner-emitted
+// `@prisma-next/postgres/migration` to fill in planner-emitted
 // `placeholder("…")` slots, instead of pulling in `@prisma-next/errors`
 // directly. The planner emits an import from this same module.
```

## Item 167

Commit subject: refactor: make stage advancing logic more generic (#94349)
File: `packages/next/src/server/app-render/staged-rendering.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/server/app-render/staged-rendering.ts b/packages/next/src/server/app-render/staged-rendering.ts
index 836212cc2e..8e767f4d33 100644
--- a/packages/next/src/server/app-render/staged-rendering.ts
+++ b/packages/next/src/server/app-render/staged-rendering.ts
@@ -4,17 +4,37 @@ import { createPromiseWithResolvers } from '../../shared/lib/promise-with-resolv
 export enum RenderStage {
   Before = 1,
+  //
   EarlyStatic = 2,
   Static = 3,
+  //
   EarlyRuntime = 4,
   Runtime = 5,
+  //
   Dynamic = 6,
   Abandoned = 7,
 }
 
-export type AdvanceableRenderStage =
-  | RenderStage.Static
-  | RenderStage.EarlyRuntime
-  | RenderStage.Runtime
-  | RenderStage.Dynamic
+export type AdvanceableRenderStage = Exclude<
+  RenderStage,
+  RenderStage.Before | RenderStage.Abandoned
+>
+
+export const RENDER_STAGE_ADVANCE_ORDER: AdvanceableRenderStage[] = [
+  RenderStage.EarlyStatic,
+  RenderStage.Static,
+  //
+  RenderStage.EarlyRuntime,
+  RenderStage.Runtime,
+  //
+  RenderStage.Dynamic,
+]
+
+export function getNextStage(
+  stage: Exclude<AdvanceableRenderStage, RenderStage.Dynamic>
+) {
+  return RENDER_STAGE_ADVANCE_ORDER[
+    RENDER_STAGE_ADVANCE_ORDER.indexOf(stage) + 1
+  ]
+}
 
 export class StagedRenderingController {
@@ -26,16 +46,14 @@ export class StagedRenderingController {
 
   syncInterruptReason: Error | null = null
-  staticStageEndTime: number = Infinity
-  runtimeStageEndTime: number = Infinity
-
-  private staticStageListeners: Array<() => void> = []
-  private earlyRuntimeStageListeners: Array<() => void> = []
-  private runtimeStageListeners: Array<() => void> = []
-  private dynamicStageListeners: Array<() => void> = []
 
-  private staticStagePromise = createPromiseWithResolvers<void>()
-  private earlyRuntimeStagePromise = createPromiseWithResolvers<void>()
-  private runtimeStagePromise = createPromiseWithResolvers<void>()
-  private dynamicStagePromise = createPromiseWithResolvers<void>()
+  triggers: Record<AdvanceableRenderStage, StageTrigger> = {
+    [RenderStage.EarlyStatic]: createStageTrigger(),
+    [RenderStage.Static]: createStageTrigger(),
+    //
+    [RenderStage.EarlyRuntime]: createStageTrigger(),
+    [RenderStage.Runtime]: createStageTrigger(),
+    //
+    [RenderStage.Dynamic]: createStageTrigger(),
+  }
 
   constructor({
@@ -57,16 +75,9 @@ export class StagedRenderingController {
         () => {
           // Reject all stage promises that haven't already been resolved.
-          // If a promise was already resolved via advanceStage, the reject
-          // is a no-op. The ignoreReject handler suppresses unhandled
-          // rejection warnings for promises that no one is awaiting.
+          // `cancelStageTrigger` is a noop if the trigger already resolved.
           const { reason } = abortSignal
-          this.staticStagePromise.promise.catch(ignoreReject)
-          this.staticStagePromise.reject(reason)
-          this.earlyRuntimeStagePromise.promise.catch(ignoreReject)
-          this.earlyRuntimeStagePromise.reject(reason)
-          this.runtimeStagePromise.promise.catch(ignoreReject)
-          this.runtimeStagePromise.reject(reason)
-          this.dynamicStagePromise.promise.catch(ignoreReject)
-          this.dynamicStagePromise.reject(reason)
+          for (const trigger of Object.values(this.triggers)) {
+            cancelStageTrigger(trigger, reason)
+          }
         },
         { once: true }
@@ -86,18 +97,5 @@ export class StagedRenderingController {
 
   onStage(stage: AdvanceableRenderStage, callback: () => void) {
-    if (this.currentStage >= stage) {
-      callback()
-    } else if (stage === RenderStage.Static) {
-      this.staticStageListeners.push(callback)
-    } else if (stage === RenderStage.EarlyRuntime) {
-      this.earlyRuntimeStageListeners.push(callback)
-    } else if (stage === RenderStage.Runtime) {
-      this.runtimeStageListeners.push(callback)
-    } else if (stage === RenderStage.Dynamic) {
-      this.dynamicStageListeners.push(callback)
-    } else {
-      // This should never happen
-      throw new InvariantError(`Invalid render stage: ${stage}`)
-    }
+    addSyncTriggerListener(this.triggers[stage], callback)
   }
 
@@ -126,4 +124,5 @@ export class StagedRenderingController {
         return false
       default:
+        this.currentStage satisfies never
         return false
     }
@@ -171,10 +170,16 @@ export class StagedRenderingController {
       }
       case RenderStage.Runtime: {
-        // canSyncInterrupt returns false for Runtime, so we should
+        // `shouldTrackSyncInterrupt` returns false for Runtime, so we should
         // never get here. Defensive no-op.
-        return
+        break
+      }
+      case RenderStage.Dynamic: {
+        // `shouldTrackSyncInterrupt` returns false for Dynamic, so we should
+        // never get here. Defensive no-op.
+        break
+      }
+      default: {
+        this.currentStage satisfies never
       }
-      case RenderStage.Dynamic:
-      default:
     }
   }
@@ -185,9 +190,15 @@ export class StagedRenderingController {
 
   getStaticStageEndTime() {
-    return this.staticStageEndTime
+    // The Static stage ends when the stage after it began.
+    return (
+      this.triggers[getNextStage(RenderStage.Static)].triggeredAt ?? Infinity
+    )
   }
 
   getRuntimeStageEndTime() {
-    return this.runtimeStageEndTime
+    // The Runtime stage ended when the stage after it began.
+    return (
+      this.triggers[getNextStage(RenderStage.Runtime)].triggeredAt ?? Infinity
+    )
   }
 
@@ -202,26 +213,32 @@ export class StagedRenderingController {
(diff cut at 160 lines)
```

## Item 168

Commit subject: [dev-overlay] refactor to group the middleware response utils (#76199)
File: `packages/next/src/client/components/react-dev-overlay/server/get-next-error-feedback-middleware.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/client/components/react-dev-overlay/server/get-next-error-feedback-middleware.ts b/packages/next/src/client/components/react-dev-overlay/server/get-next-error-feedback-middleware.ts
index 109416a72f..89db34a4b6 100644
--- a/packages/next/src/client/components/react-dev-overlay/server/get-next-error-feedback-middleware.ts
+++ b/packages/next/src/client/components/react-dev-overlay/server/get-next-error-feedback-middleware.ts
@@ -1,5 +1,4 @@
 import { eventErrorFeedback } from '../../../../telemetry/events/error-feedback'
-import { badRequest, internalServerError, noContent } from './shared'
-
+import { middlewareResponse } from './middleware-response'
 import type { ServerResponse, IncomingMessage } from 'http'
 import type { Telemetry } from '../../../../telemetry/storage'
@@ -23,5 +22,5 @@ export function getNextErrorFeedbackMiddleware(telemetry: Telemetry) {
 
       if (!errorCode || !wasHelpful) {
-        return badRequest(res)
+        return middlewareResponse.badRequest(res)
       }
 
@@ -33,7 +32,7 @@ export function getNextErrorFeedbackMiddleware(telemetry: Telemetry) {
       )
 
-      return noContent(res)
+      return middlewareResponse.noContent(res)
     } catch (error) {
-      return internalServerError(res)
+      return middlewareResponse.internalServerError(res)
     }
   }
```

## Item 169

Commit subject: Simplify _version_from_dag_run (#63362)
File: `airflow-core/src/airflow/models/dagbag.py` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/models/dagbag.py b/airflow-core/src/airflow/models/dagbag.py
index 3d20c323e0..e04f77d06d 100644
--- a/airflow-core/src/airflow/models/dagbag.py
+++ b/airflow-core/src/airflow/models/dagbag.py
@@ -22,7 +22,6 @@ from typing import TYPE_CHECKING, Any
 from uuid import UUID
 
-from sqlalchemy import String, inspect, select
+from sqlalchemy import String, select
 from sqlalchemy.orm import Mapped, joinedload, mapped_column
-from sqlalchemy.orm.attributes import NO_VALUE
 
 from airflow.models.base import Base, StringID
@@ -67,21 +66,14 @@ class DBDagBag:
 
     @staticmethod
-    def _version_from_dag_run(dag_run: DagRun, *, session: Session) -> DagVersion | None:
+    def _version_from_dag_run(dag_run: DagRun, *, session: Session) -> UUID | None:
         if not dag_run.bundle_version:
             if dag_version := DagVersion.get_latest_version(dag_id=dag_run.dag_id, session=session):
-                return dag_version
+                return dag_version.id
 
-        # Check if created_dag_version relationship is already loaded to avoid DetachedInstanceError
-        info: Any = inspect(dag_run)
-        if info.attrs.created_dag_version.loaded_value is not NO_VALUE:
-            # Relationship is already loaded, safe to access
-            return dag_run.created_dag_version
-
-        # Relationship not loaded, fetch it explicitly from current session
-        return session.get(DagVersion, dag_run.created_dag_version_id)
+        return dag_run.created_dag_version_id
 
     def get_dag_for_run(self, dag_run: DagRun, session: Session) -> SerializedDAG | None:
-        if version := self._version_from_dag_run(dag_run=dag_run, session=session):
-            return self._get_dag(version_id=version.id, session=session)
+        if version_id := self._version_from_dag_run(dag_run=dag_run, session=session):
+            return self._get_dag(version_id=version_id, session=session)
         return None
```

## Item 170

Commit subject: refactor(types): tighten TypeMaps phantom and remove demo contract cast
File: `packages/2-sql/1-core/contract/src/types.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/1-core/contract/src/types.ts b/packages/2-sql/1-core/contract/src/types.ts
index 915a844495..5c466ec424 100644
--- a/packages/2-sql/1-core/contract/src/types.ts
+++ b/packages/2-sql/1-core/contract/src/types.ts
@@ -174,8 +174,9 @@ export type OperationTypesOf<T> = T extends { readonly operationTypes: infer O }
   : Record<string, never>;
 
-export type TypeMapsPhantomKey = '__@prisma-next/sql-contract/typeMaps@__';
+declare const TYPE_MAPS: unique symbol;
+export type TypeMapsPhantomKey = typeof TYPE_MAPS;
 
 export type ContractWithTypeMaps<TContract, TTypeMaps> = TContract & {
-  readonly '__@prisma-next/sql-contract/typeMaps@__'?: TTypeMaps;
+  readonly [TYPE_MAPS]?: TTypeMaps;
 };
 
@@ -205,5 +206,5 @@ export type SqlContract<
  */
 export type ExtractTypeMapsFromContract<T> = T extends {
-  readonly '__@prisma-next/sql-contract/typeMaps@__'?: infer TM;
+  readonly [K in TypeMapsPhantomKey]?: infer TM;
 }
   ? TM
@@ -217,17 +218,20 @@ export type ExtractTypeMapsFromContract<T> = T extends {
     : never;
 
-export type ExtractCodecTypes<T> = T extends {
-  readonly '__@prisma-next/sql-contract/typeMaps@__'?: infer TM;
-}
-  ? CodecTypesOf<TM>
-  : T extends { readonly [K in SqlCodecTypesKey]: infer C }
-    ? C
-    : Record<string, never>;
+export type ResolvedTypeMaps<TContract, TTypeMaps = ExtractTypeMapsFromContract<TContract>> = [
+  TTypeMaps,
+] extends [never]
+  ? ExtractTypeMapsFromContract<TContract>
+  : TTypeMaps;
 
-export type ExtractOperationTypes<T> = T extends {
-  readonly '__@prisma-next/sql-contract/typeMaps@__'?: infer TM;
-}
-  ? OperationTypesOf<TM>
-  : T extends { readonly [K in SqlOperationTypesKey]: infer O }
-    ? O
-    : Record<string, never>;
+export type ResolvedCodecTypes<
+  TContract,
+  TTypeMaps = ExtractTypeMapsFromContract<TContract>,
+> = CodecTypesOf<ResolvedTypeMaps<TContract, TTypeMaps>>;
+
+export type ResolvedOperationTypes<
+  TContract,
+  TTypeMaps = ExtractTypeMapsFromContract<TContract>,
+> = OperationTypesOf<ResolvedTypeMaps<TContract, TTypeMaps>>;
+
+export type ExtractCodecTypes<T> = ResolvedCodecTypes<T, never>;
+export type ExtractOperationTypes<T> = ResolvedOperationTypes<T, never>;
```

## Item 171

Commit subject: refactor(retail-store): replace objectIdEq and db.raw with ORM ergonomics
File: `examples/retail-store/src/data/carts.ts` (prisma/prisma)

```diff
diff --git a/examples/retail-store/src/data/carts.ts b/examples/retail-store/src/data/carts.ts
index 120bac1cf3..4cdc5ac92d 100644
--- a/examples/retail-store/src/data/carts.ts
+++ b/examples/retail-store/src/data/carts.ts
@@ -1,12 +1,10 @@
 import type { Db } from '../db';
-import { executeRaw } from './execute-raw';
-import { objectIdEq, rawObjectIdFilter } from './object-id-filter';
 
 export function getCartByUserId(db: Db, userId: string) {
-  return db.orm.carts.where(objectIdEq('userId', userId)).first();
+  return db.orm.carts.where({ userId }).first();
 }
 
 export function getCartWithUser(db: Db, userId: string) {
-  return db.orm.carts.include('user').where(objectIdEq('userId', userId)).first();
+  return db.orm.carts.include('user').where({ userId }).first();
 }
 
@@ -23,5 +21,5 @@ export function upsertCart(
   }>,
 ) {
-  return db.orm.carts.where(objectIdEq('userId', userId)).upsert({
+  return db.orm.carts.where({ userId }).upsert({
     create: { userId, items: [...items] },
     update: { items: [...items] },
@@ -30,8 +28,8 @@ export function upsertCart(
 
 export function clearCart(db: Db, userId: string) {
-  return db.orm.carts.where(objectIdEq('userId', userId)).update({ items: [] });
+  return db.orm.carts.where({ userId }).update({ items: [] });
 }
 
-export async function addToCart(
+export function addToCart(
   db: Db,
   userId: string,
@@ -45,20 +43,11 @@ export async function addToCart(
   },
 ) {
-  const plan = db.raw
-    .collection('carts')
-    .findOneAndUpdate(
-      rawObjectIdFilter('userId', userId),
-      { $push: { items: item }, $setOnInsert: rawObjectIdFilter('userId', userId) },
-      { upsert: true },
-    )
-    .build();
-  await executeRaw(db, plan);
+  return db.orm.carts.where({ userId }).upsert({
+    create: { userId, items: [item] },
+    update: (u) => [u.items.push(item)],
+  });
 }
 
-export async function removeFromCart(db: Db, userId: string, productId: string) {
-  const plan = db.raw
-    .collection('carts')
-    .updateOne(rawObjectIdFilter('userId', userId), { $pull: { items: { productId } } })
-    .build();
-  await executeRaw(db, plan);
+export function removeFromCart(db: Db, userId: string, productId: string) {
+  return db.orm.carts.where({ userId }).update((u) => [u.items.pull({ productId })]);
 }
```

## Item 172

Commit subject: refactor(query-core): improve replaceEqualDeep performance (#9604)
File: `packages/query-core/src/utils.ts` (TanStack/query)

```diff
diff --git a/packages/query-core/src/utils.ts b/packages/query-core/src/utils.ts
index f4bde86c8..fc3a47a21 100644
--- a/packages/query-core/src/utils.ts
+++ b/packages/query-core/src/utils.ts
@@ -246,4 +246,6 @@ export function partialMatchKey(a: any, b: any): boolean {
 }
 
+const hasOwn = Object.prototype.hasOwnProperty
+
 /**
  * This function returns `a` if `b` is deeply equal.
@@ -259,35 +261,41 @@ export function replaceEqualDeep(a: any, b: any): any {
   const array = isPlainArray(a) && isPlainArray(b)
 
-  if (array || (isPlainObject(a) && isPlainObject(b))) {
-    const aItems = array ? a : Object.keys(a)
-    const aSize = aItems.length
-    const bItems = array ? b : Object.keys(b)
-    const bSize = bItems.length
-    const copy: any = array ? [] : {}
-    const aItemsSet = new Set(aItems)
-
-    let equalItems = 0
-
-    for (let i = 0; i < bSize; i++) {
-      const key = array ? i : bItems[i]
-      if (
-        ((!array && aItemsSet.has(key)) || array) &&
-        a[key] === undefined &&
-        b[key] === undefined
-      ) {
-        copy[key] = undefined
-        equalItems++
-      } else {
-        copy[key] = replaceEqualDeep(a[key], b[key])
-        if (copy[key] === a[key] && a[key] !== undefined) {
-          equalItems++
-        }
-      }
+  if (!array && !(isPlainObject(a) && isPlainObject(b))) return b
+
+  const aItems = array ? a : Object.keys(a)
+  const aSize = aItems.length
+  const bItems = array ? b : Object.keys(b)
+  const bSize = bItems.length
+  const copy: any = array ? new Array(bSize) : {}
+
+  let equalItems = 0
+
+  for (let i = 0; i < bSize; i++) {
+    const key: any = array ? i : bItems[i]
+    const aItem = a[key]
+    const bItem = b[key]
+
+    if (aItem === bItem) {
+      copy[key] = aItem
+      if (array ? i < aSize : hasOwn.call(a, key)) equalItems++
+      continue
+    }
+
+    if (
+      aItem === null ||
+      bItem === null ||
+      typeof aItem !== 'object' ||
+      typeof bItem !== 'object'
+    ) {
+      copy[key] = bItem
+      continue
     }
 
-    return aSize === bSize && equalItems === aSize ? a : copy
+    const v = replaceEqualDeep(aItem, bItem)
+    copy[key] = v
+    if (v === aItem) equalItems++
   }
 
-  return b
+  return aSize === bSize && equalItems === aSize ? a : copy
 }
 
@@ -312,11 +320,10 @@ export function shallowEqualObjects<T extends Record<string, any>>(
 }
 
-export function isPlainArray(value: unknown) {
+export function isPlainArray(value: unknown): value is Array<unknown> {
   return Array.isArray(value) && value.length === Object.keys(value).length
 }
 
 // Copied from: https://github.com/jonschlinkert/is-plain-object
-// eslint-disable-next-line @typescript-eslint/no-wrapper-object-types
-export function isPlainObject(o: any): o is Object {
+export function isPlainObject(o: any): o is Record<PropertyKey, unknown> {
   if (!hasObjectPrototype(o)) {
     return false
```

## Item 173

Commit subject: refactor astro sessions to use cf kv binding (#14066)
File: `packages/integrations/cloudflare/src/index.ts` (withastro/astro)

```diff
diff --git a/packages/integrations/cloudflare/src/index.ts b/packages/integrations/cloudflare/src/index.ts
index 2d706e7b3..68f7d7e55 100644
--- a/packages/integrations/cloudflare/src/index.ts
+++ b/packages/integrations/cloudflare/src/index.ts
@@ -3,5 +3,5 @@ import { appendFile, stat } from 'node:fs/promises';
 import { createRequire } from 'node:module';
 import { createInterface } from 'node:readline/promises';
-import { fileURLToPath, pathToFileURL } from 'node:url';
+import { pathToFileURL } from 'node:url';
 import {
 	appendForwardSlash,
@@ -150,4 +150,6 @@ export default function createIntegration(args?: Options): AstroIntegration {
 	let _routes: IntegrationResolvedRoute[];
 
+	const SESSION_KV_BINDING_NAME = args?.sessionKVBindingName ?? 'SESSION';
+
 	return {
 		name: '@astrojs/cloudflare',
@@ -160,40 +162,24 @@ export default function createIntegration(args?: Options): AstroIntegration {
 				addWatchFile,
 				addMiddleware,
-				createCodegenDir,
 			}) => {
 				let session = config.session;
 
-				const isBuild = command === 'build';
 
 				if (!session?.driver) {
-					const sessionDir = isBuild ? undefined : createCodegenDir();
-					const bindingName = args?.sessionKVBindingName ?? 'SESSION';
-
-					if (isBuild) {
-						logger.info(
-							`Enabling sessions with Cloudflare KV for production with the "${bindingName}" KV binding.`,
-						);
-						logger.info(
-							`If you see the error "Invalid binding \`${bindingName}\`" in your build output, you need to add the binding to your wrangler config file.`,
-						);
-					}
+					logger.info(
+						`Enabling sessions with Cloudflare KV with the "${SESSION_KV_BINDING_NAME}" KV binding.`,
+					);
+					logger.info(
+						`If you see the error "Invalid binding \`${SESSION_KV_BINDING_NAME}\`" in your build output, you need to add the binding to your wrangler config file.`,
+					);
 
-					session = isBuild
-						? {
-								...session,
-								driver: 'cloudflare-kv-binding',
-								options: {
-									binding: bindingName,
-									...session?.options,
-								},
-							}
-						: {
-								...session,
-								driver: 'fs-lite',
-								options: {
-									base: fileURLToPath(new URL('sessions', sessionDir)),
-									...session?.options,
-								},
-							};
+					session = {
+						...session,
+						driver: 'cloudflare-kv-binding',
+						options: {
+							binding: SESSION_KV_BINDING_NAME,
+							...session?.options,
+						},
+					};
 				}
 
@@ -298,4 +284,7 @@ export default function createIntegration(args?: Options): AstroIntegration {
 					setProcessEnv(_config, platformProxy.env);
 
+					globalThis.__env__ ??= {};
+					globalThis.__env__[SESSION_KV_BINDING_NAME] = platformProxy.env[SESSION_KV_BINDING_NAME];
+
 					const clientLocalsSymbol = Symbol.for('astro.locals');
 
@@ -363,7 +352,5 @@ export default function createIntegration(args?: Options): AstroIntegration {
 						'process.env': 'process.env',
 						// Allows the request handler to know what the binding name is
-						'globalThis.__ASTRO_SESSION_BINDING_NAME': JSON.stringify(
-							args?.sessionKVBindingName ?? 'SESSION',
-						),
+						'globalThis.__ASTRO_SESSION_BINDING_NAME': JSON.stringify(SESSION_KV_BINDING_NAME),
 						...vite.define,
 					};
```

## Item 174

Commit subject: [mcp] Refactor (#33085)
File: `compiler/packages/react-mcp-server/src/index.ts` (facebook/react)

```diff
diff --git a/compiler/packages/react-mcp-server/src/index.ts b/compiler/packages/react-mcp-server/src/index.ts
index 7cb943ae..e250770c 100644
--- a/compiler/packages/react-mcp-server/src/index.ts
+++ b/compiler/packages/react-mcp-server/src/index.ts
@@ -276,4 +276,81 @@ server.tool(
 );
 
+server.tool(
+  'review-react-runtime',
+  `Run this tool every time you propose a performance related change to verify if your suggestion actually improves performance.
+  <requirements>
+  This tool has some requirements on the code input:
+  - The react code that is passed into this tool MUST contain an App functional component without arrow function.
+  - DO NOT export anything since we can't parse export syntax with this tool.
+  - Only import React from 'react' and use all hooks and imports using the React. prefix like React.useState and React.useEffect
+  </requirements>
+
+  <goals>
+  - LCP - loading speed: good ≤ 2.5 s, needs-improvement 2.5-4 s, poor > 4 s
+  - INP - input responsiveness: good ≤ 200 ms, needs-improvement 200-500 ms, poor > 500 ms
+  - CLS - visual stability: good ≤ 0.10, needs-improvement 0.10-0.25, poor > 0.25
+  - (Optional: FCP ≤ 1.8 s, TTFB ≤ 0.8 s)
+  </goals>
+
+  <evaluation>
+  Classify each metric with the thresholds above. Identify the worst category in the order poor > needs-improvement > good.
+  </evaluation>
+
+  <iterate>
+  (repeat until every metric is good or two consecutive cycles show no gain)
+  - Apply one focused change based on the failing metric plus React-specific guidance:
+    - LCP: lazy-load off-screen images, inline critical CSS, preconnect, use React.lazy + Suspense for below-the-fold modules. if the user requests for it, use React Server Components for static content (Server Components).
+    - INP: wrap non-critical updates in useTransition, avoid calling setState inside useEffect.
+    - CLS: reserve space via explicit width/height or aspect-ratio, keep stable list keys, use fixed-size skeleton loaders, animate only transform/opacity, avoid inserting ads or banners without placeholders.
+
+    Stop when every metric is classified as good. Return the final metric table and the list of applied changes.
+  </iterate>
+  `,
+  {
+    text: z.string(),
+    iterations: z.number().optional().default(2),
+  },
+  async ({text, iterations}) => {
+    try {
+      const results = await measurePerformance(text, iterations);
+      const formattedResults = `
+# React Component Performance Results
+
+## Mean Render Time
+${results.renderTime / iterations}ms
+
+## Mean Web Vitals
+- Cumulative Layout Shift (CLS): ${results.webVitals.cls / iterations}ms
+- Largest Contentful Paint (LCP): ${results.webVitals.lcp / iterations}ms
+- Interaction to Next Paint (INP): ${results.webVitals.inp / iterations}ms
+- First Input Delay (FID): ${results.webVitals.fid / iterations}ms
+
+## Mean React Profiler
+- Actual Duration: ${results.reactProfiler.actualDuration / iterations}ms
+- Base Duration: ${results.reactProfiler.baseDuration / iterations}ms
+`;
+
+      return {
+        content: [
+          {
+            type: 'text' as const,
+            text: formattedResults,
+          },
+        ],
+      };
+    } catch (error) {
+      return {
+        isError: true,
+        content: [
+          {
+            type: 'text' as const,
+            text: `Error measuring performance: ${error.message}\n\n${error.stack}`,
+          },
+        ],
+      };
+    }
+  },
+);
+
 server.prompt('review-react-code', () => ({
   messages: [
@@ -355,127 +432,4 @@ Server Components - Shift data-heavy logic to the server whenever possible. Brea
 }));
 
-server.tool(
-  'review-react-runtime',
-  `Run this tool every time you propose a performance related change to verify if your suggestion actually improves performance.
-  <requirements>
-  This tool has some requirements on the code input:
-  - The react code that is passed into this tool MUST contain an App functional component without arrow function.
-  - DO NOT export anything since we can't parse export syntax with this tool.
-  - Only import React from 'react' and use all hooks and imports using the React. prefix like React.useState and React.useEffect
-  </requirements>
-
-  <goals>
-  - LCP - loading speed: good ≤ 2.5 s, needs-improvement 2.5-4 s, poor > 4 s
-  - INP - input responsiveness: good ≤ 200 ms, needs-improvement 200-500 ms, poor > 500 ms
-  - CLS - visual stability: good ≤ 0.10, needs-improvement 0.10-0.25, poor > 0.25
-  - (Optional: FCP ≤ 1.8 s, TTFB ≤ 0.8 s)
-  </goals>
-
-  <evaluation>
-  Classify each metric with the thresholds above. Identify the worst category in the order poor > needs-improvement > good.
-  </evaluation>
-
-  <iterate>
-  (repeat until every metric is good or two consecutive cycles show no gain)
-  - Apply one focused change based on the failing metric plus React-specific guidance:
-    - LCP: lazy-load off-screen images, inline critical CSS, preconnect, use React.lazy + Suspense for below-the-fold modules. if the user requests for it, use React Server Components for static content (Server Components).
-    - INP: wrap non-critical updates in useTransition, avoid calling setState inside useEffect.
-    - CLS: reserve space via explicit width/height or aspect-ratio, keep stable list keys, use fixed-size skeleton loaders, animate only transform/opacity, avoid inserting ads or banners without placeholders.
-
-    Stop when every metric is classified as good. Return the final metric table and the list of applied changes.
-  </iterate>
-  `,
-  {
-    text: z.string(),
-  },
-  async ({text}) => {
-    try {
-      const iterations = 20;
-
-      let perfData = {
-        renderTime: 0,
-        webVitals: {
-          cls: 0,
-          lcp: 0,
-          inp: 0,
-          fid: 0,
-          ttfb: 0,
-        },
-        reactProfilerMetrics: {
-          id: 0,
-          phase: 0,
-          actualDuration: 0,
-          baseDuration: 0,
-          startTime: 0,
-          commitTime: 0,
-        },
-        error: null,
-      };
-
-      for (let i = 0; i < iterations; i++) {
-        const performanceResults = await measurePerformance(text);
-        perfData.renderTime += performanceResults.renderTime;
-        perfData.webVitals.cls += performanceResults.webVitals.cls || 0;
-        perfData.webVitals.lcp += performanceResults.webVitals.lcp || 0;
-        perfData.webVitals.inp += performanceResults.webVitals.inp || 0;
-        perfData.webVitals.fid += performanceResults.webVitals.fid || 0;
-        perfData.webVitals.ttfb += performanceResults.webVitals.ttfb || 0;
-
-        perfData.reactProfilerMetrics.id +=
-          performanceResults.reactProfilerMetrics.actualDuration || 0;
-        perfData.reactProfilerMetrics.phase +=
-          performanceResults.reactProfilerMetrics.phase || 0;
(diff cut at 160 lines)
```

## Item 175

Commit subject: refactor(examples/solid/{basic,basic-graphql-request}): move the data layer into 'services/posts' with a query factory (#12357)
File: `examples/solid/basic/src/index.tsx` (TanStack/query)

```diff
diff --git a/examples/solid/basic/src/index.tsx b/examples/solid/basic/src/index.tsx
index 2c36fb142..8ac5a2684 100644
--- a/examples/solid/basic/src/index.tsx
+++ b/examples/solid/basic/src/index.tsx
@@ -8,4 +8,5 @@ import { SolidQueryDevtools } from '@tanstack/solid-query-devtools'
 import { For, Match, Switch, createSignal } from 'solid-js'
 import { render } from 'solid-js/web'
+import { postsQueries } from './services/posts/queries'
 import type { Accessor, Component, Setter } from 'solid-js'
 
@@ -18,19 +19,6 @@ const queryClient = new QueryClient({
 })
 
-type Post = {
-  id: number
-  title: string
-  body: string
-}
-
 function createPosts() {
-  return useQuery(() => ({
-    queryKey: ['posts'],
-    queryFn: async (): Promise<Array<Post>> => {
-      const response = await fetch('https://jsonplaceholder.typicode.com/posts')
-      if (!response.ok) throw new Error('Failed to fetch posts')
-      return await response.json()
-    },
-  }))
+  return useQuery(() => postsQueries.list())
 }
 
@@ -59,5 +47,7 @@ function Posts(props: { setPostId: Setter<number> }) {
                           // We can access the query data here to show bold links for
                           // ones that are cached
-                          queryClient.getQueryData(['post', post.id])
+                          queryClient.getQueryData(
+                            postsQueries.detail(post.id).queryKey,
+                          )
                             ? {
                                 'font-weight': 'bold',
@@ -82,17 +72,6 @@ function Posts(props: { setPostId: Setter<number> }) {
 }
 
-const getPostById = async (id: number): Promise<Post> => {
-  const response = await fetch(
-    `https://jsonplaceholder.typicode.com/posts/${id}`,
-  )
-  if (!response.ok) throw new Error('Failed to fetch post')
-  return await response.json()
-}
-
 function createPost(postId: Accessor<number>) {
-  return useQuery(() => ({
-    queryKey: ['post', postId()],
-    queryFn: () => getPostById(postId()),
-  }))
+  return useQuery(() => postsQueries.detail(postId()))
 }
```

## Item 176

Commit subject: refactor({examples,integrations}): replace the deprecated 'prefetchQuery' with 'query' (#12425)
File: `integrations/react-next-15/app/page.tsx` (TanStack/query)

```diff
diff --git a/integrations/react-next-15/app/page.tsx b/integrations/react-next-15/app/page.tsx
index 6752ff737..72626bf76 100644
--- a/integrations/react-next-15/app/page.tsx
+++ b/integrations/react-next-15/app/page.tsx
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

## Item 177

Commit subject: Clean up some root discovery in prek scripts (#57290)
File: `scripts/ci/prek/check_init_in_tests.py` (apache/airflow)

```diff
diff --git a/scripts/ci/prek/check_init_in_tests.py b/scripts/ci/prek/check_init_in_tests.py
index db228d90e9..c5fc3f20c5 100755
--- a/scripts/ci/prek/check_init_in_tests.py
+++ b/scripts/ci/prek/check_init_in_tests.py
@@ -25,8 +25,8 @@ from __future__ import annotations
 
 import os
-import pathlib
 import sys
 from pathlib import Path
 
+from common_prek_utils import AIRFLOW_ROOT_PATH
 from rich.console import Console
 
@@ -37,7 +37,4 @@ if __name__ not in ("__main__", "__mp_main__"):
     )
 
-ROOT_DIR = pathlib.Path(__file__).resolve().parents[3]
-
-
 console = Console(color_system="standard", width=200)
 
@@ -47,5 +44,5 @@ added = False
 
 if __name__ == "__main__":
-    for dirname, sub_dirs, _ in os.walk(ROOT_DIR / "tests"):
+    for dirname, sub_dirs, _ in os.walk(AIRFLOW_ROOT_PATH / "tests"):
         dir = Path(dirname)
         sub_dirs[:] = [
```

## Item 178

Commit subject: refactor: remove delayUntilRuntimeStage (#94350)
File: `packages/next/src/server/dynamic-rendering-utils.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/server/dynamic-rendering-utils.ts b/packages/next/src/server/dynamic-rendering-utils.ts
index 35ab9ce2f2..eeab544cd6 100644
--- a/packages/next/src/server/dynamic-rendering-utils.ts
+++ b/packages/next/src/server/dynamic-rendering-utils.ts
@@ -6,8 +6,5 @@ import {
   isEarlyRenderStage,
 } from './app-render/staged-rendering'
-import type {
-  PrerenderStoreModernRuntime,
-  RequestStore,
-} from './app-render/work-unit-async-storage.external'
+import type { RequestStore } from './app-render/work-unit-async-storage.external'
 import { workUnitAsyncStorage } from './app-render/work-unit-async-storage.external'
 import { getServerReact, getClientReact } from './runtime-reacts.external'
@@ -131,29 +128,4 @@ export function getRuntimeStage(
 }
 
-/**
- * Delays until the appropriate runtime stage based on the current stage of
- * the rendering pipeline:
- *
- * - Early stages → wait for EarlyRuntime
- *   (for runtime-prefetchable segments)
- * - Later stages → wait for Runtime
- *   (for segments not using runtime prefetch)
- *
- * This ensures that cookies()/headers()/etc. resolve at the right time for
- * each segment type.
- */
-export function delayUntilRuntimeStage<T>(
-  prerenderStore: PrerenderStoreModernRuntime,
-  result: Promise<T>
-): Promise<T> {
-  const { stagedRendering } = prerenderStore
-  if (!stagedRendering) {
-    return result
-  }
-  return stagedRendering
-    .waitForStage(getRuntimeStage(stagedRendering))
-    .then(() => result)
-}
-
 export function applyOwnerStack(error: Error): Error {
   if (process.env.NODE_ENV !== 'production') {
```

## Item 179

Commit subject: [dev-overlay] refactor to group the middleware response utils (#76199)
File: `packages/next/src/client/components/react-dev-overlay/_experimental/font/get-dev-overlay-font-middleware.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/client/components/react-dev-overlay/_experimental/font/get-dev-overlay-font-middleware.ts b/packages/next/src/client/components/react-dev-overlay/_experimental/font/get-dev-overlay-font-middleware.ts
index 5ad7e9705b..dec83d9743 100644
--- a/packages/next/src/client/components/react-dev-overlay/_experimental/font/get-dev-overlay-font-middleware.ts
+++ b/packages/next/src/client/components/react-dev-overlay/_experimental/font/get-dev-overlay-font-middleware.ts
@@ -1,8 +1,8 @@
-import { internalServerError } from '../../server/shared'
-import { notFound } from '../../../not-found'
 import type { ServerResponse, IncomingMessage } from 'http'
 import path from 'path'
 import * as fs from 'fs/promises'
 import { constants } from 'fs'
+import * as Log from '../../../../../build/output/log'
+import { middlewareResponse } from '../../server/middleware-response'
 
 const FONT_PREFIX = '/__nextjs_font/'
@@ -35,5 +35,5 @@ export function getDevOverlayFontMiddleware() {
       const fontFile = pathname.replace(FONT_PREFIX, '')
       if (!VALID_FONTS.includes(fontFile)) {
-        return notFound()
+        return middlewareResponse.notFound(res)
       }
 
@@ -42,5 +42,5 @@ export function getDevOverlayFontMiddleware() {
 
       if (!fileExists) {
-        return notFound()
+        return middlewareResponse.notFound(res)
       }
 
@@ -51,9 +51,9 @@ export function getDevOverlayFontMiddleware() {
       res.end(fontData)
     } catch (err) {
-      console.error(
+      Log.error(
         'Failed to serve font:',
         err instanceof Error ? err.message : err
       )
-      return internalServerError(res)
+      return middlewareResponse.internalServerError(res)
     }
   }
```

## Item 180

Commit subject: refactor(cipherstash): single source of truth for extension version
File: `packages/3-extensions/cipherstash/src/extension-metadata/constants.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/cipherstash/src/extension-metadata/constants.ts b/packages/3-extensions/cipherstash/src/extension-metadata/constants.ts
index 031305f327..36096fd76b 100644
--- a/packages/3-extensions/cipherstash/src/extension-metadata/constants.ts
+++ b/packages/3-extensions/cipherstash/src/extension-metadata/constants.ts
@@ -16,4 +16,14 @@
 export const CIPHERSTASH_SPACE_ID = 'cipherstash';
 
+/**
+ * Version advertised by both `cipherstashPackMeta.version` (control plane)
+ * and the SDK-bound `SqlRuntimeExtensionDescriptor` (runtime plane).
+ *
+ * Single source of truth so the descriptor surfaces and the contract-emit
+ * pack metadata cannot drift apart; consumed downstream by capability
+ * gating and contract round-trips.
+ */
+export const CIPHERSTASH_EXTENSION_VERSION = '0.0.1' as const;
+
 /**
  * Codec id the application-side `Encrypted<string>` lowering targets.
```

## Item 181

Commit subject: refactor(examples/angular/optimistic-updates): rename the 'onError' 'context' parameter to 'onMutateResult' and prefix the unused ones (#12174)
File: `examples/angular/optimistic-updates/src/app/services/tasks.service.ts` (TanStack/query)

```diff
diff --git a/examples/angular/optimistic-updates/src/app/services/tasks.service.ts b/examples/angular/optimistic-updates/src/app/services/tasks.service.ts
index d9a2d6242..ae3305ad1 100644
--- a/examples/angular/optimistic-updates/src/app/services/tasks.service.ts
+++ b/examples/angular/optimistic-updates/src/app/services/tasks.service.ts
@@ -71,7 +71,10 @@ export class TasksService {
         return previousTodos
       },
-      onError: (err, variables, context) => {
-        if (context) {
-          this.#queryClient.setQueryData<Array<string>>(['tasks'], context)
+      onError: (_err, _variables, onMutateResult) => {
+        if (onMutateResult) {
+          this.#queryClient.setQueryData<Array<string>>(
+            ['tasks'],
+            onMutateResult,
+          )
         }
       },
```

## Item 182

Commit subject: Simplify Mixtral and its modular children (#39252)
File: `src/transformers/models/qwen3_moe/modular_qwen3_moe.py` (huggingface/transformers)

```diff
diff --git a/src/transformers/models/qwen3_moe/modular_qwen3_moe.py b/src/transformers/models/qwen3_moe/modular_qwen3_moe.py
index 3e85a133e..5618f2d0a 100644
--- a/src/transformers/models/qwen3_moe/modular_qwen3_moe.py
+++ b/src/transformers/models/qwen3_moe/modular_qwen3_moe.py
@@ -142,39 +142,11 @@ class Qwen3MoeDecoderLayer(Qwen2MoeDecoderLayer, nn.Module):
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
         **kwargs: Unpack[FlashAttentionKwargs],
-    ) -> tuple[torch.FloatTensor, Optional[tuple[torch.FloatTensor, torch.FloatTensor]]]:
-        """
-        Args:
-            hidden_states (`torch.FloatTensor`): input to the layer of shape `(batch, seq_len, embed_dim)`
-            attention_mask (`torch.FloatTensor`, *optional*): attention mask of size
-                `(batch, sequence_length)` where padding elements are indicated by 0.
-            output_attentions (`bool`, *optional*):
-                Whether or not to return the attentions tensors of all attention layers. See `attentions` under
-                returned tensors for more detail.
-            output_router_logits (`bool`, *optional*):
-                Whether or not to return the logits of all the routers. They are useful for computing the router loss,
-                and should not be returned during inference.
-            use_cache (`bool`, *optional*):
-                If set to `True`, `past_key_values` key value states are returned and can be used to speed up decoding
-                (see `past_key_values`).
-            past_key_value (`Tuple(torch.FloatTensor)`, *optional*): cached past key and value projection states
-            cache_position (`torch.LongTensor` of shape `(sequence_length)`, *optional*):
-                Indices depicting the position of the input sequence tokens in the sequence.
-            position_embeddings (`tuple[torch.FloatTensor, torch.FloatTensor]`, *optional*):
-                Tuple containing the cosine and sine positional embeddings of shape `(batch_size, seq_len, head_dim)`,
-                with `head_dim` being the embedding dimension of each attention head.
-            kwargs (`dict`, *optional*):
-                Arbitrary kwargs to be ignored, used for FSDP and other methods that injects code
-                into the model
-        """
-
+    ) -> torch.FloatTensor:
         residual = hidden_states
 
@@ -182,13 +154,11 @@ class Qwen3MoeDecoderLayer(Qwen2MoeDecoderLayer, nn.Module):
 
         # Self Attention
-        hidden_states, self_attn_weights = self.self_attn(
+        hidden_states, _ = self.self_attn(
             hidden_states=hidden_states,
+            position_embeddings=position_embeddings,
             attention_mask=attention_mask,
             position_ids=position_ids,
             past_key_value=past_key_value,
-            output_attentions=output_attentions,
-            use_cache=use_cache,
             cache_position=cache_position,
-            position_embeddings=position_embeddings,
             **kwargs,
         )
@@ -198,30 +168,15 @@ class Qwen3MoeDecoderLayer(Qwen2MoeDecoderLayer, nn.Module):
         residual = hidden_states
         hidden_states = self.post_attention_layernorm(hidden_states)
-
         hidden_states = self.mlp(hidden_states)
+        # For the MoE layers, we need to unpack
         if isinstance(hidden_states, tuple):
-            hidden_states, router_logits = hidden_states
-        else:
-            router_logits = None
-
+            hidden_states, _ = hidden_states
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
 
 
 class Qwen3MoeModel(MixtralModel):
-    def __init__(self, config: Qwen3MoeConfig):
-        super().__init__(config)
-        self.layers = nn.ModuleList(
-            [Qwen3MoeDecoderLayer(config, layer_idx) for layer_idx in range(config.num_hidden_layers)]
-        )
+    pass
 
 
@@ -241,6 +196,4 @@ class Qwen3MoeForCausalLM(MixtralForCausalLM):
         labels: Optional[torch.LongTensor] = None,
         use_cache: Optional[bool] = None,
-        output_attentions: Optional[bool] = None,
-        output_hidden_states: Optional[bool] = None,
         output_router_logits: Optional[bool] = None,
         cache_position: Optional[torch.LongTensor] = None,
@@ -271,13 +224,8 @@ class Qwen3MoeForCausalLM(MixtralForCausalLM):
         ```"""
 
-        output_attentions = output_attentions if output_attentions is not None else self.config.output_attentions
         output_router_logits = (
             output_router_logits if output_router_logits is not None else self.config.output_router_logits
         )
 
-        output_hidden_states = (
-            output_hidden_states if output_hidden_states is not None else self.config.output_hidden_states
-        )
-
         # decoder outputs consists of (dec_features, layer_state, dec_hidden, dec_attn)
         outputs: MoeModelOutputWithPast = self.model(
@@ -288,6 +236,4 @@ class Qwen3MoeForCausalLM(MixtralForCausalLM):
             inputs_embeds=inputs_embeds,
             use_cache=use_cache,
-            output_attentions=output_attentions,
-            output_hidden_states=output_hidden_states,
             output_router_logits=output_router_logits,
             cache_position=cache_position,
```

## Item 183

Commit subject: refactor: rewrite openchrome.applescript to JXA (#20424)
File: `packages/vite/src/node/server/openBrowser.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/server/openBrowser.ts b/packages/vite/src/node/server/openBrowser.ts
index eebf4b0a..091e2881 100644
--- a/packages/vite/src/node/server/openBrowser.ts
+++ b/packages/vite/src/node/server/openBrowser.ts
@@ -78,14 +78,14 @@ async function startBrowserProcess(
   // If we're on OS X, the user hasn't specifically
   // requested a different browser, we can try opening
-  // a Chromium browser with AppleScript. This lets us reuse an
+  // a Chromium browser with JXA. This lets us reuse an
   // existing tab when possible instead of creating a new one.
   const preferredOSXBrowser =
     browser === 'google chrome' ? 'Google Chrome' : browser
-  const shouldTryOpenChromeWithAppleScript =
+  const shouldTryOpenChromeWithJXA =
     process.platform === 'darwin' &&
     (!preferredOSXBrowser ||
       supportedChromiumBrowsers.includes(preferredOSXBrowser))
 
-  if (shouldTryOpenChromeWithAppleScript) {
+  if (shouldTryOpenChromeWithJXA) {
     try {
       const ps = await execAsync('ps cax')
@@ -95,11 +95,8 @@ async function startBrowserProcess(
           : supportedChromiumBrowsers.find((b) => ps.includes(b))
       if (openedBrowser) {
-        // Try our best to reuse existing tab with AppleScript
-        await execAsync(
-          `osascript openChrome.applescript "${url}" "${openedBrowser}"`,
-          {
-            cwd: join(VITE_PACKAGE_DIR, 'bin'),
-          },
-        )
+        // Try our best to reuse existing tab with JXA
+        await execAsync(`osascript openChrome.js "${url}" "${openedBrowser}"`, {
+          cwd: join(VITE_PACKAGE_DIR, 'bin'),
+        })
         return true
       }
```

## Item 184

Commit subject: refactor(examples/lit/basic): move the data layer into 'services/todos' with query and mutation factories (#12367)
File: `examples/lit/basic/src/mutation.ts` (TanStack/query)

```diff
diff --git a/examples/lit/basic/src/mutation.ts b/examples/lit/basic/src/mutation.ts
index 785369579..1d80d4806 100644
--- a/examples/lit/basic/src/mutation.ts
+++ b/examples/lit/basic/src/mutation.ts
@@ -6,6 +6,7 @@ import {
   createQueryController,
 } from '@tanstack/lit-query'
-import { addTodoOnServer, fetchTodosFromServer, resetTodoApi } from './todoApi'
-import type { TodosResponse } from './todoApi'
+import { resetTodoApi } from './services/todos/api'
+import { todosMutations, todosQueries } from './services/todos/queries'
+import type { TodosResponse } from './services/todos/types'
 
 resetTodoApi()
@@ -38,28 +39,27 @@ class MutationExample extends LitElement {
   private nextTitle = 'Created from mutation example'
 
-  private readonly todos = createQueryController(this, {
-    queryKey: ['todos'],
-    queryFn: fetchTodosFromServer,
-  })
+  private readonly todos = createQueryController(this, todosQueries.list())
 
   private readonly addTodo = createMutationController(this, {
-    mutationKey: ['create-todo'],
-    mutationFn: addTodoOnServer,
+    ...todosMutations.create(),
     onSuccess: (created) => {
-      queryClient.setQueryData<TodosResponse>(['todos'], (existing) => {
-        if (!existing) {
+      queryClient.setQueryData<TodosResponse>(
+        todosQueries.list().queryKey,
+        (existing) => {
+          if (!existing) {
+            return {
+              items: [created],
+              requestCount: 0,
+              source: 'cache',
+            }
+          }
+
           return {
-            items: [created],
-            requestCount: 0,
+            items: [...existing.items, created],
+            requestCount: existing.requestCount,
             source: 'cache',
           }
-        }
-
-        return {
-          items: [...existing.items, created],
-          requestCount: existing.requestCount,
-          source: 'cache',
-        }
-      })
+        },
+      )
     },
   })
```

## Item 185

Commit subject: refactor(wasm): remove native wasm helper plugin usage (#21566)
File: `packages/vite/src/node/plugins/wasm.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/plugins/wasm.ts b/packages/vite/src/node/plugins/wasm.ts
index 99508032..aa24ee43 100644
--- a/packages/vite/src/node/plugins/wasm.ts
+++ b/packages/vite/src/node/plugins/wasm.ts
@@ -1,6 +1,4 @@
 import { exactRegex } from 'rolldown/filter'
-import { viteWasmHelperPlugin as nativeWasmHelperPlugin } from 'rolldown/experimental'
 import type { Plugin } from '../plugin'
-import type { ResolvedConfig } from '..'
 import { fileToUrl } from './asset'
 
@@ -51,11 +49,5 @@ const wasmHelper = async (opts = {}, url: string) => {
 const wasmHelperCode = wasmHelper.toString()
 
-export const wasmHelperPlugin = (config: ResolvedConfig): Plugin => {
-  if (config.isBundled) {
-    return nativeWasmHelperPlugin({
-      decodedBase: config.decodedBase,
-    })
-  }
-
+export const wasmHelperPlugin = (): Plugin => {
   return {
     name: 'vite:wasm-helper',
```

## Item 186

Commit subject: refactor: remove unnecessary switches from StagedRenderingController (#95383)
File: `packages/next/src/server/node-environment-extensions/io-utils.tsx` (vercel/next.js)

```diff
diff --git a/packages/next/src/server/node-environment-extensions/io-utils.tsx b/packages/next/src/server/node-environment-extensions/io-utils.tsx
index d8c1a1955d..959b8c5fe5 100644
--- a/packages/next/src/server/node-environment-extensions/io-utils.tsx
+++ b/packages/next/src/server/node-environment-extensions/io-utils.tsx
@@ -10,4 +10,5 @@ import {
   type SyncIOApiType,
 } from '../app-render/sync-io-messages'
+import { InvariantError } from '../../shared/lib/invariant-error'
 
 export function io(expression: string, type: SyncIOApiType) {
@@ -57,19 +58,34 @@ export function io(expression: string, type: SyncIOApiType) {
       if (stageController && stageController.shouldTrackSyncInterrupt()) {
         let syncIOError: Error
-        if (
-          stageController.currentStage === RenderStage.Static ||
-          stageController.currentStage === RenderStage.EarlyStatic
-        ) {
-          syncIOError = createSyncIOError(workStore.route, expression, type)
-        } else {
-          // We're in the Runtime stage.
-          // We only error for Sync IO in the Runtime stage if the route has a runtime prefetch config.
-          // This check is implemented in `stageController.canSyncInterrupt()` --
-          // if runtime prefetching isn't enabled, then we won't get here.
-          syncIOError = createSyncIORuntimeError(
-            workStore.route,
-            expression,
-            type
-          )
+        // NOTE: keep stages where we can interrupt in sync with
+        // `shouldTrackSyncInterrupt`/`syncInterruptCurrentStageWithReason`
+        switch (stageController.currentStage) {
+          case RenderStage.ShellEarlyStatic:
+          case RenderStage.ShellStatic:
+          case RenderStage.EarlyStatic:
+          case RenderStage.Static: {
+            syncIOError = createSyncIOError(workStore.route, expression, type)
+            break
+          }
+          case RenderStage.ShellEarlyRuntime:
+          case RenderStage.EarlyRuntime: {
+            // We only error for Sync IO in the Runtime stage if the segment has a runtime prefetch config.
+            // Only Runtime prefetchable segments are rendered in the "early" runtime stages.
+            syncIOError = createSyncIORuntimeError(
+              workStore.route,
+              expression,
+              type
+            )
+            break
+          }
+          case RenderStage.Before:
+          case RenderStage.ShellRuntime:
+          case RenderStage.Runtime:
+          case RenderStage.Dynamic:
+          case RenderStage.Abandoned: {
+            throw new InvariantError(
+              `shouldTrackSyncInterrupt allowed a sync IO interrupt in an unexpected stage: ${RenderStage[stageController.currentStage]}`
+            )
+          }
         }
```

## Item 187

Commit subject: Refactor FavoriteDags layout for improved responsiveness (#59014)
File: `airflow-core/src/airflow/ui/src/pages/Dashboard/FavoriteDags/FavoriteDags.tsx` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/ui/src/pages/Dashboard/FavoriteDags/FavoriteDags.tsx b/airflow-core/src/airflow/ui/src/pages/Dashboard/FavoriteDags/FavoriteDags.tsx
index 4451cd88b9..71ae24d98a 100644
--- a/airflow-core/src/airflow/ui/src/pages/Dashboard/FavoriteDags/FavoriteDags.tsx
+++ b/airflow-core/src/airflow/ui/src/pages/Dashboard/FavoriteDags/FavoriteDags.tsx
@@ -48,14 +48,16 @@ export const FavoriteDags = () => {
         </Text>
       ) : (
-        <Flex flexWrap="wrap" gap={2}>
-          {favorites.dags.map((dag) => (
-            <FavoriteDagCard
-              dagId={dag.dag_id}
-              dagName={dag.dag_display_name}
-              key={dag.dag_id}
-              latestRuns={dag.latest_dag_runs}
-            />
-          ))}
-        </Flex>
+        <Box overflowX={{ base: "auto", md: "visible" }} pb={{ base: 2, md: 0 }}>
+          <Flex flexWrap={{ base: "nowrap", md: "wrap" }} gap={2} minW={{ base: "min-content", md: "auto" }}>
+            {favorites.dags.map((dag) => (
+              <FavoriteDagCard
+                dagId={dag.dag_id}
+                dagName={dag.dag_display_name}
+                key={dag.dag_id}
+                latestRuns={dag.latest_dag_runs}
+              />
+            ))}
+          </Flex>
+        </Box>
       )}
     </Box>
```

## Item 188

Commit subject: 🔨 Refactor translation script to allow committing in place (#14687)
File: `scripts/translate.py` (fastapi/fastapi)

```diff
diff --git a/scripts/translate.py b/scripts/translate.py
index c7e6c7ea..eba4ad6a 100644
--- a/scripts/translate.py
+++ b/scripts/translate.py
@@ -361,4 +361,7 @@ def make_pr(
     github_token: Annotated[str, typer.Option(envvar="GITHUB_TOKEN")],
     github_repository: Annotated[str, typer.Option(envvar="GITHUB_REPOSITORY")],
+    commit_in_place: Annotated[
+        bool, typer.Option(envvar="COMMIT_IN_PLACE", show_default=True)
+    ] = False,
 ) -> None:
     print("Setting up GitHub Actions git user")
@@ -372,12 +375,20 @@ def make_pr(
         check=True,
     )
-    branch_name = "translate"
-    if language:
-        branch_name += f"-{language}"
-    if command:
-        branch_name += f"-{command}"
-    branch_name += f"-{secrets.token_hex(4)}"
-    print(f"Creating a new branch {branch_name}")
-    subprocess.run(["git", "checkout", "-b", branch_name], check=True)
+    current_branch = repo.active_branch.name
+    if current_branch == "master" and commit_in_place:
+        print("Can't commit directly to master")
+        raise typer.Exit(code=1)
+
+    if not commit_in_place:
+        branch_name = "translate"
+        if language:
+            branch_name += f"-{language}"
+        if command:
+            branch_name += f"-{command}"
+        branch_name += f"-{secrets.token_hex(4)}"
+        print(f"Creating a new branch {branch_name}")
+        subprocess.run(["git", "checkout", "-b", branch_name], check=True)
+    else:
+        print(f"Committing in place on branch {current_branch}")
     print("Adding updated files")
     git_path = Path("docs")
@@ -392,15 +403,18 @@ def make_pr(
     print("Pushing branch")
     subprocess.run(["git", "push", "origin", branch_name], check=True)
-    print("Creating PR")
-    g = Github(github_token)
-    gh_repo = g.get_repo(github_repository)
-    body = (
-        message
-        + "\n\nThis PR was created automatically using LLMs."
-        + f"\n\nIt uses the prompt file https://github.com/fastapi/fastapi/blob/master/docs/{language}/llm-prompt.md."
-        + "\n\nIn most cases, it's better to make PRs updating that file so that the LLM can do a better job generating the translations than suggesting changes in this PR."
-    )
-    pr = gh_repo.create_pull(title=message, body=body, base="master", head=branch_name)
-    print(f"Created PR: {pr.number}")
+    if not commit_in_place:
+        print("Creating PR")
+        g = Github(github_token)
+        gh_repo = g.get_repo(github_repository)
+        body = (
+            message
+            + "\n\nThis PR was created automatically using LLMs."
+            + f"\n\nIt uses the prompt file https://github.com/fastapi/fastapi/blob/master/docs/{language}/llm-prompt.md."
+            + "\n\nIn most cases, it's better to make PRs updating that file so that the LLM can do a better job generating the translations than suggesting changes in this PR."
+        )
+        pr = gh_repo.create_pull(
+            title=message, body=body, base="master", head=branch_name
+        )
+        print(f"Created PR: {pr.number}")
     print("Finished")
```

## Item 189

Commit subject: refactor(examples/solid/solid-start-streaming): wrap 'userInfoQueryOpts' with 'queryOptions' (#11957)
File: `examples/solid/solid-start-streaming/src/components/user-info.tsx` (TanStack/query)

```diff
diff --git a/examples/solid/solid-start-streaming/src/components/user-info.tsx b/examples/solid/solid-start-streaming/src/components/user-info.tsx
index 70261a175..072b93e72 100644
--- a/examples/solid/solid-start-streaming/src/components/user-info.tsx
+++ b/examples/solid/solid-start-streaming/src/components/user-info.tsx
@@ -1,3 +1,3 @@
-import { useQuery } from '@tanstack/solid-query'
+import { queryOptions, useQuery } from '@tanstack/solid-query'
 import { createSignal } from 'solid-js'
 import { Example } from './example'
@@ -14,13 +14,14 @@ export interface UserInfoProps {
 }
 
-export const userInfoQueryOpts = (props?: UserInfoProps) => ({
-  queryKey: ['user', props?.sleep, props?.simulateError],
-  queryFn: () =>
-    fetchUser({ sleep: props?.sleep, simulateError: props?.simulateError }),
-  deferStream: props?.deferStream,
-  staleTime: props?.staleTime,
-  gcTime: props?.gcTime,
-  throwOnError: true,
-})
+export const userInfoQueryOpts = (props?: UserInfoProps) =>
+  queryOptions({
+    queryKey: ['user', props?.sleep, props?.simulateError],
+    queryFn: () =>
+      fetchUser({ sleep: props?.sleep, simulateError: props?.simulateError }),
+    deferStream: props?.deferStream,
+    staleTime: props?.staleTime,
+    gcTime: props?.gcTime,
+    throwOnError: true,
+  })
 
 export const UserInfo: Component<UserInfoProps> = (props) => {
```

## Item 190

Commit subject: chore: simplify props (#16270)
File: `packages/svelte/src/internal/client/reactivity/props.js` (sveltejs/svelte)

```diff
diff --git a/packages/svelte/src/internal/client/reactivity/props.js b/packages/svelte/src/internal/client/reactivity/props.js
index f3111361..f51291b1 100644
--- a/packages/svelte/src/internal/client/reactivity/props.js
+++ b/packages/svelte/src/internal/client/reactivity/props.js
@@ -9,10 +9,9 @@ import {
 } from '../../../constants.js';
 import { get_descriptor, is_function } from '../../shared/utils.js';
-import { mutable_source, set, source, update } from './sources.js';
+import { set, source, update } from './sources.js';
 import { derived, derived_safe_equal } from './deriveds.js';
-import { get, captured_signals, untrack } from '../runtime.js';
-import { safe_equals } from './equality.js';
+import { get, untrack } from '../runtime.js';
 import * as e from '../errors.js';
-import { LEGACY_DERIVED_PROP, LEGACY_PROPS, STATE_SYMBOL } from '#client/constants';
+import { LEGACY_PROPS, STATE_SYMBOL } from '#client/constants';
 import { proxy } from '../proxy.js';
 import { capture_store_binding } from './store.js';
@@ -261,40 +260,18 @@ function has_destroyed_component_ctx(current_value) {
  */
 export function prop(props, key, flags, fallback) {
-	var immutable = (flags & PROPS_IS_IMMUTABLE) !== 0;
 	var runes = !legacy_mode_flag || (flags & PROPS_IS_RUNES) !== 0;
 	var bindable = (flags & PROPS_IS_BINDABLE) !== 0;
 	var lazy = (flags & PROPS_IS_LAZY_INITIAL) !== 0;
-	var is_store_sub = false;
-	var prop_value;
-
-	if (bindable) {
-		[prop_value, is_store_sub] = capture_store_binding(() => /** @type {V} */ (props[key]));
-	} else {
-		prop_value = /** @type {V} */ (props[key]);
-	}
-
-	// Can be the case when someone does `mount(Component, props)` with `let props = $state({...})`
-	// or `createClassComponent(Component, props)`
-	var is_entry_props = STATE_SYMBOL in props || LEGACY_PROPS in props;
-
-	var setter =
-		(bindable &&
-			(get_descriptor(props, key)?.set ??
-				(is_entry_props && key in props && ((v) => (props[key] = v))))) ||
-		undefined;
 
 	var fallback_value = /** @type {V} */ (fallback);
 	var fallback_dirty = true;
-	var fallback_used = false;
 
 	var get_fallback = () => {
-		fallback_used = true;
 		if (fallback_dirty) {
 			fallback_dirty = false;
-			if (lazy) {
-				fallback_value = untrack(/** @type {() => V} */ (fallback));
-			} else {
-				fallback_value = /** @type {V} */ (fallback);
-			}
+
+			fallback_value = lazy
+				? untrack(/** @type {() => V} */ (fallback))
+				: /** @type {V} */ (fallback);
 		}
 
@@ -302,15 +279,38 @@ export function prop(props, key, flags, fallback) {
 	};
 
-	if (prop_value === undefined && fallback !== undefined) {
-		if (setter && runes) {
-			e.props_invalid_value(key);
-		}
+	/** @type {((v: V) => void) | undefined} */
+	var setter;
 
-		prop_value = get_fallback();
-		if (setter) setter(prop_value);
+	if (bindable) {
+		// Can be the case when someone does `mount(Component, props)` with `let props = $state({...})`
+		// or `createClassComponent(Component, props)`
+		var is_entry_props = STATE_SYMBOL in props || LEGACY_PROPS in props;
+
+		setter =
+			get_descriptor(props, key)?.set ??
+			(is_entry_props && key in props ? (v) => (props[key] = v) : undefined);
+	}
+
+	var initial_value;
+	var is_store_sub = false;
+
+	if (bindable) {
+		[initial_value, is_store_sub] = capture_store_binding(() => /** @type {V} */ (props[key]));
+	} else {
+		initial_value = /** @type {V} */ (props[key]);
+	}
+
+	if (initial_value === undefined && fallback !== undefined) {
+		initial_value = get_fallback();
+
+		if (setter) {
+			if (runes) e.props_invalid_value(key);
+			setter(initial_value);
+		}
 	}
 
 	/** @type {() => V} */
 	var getter;
+
 	if (runes) {
 		getter = () => {
@@ -318,30 +318,32 @@ export function prop(props, key, flags, fallback) {
 			if (value === undefined) return get_fallback();
 			fallback_dirty = true;
-			fallback_used = false;
 			return value;
 		};
 	} else {
-		// Svelte 4 did not trigger updates when a primitive value was updated to the same value.
-		// Replicate that behavior through using a derived
-		var derived_getter = (immutable ? derived : derived_safe_equal)(
-			() => /** @type {V} */ (props[key])
-		);
-		derived_getter.f |= LEGACY_DERIVED_PROP;
 		getter = () => {
-			var value = get(derived_getter);
-			if (value !== undefined) fallback_value = /** @type {V} */ (undefined);
+			var value = /** @type {V} */ (props[key]);
+
+			if (value !== undefined) {
+				// in legacy mode, we don't revert to the fallback value
+				// if the prop goes from defined to undefined. The easiest
+				// way to model this is to make the fallback undefined
+				// as soon as the prop has a value
+				fallback_value = /** @type {V} */ (undefined);
+			}
+
 			return value === undefined ? fallback_value : value;
 		};
 	}
 
-	// easy mode — prop is never written to
-	if ((flags & PROPS_IS_UPDATED) === 0 && runes) {
+	// prop is never written to — we only need a getter
+	if ((flags & PROPS_IS_UPDATED) === 0) {
 		return getter;
 	}
 
-	// intermediate mode — prop is written to, but the parent component had
-	// `bind:foo` which means we can just call `$$props.foo = value` directly
+	// prop is written to, but the parent component had `bind:foo` which
+	// means we can just call `$$props.foo = value` directly
 	if (setter) {
 		var legacy_parent = props.$$legacy;
+
 		return function (/** @type {any} */ value, /** @type {boolean} */ mutation) {
 			if (arguments.length > 0) {
@@ -353,71 +355,27 @@ export function prop(props, key, flags, fallback) {
 					/** @type {Function} */ (setter)(mutation ? getter() : value);
 				}
+
 				return value;
-			} else {
(diff cut at 160 lines)
```

## Item 191

Commit subject: refactor(extension-pgvector,extension-postgis): migrate contract.ts to postgres facade
File: `packages/3-extensions/postgis/src/contract.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/postgis/src/contract.ts b/packages/3-extensions/postgis/src/contract.ts
index a5f0a041e2..04173c5e40 100644
--- a/packages/3-extensions/postgis/src/contract.ts
+++ b/packages/3-extensions/postgis/src/contract.ts
@@ -36,27 +36,19 @@
  */
 
-import sqlFamily from '@prisma-next/family-sql/pack';
-import { defineContract } from '@prisma-next/sql-contract-ts/contract-builder';
-import postgresPack from '@prisma-next/target-postgres/pack';
+import { defineContract } from '@prisma-next/postgres/contract-builder';
 import { POSTGIS_GEOMETRY_CODEC_ID } from './core/constants';
 import { POSTGIS_NATIVE_TYPE } from './core/contract-space-constants';
 
-export const contract = defineContract(
-  {
-    family: sqlFamily,
-    target: postgresPack,
-  },
-  () => ({
-    types: {
-      [POSTGIS_NATIVE_TYPE]: {
-        kind: 'codec-instance',
-        codecId: POSTGIS_GEOMETRY_CODEC_ID,
-        nativeType: POSTGIS_NATIVE_TYPE,
-        typeParams: {},
-      },
+export const contract = defineContract({}, () => ({
+  types: {
+    [POSTGIS_NATIVE_TYPE]: {
+      kind: 'codec-instance',
+      codecId: POSTGIS_GEOMETRY_CODEC_ID,
+      nativeType: POSTGIS_NATIVE_TYPE,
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

## Item 192

Commit subject: perf: Simplify normalizeRadians function (#9572)
File: `packages/math/src/angle.ts` (excalidraw/excalidraw)

```diff
diff --git a/packages/math/src/angle.ts b/packages/math/src/angle.ts
index e500b75..3a22de8 100644
--- a/packages/math/src/angle.ts
+++ b/packages/math/src/angle.ts
@@ -9,14 +9,8 @@ import type {
 } from "./types";
 
-// TODO: Simplify with modulo and fix for angles beyond 4*Math.PI and - 4*Math.PI
-export const normalizeRadians = (angle: Radians): Radians => {
-  if (angle < 0) {
-    return (angle + 2 * Math.PI) as Radians;
-  }
-  if (angle >= 2 * Math.PI) {
-    return (angle - 2 * Math.PI) as Radians;
-  }
-  return angle;
-};
+export const normalizeRadians = (angle: Radians): Radians =>
+  angle < 0
+    ? (((angle % (2 * Math.PI)) + 2 * Math.PI) as Radians)
+    : ((angle % (2 * Math.PI)) as Radians);
 
 /**
```

## Item 193

Commit subject: refactor(jwt): reduce the size of the code generated by minification (#4480)
File: `src/utils/jwt/jwt.ts` (honojs/hono)

```diff
diff --git a/src/utils/jwt/jwt.ts b/src/utils/jwt/jwt.ts
index 1206817..3479e41 100644
--- a/src/utils/jwt/jwt.ts
+++ b/src/utils/jwt/jwt.ts
@@ -98,8 +98,4 @@ type StrictVerifyOptions = {
 }
 
-type StrictVerifyOptionsWithAlg = {
-  alg: SignatureAlgorithm
-} & StrictVerifyOptions
-
 export const verify = async (
   token: string,
@@ -107,13 +103,12 @@ export const verify = async (
   algOrOptions?: SignatureAlgorithm | VerifyOptionsWithAlg
 ): Promise<JWTPayload> => {
-  const optsIn = typeof algOrOptions === 'string' ? { alg: algOrOptions } : algOrOptions || {}
-  const opts: StrictVerifyOptionsWithAlg = {
-    alg: optsIn.alg ?? 'HS256',
-    iss: optsIn.iss,
-    nbf: optsIn.nbf ?? true,
-    exp: optsIn.exp ?? true,
-    iat: optsIn.iat ?? true,
-    aud: optsIn.aud,
-  }
+  const {
+    alg = 'HS256',
+    iss,
+    nbf = true,
+    exp = true,
+    iat = true,
+    aud,
+  } = typeof algOrOptions === 'string' ? { alg: algOrOptions } : algOrOptions || {}
 
   const tokenParts = token.split('.')
@@ -127,49 +122,40 @@ export const verify = async (
   }
   const now = (Date.now() / 1000) | 0
-  if (opts.nbf && payload.nbf && payload.nbf > now) {
+  if (nbf && payload.nbf && payload.nbf > now) {
     throw new JwtTokenNotBefore(token)
   }
-  if (opts.exp && payload.exp && payload.exp <= now) {
+  if (exp && payload.exp && payload.exp <= now) {
     throw new JwtTokenExpired(token)
   }
-  if (opts.iat && payload.iat && now < payload.iat) {
+  if (iat && payload.iat && now < payload.iat) {
     throw new JwtTokenIssuedAt(now, payload.iat)
   }
-  if (opts.iss) {
+  if (iss) {
     if (!payload.iss) {
-      throw new JwtTokenIssuer(opts.iss, null)
+      throw new JwtTokenIssuer(iss, null)
     }
-    if (typeof opts.iss === 'string' && payload.iss !== opts.iss) {
-      throw new JwtTokenIssuer(opts.iss, payload.iss)
+    if (typeof iss === 'string' && payload.iss !== iss) {
+      throw new JwtTokenIssuer(iss, payload.iss)
     }
-    if (opts.iss instanceof RegExp && !opts.iss.test(payload.iss)) {
-      throw new JwtTokenIssuer(opts.iss, payload.iss)
+    if (iss instanceof RegExp && !iss.test(payload.iss)) {
+      throw new JwtTokenIssuer(iss, payload.iss)
     }
   }
 
-  if (opts.aud) {
+  if (aud) {
     if (!payload.aud) {
       throw new JwtPayloadRequiresAud(payload)
     }
-  }
 
-  if (payload.aud) {
     const audiences = Array.isArray(payload.aud) ? payload.aud : [payload.aud]
-    const matched = audiences.some((aud): boolean => {
-      if (opts.aud instanceof RegExp && opts.aud.test(aud)) {
-        return true
-      } else if (typeof opts.aud === 'string') {
-        if (aud === opts.aud) {
-          return true
-        }
-      } else if (Array.isArray(opts.aud)) {
-        if (opts.aud.includes(aud)) {
-          return true
-        }
-      }
-      return false
-    })
-    if (opts.aud && !matched) {
-      throw new JwtTokenAudience(opts.aud, payload.aud)
+    const matched = audiences.some((payloadAud): boolean =>
+      aud instanceof RegExp
+        ? aud.test(payloadAud)
+        : typeof aud === 'string'
+        ? payloadAud === aud
+        : Array.isArray(aud) && aud.includes(payloadAud)
+    )
+    if (!matched) {
+      throw new JwtTokenAudience(aud, payload.aud)
     }
   }
@@ -178,5 +164,5 @@ export const verify = async (
   const verified = await verifying(
     publicKey,
-    opts.alg,
+    alg,
     decodeBase64Url(tokenParts[2]),
     utf8Encoder.encode(headerPayload)
```

## Item 194

Commit subject: refactor(examples/react/basic): move the data layer into 'services/posts' with 'api.ts', 'queries.ts', and 'types.ts' and a query factory (#12349)
File: `examples/react/basic/src/index.tsx` (TanStack/query)

```diff
diff --git a/examples/react/basic/src/index.tsx b/examples/react/basic/src/index.tsx
index ec0b0558a..b25274701 100644
--- a/examples/react/basic/src/index.tsx
+++ b/examples/react/basic/src/index.tsx
@@ -5,4 +5,5 @@ import { PersistQueryClientProvider } from '@tanstack/react-query-persist-client
 import { createAsyncStoragePersister } from '@tanstack/query-async-storage-persister'
 import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
+import { postsQueries } from './services/posts/queries'
 
 const queryClient = new QueryClient({
@@ -18,19 +19,6 @@ const persister = createAsyncStoragePersister({
 })
 
-type Post = {
-  id: number
-  title: string
-  body: string
-}
-
 function usePosts() {
-  return useQuery({
-    queryKey: ['posts'],
-    queryFn: async (): Promise<Array<Post>> => {
-      const response = await fetch('https://jsonplaceholder.typicode.com/posts')
-      if (!response.ok) throw new Error('Failed to fetch posts')
-      return await response.json()
-    },
-  })
+  return useQuery(postsQueries.list())
 }
 
@@ -62,5 +50,7 @@ function Posts({
                       // We can access the query data here to show bold links for
                       // ones that are cached
-                      queryClient.getQueryData(['post', post.id])
+                      queryClient.getQueryData(
+                        postsQueries.detail(post.id).queryKey,
+                      )
                         ? {
                             fontWeight: 'bold',
@@ -83,17 +73,6 @@ function Posts({
 }
 
-const getPostById = async (id: number): Promise<Post> => {
-  const response = await fetch(
-    `https://jsonplaceholder.typicode.com/posts/${id}`,
-  )
-  if (!response.ok) throw new Error('Failed to fetch post')
-  return await response.json()
-}
-
 function usePost(postId: number) {
-  return useQuery({
-    queryKey: ['post', postId],
-    queryFn: () => getPostById(postId),
-  })
+  return useQuery(postsQueries.detail(postId))
 }
```

## Item 195

Commit subject: refactor: remove unnecessary switches from StagedRenderingController (#95383)
File: `packages/next/src/server/app-render/staged-rendering.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/server/app-render/staged-rendering.ts b/packages/next/src/server/app-render/staged-rendering.ts
index d3f24d3052..a5569e9896 100644
--- a/packages/next/src/server/app-render/staged-rendering.ts
+++ b/packages/next/src/server/app-render/staged-rendering.ts
@@ -185,11 +185,13 @@ export class StagedRenderingController {
   }
 
+  /** Note: only call this if `shouldTrackSyncInterrupt()` returned true */
   syncInterruptCurrentStageWithReason(reason: Error) {
-    if (this.currentStage === RenderStage.Before) {
-      return
-    }
-
-    // If the render has already been abandoned, there's nothing to interrupt.
-    if (this.currentStage === RenderStage.Abandoned) {
+    const { currentStage } = this
+    if (
+      currentStage === RenderStage.Before ||
+      currentStage === RenderStage.Dynamic ||
+      currentStage === RenderStage.Abandoned
+    ) {
+      // Not interruptible. Defensive noop.
       return
     }
@@ -215,33 +217,6 @@ export class StagedRenderingController {
     // we need to advance to the Dynamic stage and capture the interruption reason.
     // (in dev, this will be the restarted render)
-    switch (this.currentStage) {
-      case RenderStage.ShellEarlyStatic:
-      case RenderStage.ShellStatic:
-      case RenderStage.EarlyStatic:
-      case RenderStage.Static:
-      case RenderStage.ShellEarlyRuntime:
-      case RenderStage.EarlyRuntime: {
-        // EarlyRuntime is for runtime-prefetchable segments. Sync IO here
-        // means the prefetch would be aborted too early.
-        this.syncInterruptReason = reason
-        this.advanceStage(RenderStage.Dynamic)
-        return
-      }
-      case RenderStage.ShellRuntime:
-      case RenderStage.Runtime: {
-        // `shouldTrackSyncInterrupt` returns false for [Shell]Runtime, so we should
-        // never get here. Defensive no-op.
-        break
-      }
-      case RenderStage.Dynamic: {
-        // `shouldTrackSyncInterrupt` returns false for Dynamic, so we should
-        // never get here. Defensive no-op.
-
-        break
-      }
-      default: {
-        this.currentStage satisfies never
-      }
-    }
+    this.syncInterruptReason = reason
+    this.advanceStage(RenderStage.Dynamic)
   }
 
@@ -276,38 +251,28 @@ export class StagedRenderingController {
 
     const { currentStage } = this
-    switch (currentStage) {
-      case RenderStage.Before: {
-        throw new InvariantError(
-          "A render that hasn't started yet cannot be abandoned"
-        )
-      }
-      case RenderStage.ShellEarlyStatic:
-      case RenderStage.EarlyStatic:
-      case RenderStage.ShellStatic:
-      case RenderStage.Static:
-      case RenderStage.ShellEarlyRuntime:
-      case RenderStage.EarlyRuntime:
-      case RenderStage.ShellRuntime:
-      case RenderStage.Runtime: {
-        // Resolve all stages after the current one, up to runtime (excluding dynamic)
-        const nextStageIx = RENDER_STAGE_ADVANCE_ORDER.indexOf(currentStage) + 1
-        const dynamicStageIx = RENDER_STAGE_ADVANCE_ORDER.indexOf(
-          RenderStage.Dynamic
-        )
-        for (let i = nextStageIx; i < dynamicStageIx; i++) {
-          this.resolveStage(RENDER_STAGE_ADVANCE_ORDER[i])
-        }
-
-        this.currentStage = RenderStage.Abandoned
-        break
-      }
-      case RenderStage.Dynamic:
-      case RenderStage.Abandoned: {
-        break
-      }
-      default: {
-        currentStage satisfies never
-      }
+
+    if (currentStage === RenderStage.Before) {
+      throw new InvariantError(
+        "A render that hasn't started yet cannot be abandoned"
+      )
+    }
+    if (
+      currentStage === RenderStage.Dynamic ||
+      currentStage === RenderStage.Abandoned
+    ) {
+      // We shouldn't ever trigger an abandon in these. Defensive noop.
+      return
+    }
+
+    // Resolve all stages after the current one, up to runtime (excluding dynamic)
+    const nextStageIx = RENDER_STAGE_ADVANCE_ORDER.indexOf(currentStage) + 1
+    const dynamicStageIx = RENDER_STAGE_ADVANCE_ORDER.indexOf(
+      RenderStage.Dynamic
+    )
+    for (let i = nextStageIx; i < dynamicStageIx; i++) {
+      this.resolveStage(RENDER_STAGE_ADVANCE_ORDER[i])
     }
+
+    this.currentStage = RenderStage.Abandoned
   }
 
@@ -318,41 +283,29 @@ export class StagedRenderingController {
       )
     }
+    const { currentStage } = this
+
+    if (
+      currentStage === RenderStage.Dynamic ||
+      currentStage === RenderStage.Abandoned
+    ) {
+      // Terminal stages, nowhere left to advance.
+      return
+    }
+
     // If we're already at the target stage or beyond, do nothing.
-    // (this can happen e.g. if sync IO advanced us to the dynamic stage)
-    if (targetStage <= this.currentStage) {
+    if (targetStage <= currentStage) {
       return
     }
 
-    const { currentStage } = this
     this.currentStage = targetStage
 
-    switch (currentStage) {
-      case RenderStage.Before:
-      case RenderStage.ShellEarlyStatic:
-      case RenderStage.EarlyStatic:
-      case RenderStage.ShellStatic:
-      case RenderStage.Static:
-      case RenderStage.ShellEarlyRuntime:
-      case RenderStage.EarlyRuntime:
-      case RenderStage.ShellRuntime:
-      case RenderStage.Runtime: {
-        // Resolve all stages between the current stage and the target.
-        const nextStageIx =
-          currentStage === RenderStage.Before
-            ? 0
-            : RENDER_STAGE_ADVANCE_ORDER.indexOf(currentStage) + 1
(diff cut at 160 lines)
```

## Item 196

Commit subject: refactor: decouple radio button selection from `.buttonList` wrapper (#9528)
File: `packages/excalidraw/components/FontPicker/FontPicker.tsx` (excalidraw/excalidraw)

```diff
diff --git a/packages/excalidraw/components/FontPicker/FontPicker.tsx b/packages/excalidraw/components/FontPicker/FontPicker.tsx
index 546e1fa..118c6fa 100644
--- a/packages/excalidraw/components/FontPicker/FontPicker.tsx
+++ b/packages/excalidraw/components/FontPicker/FontPicker.tsx
@@ -7,5 +7,5 @@ import type { FontFamilyValues } from "@excalidraw/element/types";
 
 import { t } from "../../i18n";
-import { ButtonIconSelect } from "../ButtonIconSelect";
+import { RadioSelection } from "../RadioSelection";
 import { ButtonSeparator } from "../ButtonSeparator";
 import {
@@ -83,10 +83,12 @@ export const FontPicker = React.memo(
     return (
       <div role="dialog" aria-modal="true" className="FontPicker__container">
-        <ButtonIconSelect<FontFamilyValues | false>
-          type="button"
-          options={defaultFonts}
-          value={selectedFontFamily}
-          onClick={onSelectCallback}
-        />
+        <div className="buttonList">
+          <RadioSelection<FontFamilyValues | false>
+            type="button"
+            options={defaultFonts}
+            value={selectedFontFamily}
+            onClick={onSelectCallback}
+          />
+        </div>
         <ButtonSeparator />
         <Popover.Root open={isOpened} onOpenChange={onPopupChange}>
```

## Item 197

Commit subject: refactor(examples/react/suspense): prefetch the projects in the click handler instead of inside the 'setShowProjects' updater (#12056)
File: `examples/react/suspense/src/index.tsx` (TanStack/query)

```diff
diff --git a/examples/react/suspense/src/index.tsx b/examples/react/suspense/src/index.tsx
index 8a38ee328..5311a1a9d 100755
--- a/examples/react/suspense/src/index.tsx
+++ b/examples/react/suspense/src/index.tsx
@@ -44,10 +44,8 @@ function Example() {
       <Button
         onClick={() => {
-          setShowProjects((old) => {
-            if (!old) {
-              queryClient.query(projectsQueryOptions).catch(noop)
-            }
-            return !old
-          })
+          if (!showProjects) {
+            queryClient.query(projectsQueryOptions).catch(noop)
+          }
+          setShowProjects((old) => !old)
         }}
       >
```

## Item 198

Commit subject: refactor: include optional `bundledDev` in `DevEnvironment` instead of having a separate FBM `DevEnvironment` (#22587)
File: `packages/vite/src/node/server/middlewares/triggerLazyBundling.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/server/middlewares/triggerLazyBundling.ts b/packages/vite/src/node/server/middlewares/triggerLazyBundling.ts
index c1dc7bc7..18235b01 100644
--- a/packages/vite/src/node/server/middlewares/triggerLazyBundling.ts
+++ b/packages/vite/src/node/server/middlewares/triggerLazyBundling.ts
@@ -1,14 +1,10 @@
 import type { Connect } from '#dep-types/connect'
 import type { ViteDevServer } from '..'
-import { FullBundleDevEnvironment } from '../environments/fullBundleEnvironment'
 
 export function triggerLazyBundlingMiddleware(
   server: ViteDevServer,
 ): Connect.NextHandleFunction {
-  const environment =
-    server.environments.client instanceof FullBundleDevEnvironment
-      ? server.environments.client
-      : undefined
-  if (!environment) {
+  const bundledDev = server.environments.client.bundledDev
+  if (!bundledDev) {
     throw new Error(
       'triggerLazyBundlingMiddleware can only be used for fullBundleMode',
@@ -31,5 +27,5 @@ export function triggerLazyBundlingMiddleware(
     const moduleId = params.get('id')
     const clientId = params.get('clientId')
-    const code = await environment.triggerLazyBundling(moduleId, clientId)
+    const code = await bundledDev.triggerLazyBundling(moduleId, clientId)
     if (code == null) {
       return next()
```

## Item 199

Commit subject: 💄 Refactor opinions section with interactive tabs and new logos (#15458)
File: `docs/en/docs/js/custom.js` (fastapi/fastapi)

```diff
diff --git a/docs/en/docs/js/custom.js b/docs/en/docs/js/custom.js
index 311995d7..a4db853f 100644
--- a/docs/en/docs/js/custom.js
+++ b/docs/en/docs/js/custom.js
@@ -202,4 +202,41 @@ function openLinksInNewTab() {
 }
 
+function setupOpinionsTabs() {
+    const root = document.querySelector('.fastapi-opinions');
+    if (!root) return;
+    const tabs = Array.from(root.querySelectorAll('[role="tab"]'));
+    const panels = Array.from(root.querySelectorAll('[role="tabpanel"]'));
+    if (!tabs.length) return;
+
+    function activate(tab, focus) {
+        tabs.forEach(t => {
+            const selected = t === tab;
+            t.setAttribute('aria-selected', selected ? 'true' : 'false');
+            t.setAttribute('tabindex', selected ? '0' : '-1');
+        });
+        const targetId = tab.getAttribute('aria-controls');
+        panels.forEach(p => {
+            if (p.id === targetId) p.removeAttribute('hidden');
+            else p.setAttribute('hidden', '');
+        });
+        if (focus) tab.focus();
+    }
+
+    tabs.forEach((tab, i) => {
+        tab.addEventListener('click', () => activate(tab, false));
+        tab.addEventListener('keydown', (e) => {
+            let next = null;
+            if (e.key === 'ArrowRight') next = tabs[(i + 1) % tabs.length];
+            else if (e.key === 'ArrowLeft') next = tabs[(i - 1 + tabs.length) % tabs.length];
+            else if (e.key === 'Home') next = tabs[0];
+            else if (e.key === 'End') next = tabs[tabs.length - 1];
+            if (next) {
+                e.preventDefault();
+                activate(next, true);
+            }
+        });
+    });
+}
+
 async function main() {
     setupTermynal();
@@ -207,4 +244,5 @@ async function main() {
     handleSponsorImages();
     openLinksInNewTab();
+    setupOpinionsTabs();
 }
 document$.subscribe(() => {
```

## Item 200

Commit subject: Clean up some root discovery in prek scripts (#57290)
File: `scripts/ci/prek/boring_cyborg.py` (apache/airflow)

```diff
diff --git a/scripts/ci/prek/boring_cyborg.py b/scripts/ci/prek/boring_cyborg.py
index d742d66ad4..954f5a6773 100755
--- a/scripts/ci/prek/boring_cyborg.py
+++ b/scripts/ci/prek/boring_cyborg.py
@@ -30,4 +30,5 @@ from pathlib import Path
 
 import yaml
+from common_prek_utils import AIRFLOW_ROOT_PATH
 from termcolor import colored
 
@@ -40,6 +41,5 @@ if __name__ not in ("__main__", "__mp_main__"):
 CONFIG_KEY = "labelPRBasedOnFilePath"
 
-repo_root = Path(__file__).parents[3]
-cyborg_config_path = repo_root / ".github" / "boring-cyborg.yml"
+cyborg_config_path = AIRFLOW_ROOT_PATH / ".github" / "boring-cyborg.yml"
 cyborg_config = yaml.safe_load(cyborg_config_path.read_text())
 if CONFIG_KEY not in cyborg_config:
@@ -51,5 +51,5 @@ for label, patterns in cyborg_config[CONFIG_KEY].items():
     for pattern in patterns:
         try:
-            next(Path(repo_root).glob(pattern))
+            next(Path(AIRFLOW_ROOT_PATH).glob(pattern))
             continue
         except StopIteration:
@@ -61,5 +61,5 @@ for label, patterns in cyborg_config[CONFIG_KEY].items():
 # Check for missing providers
 EXCEPTIONS = ["edge3"]
-providers_root = repo_root / "providers"
+providers_root = AIRFLOW_ROOT_PATH / "providers"
 for p in providers_root.glob("**/provider.yaml"):
     provider_name = str(p.parent.relative_to(providers_root)).replace("/", "-")
@@ -72,5 +72,5 @@ for p in providers_root.glob("**/provider.yaml"):
 # Check for missing translations
 EXCEPTIONS = ["en"]
-for p in repo_root.glob("airflow-core/src/airflow/ui/public/i18n/locales/*"):
+for p in AIRFLOW_ROOT_PATH.glob("airflow-core/src/airflow/ui/public/i18n/locales/*"):
     if p.is_dir():
         lang_id = p.name
```
