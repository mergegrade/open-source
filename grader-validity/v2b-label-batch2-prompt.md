# V2b labels, batch 2: 40 'refactor' file changes

You are reviewing commits from open-source projects. For each item below, read the commit subject and the diff of one file, then decide:

**Is this a change that keeps the program's behaviour and aims at clearer or simpler code?**

- Answer **Y** if the change is a behaviour-preserving restructuring, renaming, simplification, deduplication or clean-up of this file.
- Answer **N** if it adds or removes a feature, fixes a bug, changes output, API or behaviour, or is mainly something else (dependency bump, formatting only, moving code to another file without improving it).
- Judge only from what you see. If the diff is cut, judge from the visible part.

Reply with a table only: `| item | Y/N | one-line reason |`, one row per item, all 40 rows. Use the item numbers as written.

## Item 41

Commit subject: refactor: clean up radix rule internals (#21015)
File: `lib/rules/radix.js` (eslint/eslint)

```diff
diff --git a/lib/rules/radix.js b/lib/rules/radix.js
index f35ccff..331e605 100644
--- a/lib/rules/radix.js
+++ b/lib/rules/radix.js
@@ -117,46 +117,37 @@ module.exports = {
 			const args = node.arguments;
 
-			switch (args.length) {
-				case 0:
-					context.report({
-						node,
-						messageId: "missingParameters",
-					});
-					break;
-
-				case 1:
-					context.report({
-						node,
-						messageId: "missingRadix",
-						suggest: [
-							{
-								messageId: "addRadixParameter10",
-								fix(fixer) {
-									const tokens = sourceCode.getTokens(node);
-									const lastToken = tokens.at(-1); // Parenthesis.
-									const secondToLastToken = tokens.at(-2); // May or may not be a comma.
-									const hasTrailingComma =
-										secondToLastToken.type ===
-											"Punctuator" &&
-										secondToLastToken.value === ",";
-
-									return fixer.insertTextBefore(
-										lastToken,
-										hasTrailingComma ? " 10," : ", 10",
-									);
-								},
+			if (args.length === 0) {
+				context.report({
+					node,
+					messageId: "missingParameters",
+				});
+			} else if (args.length === 1) {
+				context.report({
+					node,
+					messageId: "missingRadix",
+					suggest: [
+						{
+							messageId: "addRadixParameter10",
+							fix(fixer) {
+								const lastToken = sourceCode.getLastToken(node);
+								const prevToken =
+									sourceCode.getTokenBefore(lastToken);
+
+								const hasTrailingComma =
+									astUtils.isCommaToken(prevToken);
+
+								return fixer.insertTextBefore(
+									lastToken,
+									hasTrailingComma ? " 10," : ", 10",
+								);
 							},
-						],
-					});
-					break;
-
-				default:
-					if (!isValidRadix(args[1], sourceCode)) {
-						context.report({
-							node,
-							messageId: "invalidRadix",
-						});
-					}
-					break;
+						},
+					],
+				});
+			} else if (!isValidRadix(args[1], sourceCode)) {
+				context.report({
+					node,
+					messageId: "invalidRadix",
+				});
 			}
 		}
```

## Item 42

Commit subject: refactor(sql-lane): remove public CodecTypesOverride generic from sql()
File: `packages/2-sql/4-lanes/sql-lane/src/sql/builder.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/4-lanes/sql-lane/src/sql/builder.ts b/packages/2-sql/4-lanes/sql-lane/src/sql/builder.ts
index 7980fa58e3..4888e0ed30 100644
--- a/packages/2-sql/4-lanes/sql-lane/src/sql/builder.ts
+++ b/packages/2-sql/4-lanes/sql-lane/src/sql/builder.ts
@@ -21,8 +21,4 @@ export function sql<
   TContract extends SqlContract<SqlStorage>,
   TTypeMaps = ExtractTypeMapsFromContract<TContract>,
-  CodecTypesOverride extends Record<string, { readonly output: unknown }> = ResolveCodecTypes<
-    TContract,
-    TTypeMaps
-  >,
 >(
   options: SqlBuilderOptions<TContract>,
@@ -30,8 +26,8 @@ export function sql<
   TContract,
   unknown,
-  CodecTypesOverride,
+  ResolveCodecTypes<TContract, TTypeMaps>,
   ResolveOperationTypes<TContract, TTypeMaps>
 > {
-  type CodecTypes = CodecTypesOverride;
+  type CodecTypes = ResolveCodecTypes<TContract, TTypeMaps>;
   type Operations = ResolveOperationTypes<TContract, TTypeMaps>;
   const builder = new SelectBuilderImpl<TContract, unknown, CodecTypes, Record<string, never>>(
```

## Item 43

Commit subject: refactor: remove `defaultProps` (#9035)
File: `packages/excalidraw/components/ToolButton.tsx` (excalidraw/excalidraw)

```diff
diff --git a/packages/excalidraw/components/ToolButton.tsx b/packages/excalidraw/components/ToolButton.tsx
index 30014d4..09b0b6c 100644
--- a/packages/excalidraw/components/ToolButton.tsx
+++ b/packages/excalidraw/components/ToolButton.tsx
@@ -56,145 +56,151 @@ type ToolButtonProps =
     });
 
-export const ToolButton = React.forwardRef((props: ToolButtonProps, ref) => {
-  const { id: excalId } = useExcalidrawContainer();
-  const innerRef = React.useRef(null);
-  React.useImperativeHandle(ref, () => innerRef.current);
-  const sizeCn = `ToolIcon_size_${props.size}`;
+export const ToolButton = React.forwardRef(
+  (
+    {
+      size = "medium",
+      visible = true,
+      className = "",
+      ...props
+    }: ToolButtonProps,
+    ref,
+  ) => {
+    const { id: excalId } = useExcalidrawContainer();
+    const innerRef = React.useRef(null);
+    React.useImperativeHandle(ref, () => innerRef.current);
+    const sizeCn = `ToolIcon_size_${size}`;
 
-  const [isLoading, setIsLoading] = useState(false);
+    const [isLoading, setIsLoading] = useState(false);
 
-  const isMountedRef = useRef(true);
+    const isMountedRef = useRef(true);
 
-  const onClick = async (event: React.MouseEvent) => {
-    const ret = "onClick" in props && props.onClick?.(event);
+    const onClick = async (event: React.MouseEvent) => {
+      const ret = "onClick" in props && props.onClick?.(event);
 
-    if (isPromiseLike(ret)) {
-      try {
-        setIsLoading(true);
-        await ret;
-      } catch (error: any) {
-        if (!(error instanceof AbortError)) {
-          throw error;
-        } else {
-          console.warn(error);
-        }
-      } finally {
-        if (isMountedRef.current) {
-          setIsLoading(false);
+      if (isPromiseLike(ret)) {
+        try {
+          setIsLoading(true);
+          await ret;
+        } catch (error: any) {
+          if (!(error instanceof AbortError)) {
+            throw error;
+          } else {
+            console.warn(error);
+          }
+        } finally {
+          if (isMountedRef.current) {
+            setIsLoading(false);
+          }
         }
       }
-    }
-  };
-
-  useEffect(() => {
-    isMountedRef.current = true;
-    return () => {
-      isMountedRef.current = false;
     };
-  }, []);
 
-  const lastPointerTypeRef = useRef<PointerType | null>(null);
+    useEffect(() => {
+      isMountedRef.current = true;
+      return () => {
+        isMountedRef.current = false;
+      };
+    }, []);
+
+    const lastPointerTypeRef = useRef<PointerType | null>(null);
+
+    if (
+      props.type === "button" ||
+      props.type === "icon" ||
+      props.type === "submit"
+    ) {
+      const type = (props.type === "icon" ? "button" : props.type) as
+        | "button"
+        | "submit";
+      return (
+        <button
+          className={clsx(
+            "ToolIcon_type_button",
+            sizeCn,
+            className,
+            visible && !props.hidden
+              ? "ToolIcon_type_button--show"
+              : "ToolIcon_type_button--hide",
+            {
+              ToolIcon: !props.hidden,
+              "ToolIcon--selected": props.selected,
+              "ToolIcon--plain": props.type === "icon",
+            },
+          )}
+          style={props.style}
+          data-testid={props["data-testid"]}
+          hidden={props.hidden}
+          title={props.title}
+          aria-label={props["aria-label"]}
+          type={type}
+          onClick={onClick}
+          ref={innerRef}
+          disabled={isLoading || props.isLoading || !!props.disabled}
+        >
+          {(props.icon || props.label) && (
+            <div
+              className="ToolIcon__icon"
+              aria-hidden="true"
+              aria-disabled={!!props.disabled}
+            >
+              {props.icon || props.label}
+              {props.keyBindingLabel && (
+                <span className="ToolIcon__keybinding">
+                  {props.keyBindingLabel}
+                </span>
+              )}
+              {props.isLoading && <Spinner />}
+            </div>
+          )}
+          {props.showAriaLabel && (
+            <div className="ToolIcon__label">
+              {props["aria-label"]} {isLoading && <Spinner />}
+            </div>
+          )}
+          {props.children}
+        </button>
+      );
+    }
 
-  if (
-    props.type === "button" ||
-    props.type === "icon" ||
-    props.type === "submit"
-  ) {
-    const type = (props.type === "icon" ? "button" : props.type) as
-      | "button"
-      | "submit";
     return (
-      <button
-        className={clsx(
-          "ToolIcon_type_button",
-          sizeCn,
-          props.className,
-          props.visible && !props.hidden
(diff cut at 160 lines)
```

## Item 44

Commit subject: Refactor VaultBackend to centralize secret path resolution and fetching logic (#62643)
File: `providers/hashicorp/src/airflow/providers/hashicorp/secrets/vault.py` (apache/airflow)

```diff
diff --git a/providers/hashicorp/src/airflow/providers/hashicorp/secrets/vault.py b/providers/hashicorp/src/airflow/providers/hashicorp/secrets/vault.py
index b60e623851..3459314bf7 100644
--- a/providers/hashicorp/src/airflow/providers/hashicorp/secrets/vault.py
+++ b/providers/hashicorp/src/airflow/providers/hashicorp/secrets/vault.py
@@ -174,21 +174,28 @@ class VaultBackend(BaseSecretsBackend, LoggingMixin):
         return "", secret_path
 
-    def get_response(self, conn_id: str) -> dict | None:
-        """
-        Get data from Vault.
+    def _get_secret_with_base(self, base_path: str | None, key: str) -> dict | None:
+        """Resolve mount and base path, then fetch the secret from Vault."""
+        mount_point, key_part = self._parse_path(key)
 
-        :return: The data from the Vault path if exists
-        """
-        mount_point, conn_key = self._parse_path(conn_id)
-        if self.connections_path is None or conn_key is None:
+        if base_path is None or key_part is None:
             return None
-        if self.connections_path == "":
-            secret_path = conn_key
+
+        if base_path == "":
+            secret_path = key_part
         else:
-            secret_path = self.build_path(self.connections_path, conn_key)
+            secret_path = self.build_path(base_path, key_part)
+
         return self.vault_client.get_secret(
             secret_path=(mount_point + "/" if mount_point else "") + secret_path
         )
 
+    def get_response(self, conn_id: str) -> dict | None:
+        """
+        Get data from Vault.
+
+        :return: The data from the Vault path if exists
+        """
+        return self._get_secret_with_base(self.connections_path, conn_id)
+
     # Make sure connection is imported this way for type checking, otherwise when importing
     # the backend it will get a circular dependency and fail
@@ -226,14 +233,6 @@ class VaultBackend(BaseSecretsBackend, LoggingMixin):
         :return: Variable Value retrieved from the vault
         """
-        mount_point, variable_key = self._parse_path(key)
-        if self.variables_path is None or variable_key is None:
-            return None
-        if self.variables_path == "":
-            secret_path = variable_key
-        else:
-            secret_path = self.build_path(self.variables_path, variable_key)
-        response = self.vault_client.get_secret(
-            secret_path=(mount_point + "/" if mount_point else "") + secret_path
-        )
+        response = self._get_secret_with_base(self.variables_path, key)
+
         if not response:
             return None
@@ -251,14 +250,5 @@ class VaultBackend(BaseSecretsBackend, LoggingMixin):
         :return: Configuration Option Value retrieved from the vault
         """
-        mount_point, config_key = self._parse_path(key)
-        if self.config_path is None or config_key is None:
-            return None
-        if self.config_path == "":
-            secret_path = config_key
-        else:
-            secret_path = self.build_path(self.config_path, config_key)
-        response = self.vault_client.get_secret(
-            secret_path=(mount_point + "/" if mount_point else "") + secret_path
-        )
+        response = self._get_secret_with_base(self.config_path, key)
         if not response:
             return None
```

## Item 45

Commit subject: refactor(sql-orm-client): type resolveThrough on the validated contract shape
File: `packages/3-extensions/sql-orm-client/src/collection-contract.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/sql-orm-client/src/collection-contract.ts b/packages/3-extensions/sql-orm-client/src/collection-contract.ts
index c1ede014f5..93909cd3d3 100644
--- a/packages/3-extensions/sql-orm-client/src/collection-contract.ts
+++ b/packages/3-extensions/sql-orm-client/src/collection-contract.ts
@@ -7,5 +7,4 @@ import {
 } from '@prisma-next/contract/types';
 import type { SqlStorage, StorageTable } from '@prisma-next/sql-contract/types';
-import { castAs } from '@prisma-next/utils/casts';
 import {
   resolveDomainModelForContract,
@@ -297,37 +296,17 @@ export function resolveIncludeRelation(
 function resolveThrough(
   contract: Contract<SqlStorage>,
-  raw:
-    | {
-        table?: unknown;
-        namespaceId?: unknown;
-        parentColumns?: unknown;
-        childColumns?: unknown;
-        targetColumns?: unknown;
-      }
-    | undefined,
+  through: ContractRelationThrough | undefined,
 ): ResolvedThrough | undefined {
-  if (!raw) return undefined;
-  const { table, namespaceId, parentColumns, childColumns, targetColumns } = raw;
-  if (
-    typeof table !== 'string' ||
-    typeof namespaceId !== 'string' ||
-    !Array.isArray(parentColumns) ||
-    !Array.isArray(childColumns) ||
-    !Array.isArray(targetColumns)
-  ) {
-    return undefined;
-  }
+  if (!through) return undefined;
+  const { table, namespaceId, parentColumns, childColumns, targetColumns } = through;
 
-  const fkColumnSet = new Set<string>([
-    ...castAs<readonly string[]>(parentColumns),
-    ...castAs<readonly string[]>(childColumns),
-  ]);
   const junctionTable = contract.storage.namespaces[namespaceId]?.entries.table[table];
+  if (!junctionTable) return undefined;
+
+  const fkColumnSet = new Set<string>([...parentColumns, ...childColumns]);
   const requiredPayloadColumns: string[] = [];
-  if (junctionTable) {
-    for (const [colName, col] of Object.entries(junctionTable.columns)) {
-      if (!fkColumnSet.has(colName) && !col.nullable && col.default === undefined) {
-        requiredPayloadColumns.push(colName);
-      }
+  for (const [colName, col] of Object.entries(junctionTable.columns)) {
+    if (!fkColumnSet.has(colName) && !col.nullable && col.default === undefined) {
+      requiredPayloadColumns.push(colName);
     }
   }
@@ -336,7 +315,7 @@ function resolveThrough(
     table,
     namespaceId,
-    parentColumns: castAs<readonly string[]>(parentColumns),
-    childColumns: castAs<readonly string[]>(childColumns),
-    targetColumns: castAs<readonly string[]>(targetColumns),
+    parentColumns,
+    childColumns,
+    targetColumns,
     requiredPayloadColumns,
   };
@@ -368,11 +347,5 @@ export function resolveModelRelations(
       cardinality?: unknown;
       on?: { localFields?: unknown; targetFields?: unknown };
-      through?: {
-        table?: unknown;
-        namespaceId?: unknown;
-        parentColumns?: unknown;
-        childColumns?: unknown;
-        targetColumns?: unknown;
-      };
+      through?: ContractRelationThrough;
     };
     const localFields = rel.on?.localFields;
```

## Item 46

Commit subject: refactor(cli): drop draft handling from migration commands; rehash on apply
File: `packages/1-framework/3-tooling/cli/src/utils/command-helpers.ts` (prisma/prisma)

```diff
diff --git a/packages/1-framework/3-tooling/cli/src/utils/command-helpers.ts b/packages/1-framework/3-tooling/cli/src/utils/command-helpers.ts
index f402a28d7c..a945af7754 100644
--- a/packages/1-framework/3-tooling/cli/src/utils/command-helpers.ts
+++ b/packages/1-framework/3-tooling/cli/src/utils/command-helpers.ts
@@ -5,10 +5,5 @@ import type { PathDecision } from '@prisma-next/migration-tools/dag';
 import { reconstructGraph } from '@prisma-next/migration-tools/dag';
 import { readMigrationsDir } from '@prisma-next/migration-tools/io';
-import type {
-  AttestedMigrationBundle,
-  DraftMigrationBundle,
-  MigrationGraph,
-} from '@prisma-next/migration-tools/types';
-import { isAttested, isDraft } from '@prisma-next/migration-tools/types';
+import type { MigrationBundle, MigrationGraph } from '@prisma-next/migration-tools/types';
 import { ifDefined } from '@prisma-next/utils/defined';
 import type { Command } from 'commander';
@@ -151,14 +146,15 @@ export function getTargetMigrations(target: ControlTargetDescriptor<string, stri
 
 /**
- * Reads the migrations directory, filters to attested bundles, and builds
- * the migration graph. Throws on I/O or graph errors — callers handle
- * error mapping.
+ * Reads the migrations directory and builds the migration graph from all
+ * bundles. Throws on I/O or graph errors — callers handle error mapping.
+ *
+ * Every on-disk bundle is content-addressed (`migrationId` is always a
+ * string); there is no draft state to filter out.
  */
 export async function loadMigrationBundles(migrationsDir: string): Promise<{
-  bundles: readonly AttestedMigrationBundle[];
+  bundles: readonly MigrationBundle[];
   graph: MigrationGraph;
 }> {
-  const allBundles = await readMigrationsDir(migrationsDir);
-  const bundles = allBundles.filter(isAttested);
+  const bundles = await readMigrationsDir(migrationsDir);
   const graph = reconstructGraph(bundles);
   return { bundles, graph };
@@ -166,15 +162,15 @@ export async function loadMigrationBundles(migrationsDir: string): Promise<{
 
 export interface MigrationBundleSet {
-  readonly attested: readonly AttestedMigrationBundle[];
-  readonly drafts: readonly DraftMigrationBundle[];
+  readonly bundles: readonly MigrationBundle[];
   readonly graph: MigrationGraph;
 }
 
+/**
+ * Alias of `loadMigrationBundles` retained for naming-clarity in commands
+ * that previously needed both attested and draft splits. With the
+ * collapse of the draft state, both helpers do the same thing.
+ */
 export async function loadAllBundles(migrationsDir: string): Promise<MigrationBundleSet> {
-  const all = await readMigrationsDir(migrationsDir);
-  const attested = all.filter(isAttested);
-  const drafts = all.filter(isDraft);
-  const graph = reconstructGraph(attested);
-  return { attested, drafts, graph };
+  return loadMigrationBundles(migrationsDir);
 }
```

## Item 47

Commit subject: refactor(examples/react/{auto-refetching,playground}): move the data layer into 'services/todos' with query and mutation factories (#12354)
File: `examples/react/auto-refetching/src/pages/index.tsx` (TanStack/query)

```diff
diff --git a/examples/react/auto-refetching/src/pages/index.tsx b/examples/react/auto-refetching/src/pages/index.tsx
index 59b6043f1..69b032fd6 100644
--- a/examples/react/auto-refetching/src/pages/index.tsx
+++ b/examples/react/auto-refetching/src/pages/index.tsx
@@ -3,4 +3,5 @@ import React from 'react'
 import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
 import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
+import { todosMutations, todosQueries } from '../services/todos/queries'
 
 export default function Example() {
@@ -10,10 +11,5 @@ export default function Example() {
 
   const { status, data, error, isFetching } = useQuery({
-    queryKey: ['todos'],
-    queryFn: async (): Promise<Array<string>> => {
-      const response = await fetch('/api/data')
-      if (!response.ok) throw new Error('Failed to fetch todos')
-      return await response.json()
-    },
+    ...todosQueries.list(),
     // Refetch the data every second
     refetchInterval: intervalMs,
@@ -21,17 +17,13 @@ export default function Example() {
 
   const addMutation = useMutation({
-    mutationFn: async (add: string) => {
-      const response = await fetch(`/api/data?add=${add}`)
-      if (!response.ok) throw new Error('Failed to add todo')
-    },
-    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['todos'] }),
+    ...todosMutations.create(),
+    onSuccess: () =>
+      queryClient.invalidateQueries({ queryKey: todosQueries.all() }),
   })
 
   const clearMutation = useMutation({
-    mutationFn: async () => {
-      const response = await fetch(`/api/data?clear=1`)
-      if (!response.ok) throw new Error('Failed to clear todos')
-    },
-    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['todos'] }),
+    ...todosMutations.deleteAll(),
+    onSuccess: () =>
+      queryClient.invalidateQueries({ queryKey: todosQueries.all() }),
   })
```

## Item 48

Commit subject: refactor(target-mongo): move operationClass and label onto OpFactoryCall nodes
File: `packages/3-mongo-target/1-mongo-target/src/core/op-factory-call.ts` (prisma/prisma)

```diff
diff --git a/packages/3-mongo-target/1-mongo-target/src/core/op-factory-call.ts b/packages/3-mongo-target/1-mongo-target/src/core/op-factory-call.ts
index fdcd5760af..ca5b37db43 100644
--- a/packages/3-mongo-target/1-mongo-target/src/core/op-factory-call.ts
+++ b/packages/3-mongo-target/1-mongo-target/src/core/op-factory-call.ts
@@ -29,4 +29,6 @@ export interface OpFactoryCallVisitor<R> {
 abstract class OpFactoryCallNode {
   abstract readonly factory: string;
+  abstract readonly operationClass: MigrationOperationClass;
+  abstract readonly label: string;
   abstract accept<R>(visitor: OpFactoryCallVisitor<R>): R;
 
@@ -36,9 +38,15 @@ abstract class OpFactoryCallNode {
 }
 
+function formatKeys(keys: ReadonlyArray<MongoIndexKey>): string {
+  return keys.map((k) => `${k.field}:${k.direction}`).join(', ');
+}
+
 export class CreateIndexCall extends OpFactoryCallNode {
   readonly factory = 'createIndex' as const;
+  readonly operationClass = 'additive' as const;
   readonly collection: string;
   readonly keys: ReadonlyArray<MongoIndexKey>;
   readonly options: CreateIndexOptions | undefined;
+  readonly label: string;
 
   constructor(
@@ -51,4 +59,5 @@ export class CreateIndexCall extends OpFactoryCallNode {
     this.keys = keys;
     this.options = options;
+    this.label = `Create index on ${collection} (${formatKeys(keys)})`;
     this.freeze();
   }
@@ -61,6 +70,8 @@ export class CreateIndexCall extends OpFactoryCallNode {
 export class DropIndexCall extends OpFactoryCallNode {
   readonly factory = 'dropIndex' as const;
+  readonly operationClass = 'destructive' as const;
   readonly collection: string;
   readonly keys: ReadonlyArray<MongoIndexKey>;
+  readonly label: string;
 
   constructor(collection: string, keys: ReadonlyArray<MongoIndexKey>) {
@@ -68,4 +79,5 @@ export class DropIndexCall extends OpFactoryCallNode {
     this.collection = collection;
     this.keys = keys;
+    this.label = `Drop index on ${collection} (${formatKeys(keys)})`;
     this.freeze();
   }
@@ -78,6 +90,8 @@ export class DropIndexCall extends OpFactoryCallNode {
 export class CreateCollectionCall extends OpFactoryCallNode {
   readonly factory = 'createCollection' as const;
+  readonly operationClass = 'additive' as const;
   readonly collection: string;
   readonly options: CreateCollectionOptions | undefined;
+  readonly label: string;
 
   constructor(collection: string, options?: CreateCollectionOptions) {
@@ -85,4 +99,5 @@ export class CreateCollectionCall extends OpFactoryCallNode {
     this.collection = collection;
     this.options = options;
+    this.label = `Create collection ${collection}`;
     this.freeze();
   }
@@ -95,9 +110,12 @@ export class CreateCollectionCall extends OpFactoryCallNode {
 export class DropCollectionCall extends OpFactoryCallNode {
   readonly factory = 'dropCollection' as const;
+  readonly operationClass = 'destructive' as const;
   readonly collection: string;
+  readonly label: string;
 
   constructor(collection: string) {
     super();
     this.collection = collection;
+    this.label = `Drop collection ${collection}`;
     this.freeze();
   }
@@ -113,4 +131,6 @@ export class CollModCall extends OpFactoryCallNode {
   readonly options: CollModOptions;
   readonly meta: CollModMeta | undefined;
+  readonly operationClass: MigrationOperationClass;
+  readonly label: string;
 
   constructor(collection: string, options: CollModOptions, meta?: CollModMeta) {
@@ -119,4 +139,6 @@ export class CollModCall extends OpFactoryCallNode {
     this.options = options;
     this.meta = meta;
+    this.operationClass = meta?.operationClass ?? 'destructive';
+    this.label = meta?.label ?? `Modify collection ${collection}`;
     this.freeze();
   }
```

## Item 49

Commit subject: refactor(angular-query): use factory for IS_RESTORING default value (#9107)
File: `packages/angular-query-experimental/src/inject-is-restoring.ts` (TanStack/query)

```diff
diff --git a/packages/angular-query-experimental/src/inject-is-restoring.ts b/packages/angular-query-experimental/src/inject-is-restoring.ts
index c57a15fbb..92e50d434 100644
--- a/packages/angular-query-experimental/src/inject-is-restoring.ts
+++ b/packages/angular-query-experimental/src/inject-is-restoring.ts
@@ -3,10 +3,18 @@ import {
   Injector,
   assertInInjectionContext,
-  computed,
   inject,
+  signal,
 } from '@angular/core'
 import type { Provider, Signal } from '@angular/core'
 
-const IS_RESTORING = new InjectionToken<Signal<boolean>>('')
+const IS_RESTORING = new InjectionToken(
+  typeof ngDevMode === 'undefined' || ngDevMode
+    ? 'TANSTACK_QUERY_IS_RESTORING'
+    : '',
+  {
+    // Default value when not provided
+    factory: () => signal(false).asReadonly(),
+  },
+)
 
 /**
@@ -20,19 +28,13 @@ interface InjectIsRestoringOptions {
 
 /**
- * Injects a signal that tracks whether a restore is currently in progress. {@link injectQuery} and friends also check this internally to avoid race conditions between the restore and mounting queries.
+ * Injects a signal that tracks whether a restore is currently in progress. {@link injectQuery} and friends also check this internally to avoid race conditions between the restore and initializing queries.
  * @param options - Options for injectIsRestoring.
  * @returns signal with boolean that indicates whether a restore is in progress.
  * @public
  */
-export function injectIsRestoring(
-  options?: InjectIsRestoringOptions,
-): Signal<boolean> {
+export function injectIsRestoring(options?: InjectIsRestoringOptions) {
   !options?.injector && assertInInjectionContext(injectIsRestoring)
   const injector = options?.injector ?? inject(Injector)
-  return injector.get(
-    IS_RESTORING,
-    computed(() => false),
-    { optional: true },
-  )
+  return injector.get(IS_RESTORING)
 }
```

## Item 50

Commit subject: refactor(ws-client): remove utils re-export (#7635)
File: `packages/ws-client/rollup.config.js` (vitest-dev/vitest)

```diff
diff --git a/packages/ws-client/rollup.config.js b/packages/ws-client/rollup.config.js
index 9b28ec4d..f1fb8a03 100644
--- a/packages/ws-client/rollup.config.js
+++ b/packages/ws-client/rollup.config.js
@@ -2,6 +2,6 @@ import commonjs from '@rollup/plugin-commonjs'
 import json from '@rollup/plugin-json'
 import resolve from '@rollup/plugin-node-resolve'
-import dts from 'rollup-plugin-dts'
 import esbuild from 'rollup-plugin-esbuild'
+import { createDtsUtils } from '../../scripts/build-utils.js'
 
 const entry = ['src/index.ts']
@@ -20,4 +20,6 @@ const external = [
 ]
 
+const dtsUtils = createDtsUtils()
+
 export default () => [
   {
@@ -29,4 +31,5 @@ export default () => [
     external,
     plugins: [
+      ...dtsUtils.isolatedDecl(),
       resolve({
         preferBuiltins: true,
@@ -40,11 +43,12 @@ export default () => [
   },
   {
-    input: ['src/index.ts'],
+    input: dtsUtils.dtsInput('src/index.ts'),
     output: {
-      file: 'dist/index.d.ts',
+      dir: 'dist',
+      entryFileNames: '[name].d.ts',
       format: 'esm',
     },
     external,
-    plugins: [dts()],
+    plugins: dtsUtils.dts(),
   },
 ]
```

## Item 51

Commit subject: ♻️ Refactor internals, simplify Pydantic v2/v1 utils, `create_model_field`, better types for `lenient_issubclass` (#14860)
File: `fastapi/_compat/shared.py` (fastapi/fastapi)

```diff
diff --git a/fastapi/_compat/shared.py b/fastapi/_compat/shared.py
index fdda481b..c009da8f 100644
--- a/fastapi/_compat/shared.py
+++ b/fastapi/_compat/shared.py
@@ -9,4 +9,5 @@ from typing import (
     Annotated,
     Any,
+    TypeVar,
     Union,
 )
@@ -16,5 +17,7 @@ from pydantic import BaseModel
 from pydantic.version import VERSION as PYDANTIC_VERSION
 from starlette.datastructures import UploadFile
-from typing_extensions import get_args, get_origin
+from typing_extensions import TypeGuard, get_args, get_origin
+
+_T = TypeVar("_T")
 
 # Copy from Pydantic: pydantic/_internal/_typing_extra.py
@@ -40,13 +43,11 @@ sequence_annotation_to_type = {
 }
 
-sequence_types = tuple(sequence_annotation_to_type.keys())
-
-Url: type[Any]
+sequence_types: tuple[type[Any], ...] = tuple(sequence_annotation_to_type.keys())
 
 
-# Copy of Pydantic: pydantic/_internal/_utils.py
+# Copy of Pydantic: pydantic/_internal/_utils.py with added TypeGuard
 def lenient_issubclass(
-    cls: Any, class_or_tuple: Union[type[Any], tuple[type[Any], ...], None]
-) -> bool:
+    cls: Any, class_or_tuple: Union[type[_T], tuple[type[_T], ...], None]
+) -> TypeGuard[type[_T]]:
     try:
         return isinstance(cls, type) and issubclass(cls, class_or_tuple)  # type: ignore[arg-type]
@@ -178,14 +179,24 @@ def is_uploadfile_sequence_annotation(annotation: Any) -> bool:
 
 def is_pydantic_v1_model_instance(obj: Any) -> bool:
-    with warnings.catch_warnings():
-        warnings.simplefilter("ignore", UserWarning)
-        from pydantic import v1
+    # TODO: remove this function once the required version of Pydantic fully
+    # removes pydantic.v1
+    try:
+        with warnings.catch_warnings():
+            warnings.simplefilter("ignore", UserWarning)
+            from pydantic import v1
+    except ImportError:  # pragma: no cover
+        return False
     return isinstance(obj, v1.BaseModel)
 
 
 def is_pydantic_v1_model_class(cls: Any) -> bool:
-    with warnings.catch_warnings():
-        warnings.simplefilter("ignore", UserWarning)
-        from pydantic import v1
+    # TODO: remove this function once the required version of Pydantic fully
+    # removes pydantic.v1
+    try:
+        with warnings.catch_warnings():
+            warnings.simplefilter("ignore", UserWarning)
+            from pydantic import v1
+    except ImportError:  # pragma: no cover
+        return False
     return lenient_issubclass(cls, v1.BaseModel)
```

## Item 52

Commit subject: [devtools] refactor segment explorer styles (#80848)
File: `packages/next/src/next-devtools/dev-overlay/components/overview/segment-explorer.tsx` (vercel/next.js)

```diff
diff --git a/packages/next/src/next-devtools/dev-overlay/components/overview/segment-explorer.tsx b/packages/next/src/next-devtools/dev-overlay/components/overview/segment-explorer.tsx
index f7df9f4383..ec8863345f 100644
--- a/packages/next/src/next-devtools/dev-overlay/components/overview/segment-explorer.tsx
+++ b/packages/next/src/next-devtools/dev-overlay/components/overview/segment-explorer.tsx
@@ -1,7 +1,4 @@
-import type { HTMLProps } from 'react'
-import { css } from '../../utils/css'
-import type { DevToolsInfoPropsCore } from '../errors/dev-tools-indicator/dev-tools-info/dev-tools-info'
-import { DevToolsInfo } from '../errors/dev-tools-indicator/dev-tools-info/dev-tools-info'
 import { useSegmentTree, type SegmentTrieNode } from '../../segment-explorer'
+import { css } from '../../utils/css'
 import { cx } from '../../utils/cx'
 
@@ -10,11 +7,6 @@ const isFileNode = (node: SegmentTrieNode) => {
 }
 
-export function PageSegmentTree({
-  tree,
-  isAppRouter,
-}: {
-  tree: SegmentTrieNode
-  isAppRouter: boolean
-}) {
+export function PageSegmentTree({ isAppRouter }: { isAppRouter: boolean }) {
+  const tree = useSegmentTree()
   return (
     <div
@@ -168,24 +160,7 @@ function PageSegmentTreeLayerPresentation({
 }
 
-export function SegmentsExplorer({
-  routerType,
-  ...props
-}: DevToolsInfoPropsCore &
-  HTMLProps<HTMLDivElement> & {
-    routerType: 'app' | 'pages'
-  }) {
-  const tree = useSegmentTree()
-  const isAppRouter = routerType === 'app'
-  return (
-    <DevToolsInfo title="Route Info" {...props}>
-      <PageSegmentTree tree={tree} isAppRouter={isAppRouter} />
-    </DevToolsInfo>
-  )
-}
-
 export const DEV_TOOLS_INFO_RENDER_FILES_STYLES = css`
   .segment-explorer-content {
     font-size: var(--size-14);
-    margin: -12px -8px;
   }
 
@@ -195,5 +170,5 @@ export const DEV_TOOLS_INFO_RENDER_FILES_STYLES = css`
   }
 
-  .segment-explorer-item:nth-child(odd) {
+  .segment-explorer-item:nth-child(even) {
     background-color: var(--color-background-200);
   }
```

## Item 53

Commit subject: Clean up small idiomaticity issues from PR review
File: `packages/2-mongo-family/5-query-builders/query-builder/src/types.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo-family/5-query-builders/query-builder/src/types.ts b/packages/2-mongo-family/5-query-builders/query-builder/src/types.ts
index 8be8efa457..9a2a98d3d8 100644
--- a/packages/2-mongo-family/5-query-builders/query-builder/src/types.ts
+++ b/packages/2-mongo-family/5-query-builders/query-builder/src/types.ts
@@ -1,9 +1,4 @@
 import type { MongoContract } from '@prisma-next/mongo-contract';
-import type {
-  MongoAggAccumulator,
-  MongoAggExpr,
-  MongoFilterExpr,
-} from '@prisma-next/mongo-query-ast/execution';
-import type { MongoValue } from '@prisma-next/mongo-value';
+import type { MongoAggAccumulator, MongoAggExpr } from '@prisma-next/mongo-query-ast/execution';
 
 export interface DocField {
@@ -75,23 +70,4 @@ export type ExtractDocShape<T extends Record<string, TypedAggExpr<DocField>>> =
 export type SortSpec<S extends DocShape> = Partial<Record<keyof S & string, 1 | -1>>;
 
-export type FieldProxy<S extends DocShape> = {
-  readonly [K in keyof S & string]: TypedAggExpr<S[K]>;
-};
-
-export type FilterHandle = {
-  eq(value: MongoValue): MongoFilterExpr;
-  ne(value: MongoValue): MongoFilterExpr;
-  gt(value: MongoValue): MongoFilterExpr;
-  gte(value: MongoValue): MongoFilterExpr;
-  lt(value: MongoValue): MongoFilterExpr;
-  lte(value: MongoValue): MongoFilterExpr;
-  in(values: ReadonlyArray<MongoValue>): MongoFilterExpr;
-  exists(flag?: boolean): MongoFilterExpr;
-};
-
-export type FilterProxy<S extends DocShape> = {
-  readonly [K in keyof S & string]: FilterHandle;
-};
-
 export type ProjectedShape<
   Shape extends DocShape,
```

## Item 54

Commit subject: refactor(examples/react/algolia): inline the 'useAlgolia' hook that only wraps 'useInfiniteQuery' (#12405)
File: `examples/react/algolia/src/SearchResults.tsx` (TanStack/query)

```diff
diff --git a/examples/react/algolia/src/SearchResults.tsx b/examples/react/algolia/src/SearchResults.tsx
index 1fe8c609a..201d84aae 100644
--- a/examples/react/algolia/src/SearchResults.tsx
+++ b/examples/react/algolia/src/SearchResults.tsx
@@ -1,3 +1,4 @@
-import useAlgolia from './useAlgolia'
+import { useInfiniteQuery } from '@tanstack/react-query'
+import { productsQueries } from './services/products/queries'
 
 type Product = {
@@ -21,8 +22,11 @@ export default function SearchResults({ query = '' }: SearchResultsProps) {
     isFetchingNextPage,
     fetchNextPage,
-  } = useAlgolia<Product>({
-    indexName: 'bestbuy',
-    query,
-    hitsPerPage: 5,
+  } = useInfiniteQuery({
+    ...productsQueries.search<Product>({
+      indexName: 'bestbuy',
+      query,
+      hitsPerPage: 5,
+    }),
+    select: (data) => data.pages.flatMap((page) => page.hits),
     staleTime: 30 * 1000, // 30s
     gcTime: 15 * 60 * 1000, // 15m
```

## Item 55

Commit subject: refactor: migrate to new ui endpoint (#50028)
File: `airflow-core/src/airflow/ui/src/pages/Dashboard/Stats/Stats.tsx` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/ui/src/pages/Dashboard/Stats/Stats.tsx b/airflow-core/src/airflow/ui/src/pages/Dashboard/Stats/Stats.tsx
index 92e31370af..a6a3b0958a 100644
--- a/airflow-core/src/airflow/ui/src/pages/Dashboard/Stats/Stats.tsx
+++ b/airflow-core/src/airflow/ui/src/pages/Dashboard/Stats/Stats.tsx
@@ -20,5 +20,5 @@ import { Box, Flex, Heading, HStack } from "@chakra-ui/react";
 import { FiClipboard, FiZap } from "react-icons/fi";
 
-import { useDagServiceGetDags } from "openapi/queries";
+import { useDashboardServiceDagStats } from "openapi/queries";
 
 import { DAGImportErrors } from "./DAGImportErrors";
@@ -27,24 +27,9 @@ import { StatsCard } from "./StatsCard";
 
 export const Stats = () => {
-  const { data: activeDagsData, isLoading: isActiveDagsLoading } = useDagServiceGetDags({
-    paused: false,
-  });
-
-  const { data: failedDagsData, isLoading: isFailedDagsLoading } = useDagServiceGetDags({
-    lastDagRunState: "failed",
-  });
-
-  const { data: queuedDagsData, isLoading: isQueuedDagsLoading } = useDagServiceGetDags({
-    lastDagRunState: "queued",
-  });
-
-  const { data: runningDagsData, isLoading: isRunningDagsLoading } = useDagServiceGetDags({
-    lastDagRunState: "running",
-  });
-
-  const activeDagsCount = activeDagsData?.total_entries ?? 0;
-  const failedDagsCount = failedDagsData?.total_entries ?? 0;
-  const queuedDagsCount = queuedDagsData?.total_entries ?? 0;
-  const runningDagsCount = runningDagsData?.total_entries ?? 0;
+  const { data: statsData, isLoading: isStatsLoading } = useDashboardServiceDagStats();
+  const failedDagsCount = statsData?.failed_dag_count ?? 0;
+  const queuedDagsCount = statsData?.queued_dag_count ?? 0;
+  const runningDagsCount = statsData?.running_dag_count ?? 0;
+  const activeDagsCount = statsData?.active_dag_count ?? 0;
 
   return (
@@ -61,5 +46,5 @@ export const Stats = () => {
           colorScheme="failed"
           count={failedDagsCount}
-          isLoading={isFailedDagsLoading}
+          isLoading={isStatsLoading}
           label="Failed dags"
           link="dags?last_dag_run_state=failed"
@@ -75,5 +60,5 @@ export const Stats = () => {
             colorScheme="queued"
             count={queuedDagsCount}
-            isLoading={isQueuedDagsLoading}
+            isLoading={isStatsLoading}
             label="Queued dags"
             link="dags?last_dag_run_state=queued"
@@ -85,5 +70,5 @@ export const Stats = () => {
           colorScheme="running"
           count={runningDagsCount}
-          isLoading={isRunningDagsLoading}
+          isLoading={isStatsLoading}
           label="Running dags"
           link="dags?last_dag_run_state=running"
@@ -95,5 +80,5 @@ export const Stats = () => {
           count={activeDagsCount}
           icon={<FiZap />}
-          isLoading={isActiveDagsLoading}
+          isLoading={isStatsLoading}
           label="Active dags"
           link="dags?paused=false"
```

## Item 56

Commit subject: refactor: remove `isBuild` check from preAliasPlugin (#19587)
File: `packages/vite/src/node/external.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/external.ts b/packages/vite/src/node/external.ts
index 40e0459c..6da3fefa 100644
--- a/packages/vite/src/node/external.ts
+++ b/packages/vite/src/node/external.ts
@@ -33,22 +33,4 @@ export function shouldExternalize(
 }
 
-const isConfiguredAsExternalCache = new WeakMap<
-  Environment,
-  (id: string, importer?: string) => boolean
->()
-
-export function isConfiguredAsExternal(
-  environment: Environment,
-  id: string,
-  importer?: string,
-): boolean {
-  let isExternal = isConfiguredAsExternalCache.get(environment)
-  if (!isExternal) {
-    isExternal = createIsConfiguredAsExternal(environment)
-    isConfiguredAsExternalCache.set(environment, isExternal)
-  }
-  return isExternal(id, importer)
-}
-
 export function createIsConfiguredAsExternal(
   environment: PartialEnvironment,
```

## Item 57

Commit subject: Simplify serve_logs IPv4/v6 binding (#55716)
File: `airflow-core/src/airflow/utils/serve_logs/core.py` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/utils/serve_logs/core.py b/airflow-core/src/airflow/utils/serve_logs/core.py
index 9f7543d507..f7dcade8d5 100644
--- a/airflow-core/src/airflow/utils/serve_logs/core.py
+++ b/airflow-core/src/airflow/utils/serve_logs/core.py
@@ -43,17 +43,13 @@ def serve_logs(port=None):
     port = port or conf.getint("logging", "WORKER_LOG_SERVER_PORT")
 
-    # If dual stack is available and IPV6_V6ONLY is not enabled on the socket
-    # then when IPV6 is bound to it will also bind to IPV4 automatically
-    if getattr(socket, "has_dualstack_ipv6", lambda: False)():
-        host = "::"  # ASGI uses `::` syntax for IPv6 binding instead of the `[::]` notation used in WSGI, while preserving the `[::]` format in logs
+    if socket.has_dualstack_ipv6():
         serve_log_uri = f"http://[::]:{port}"
     else:
-        host = "0.0.0.0"
-        serve_log_uri = f"http://{host}:{port}"
+        serve_log_uri = f"http://0.0.0.0:{port}"
 
     logger.info("Starting log server on %s", serve_log_uri)
 
     # Use uvicorn directly for ASGI applications
-    uvicorn.run("airflow.utils.serve_logs.log_server:get_app", host=host, port=port, log_level="info")
+    uvicorn.run("airflow.utils.serve_logs.log_server:get_app", host="", port=port, log_level="info")
     # Log serving is I/O bound and has low concurrency, so single process is sufficient
```

## Item 58

Commit subject: refactor: extract ResolveCodecTypes/ResolveOperationTypes utility types
File: `packages/2-sql/4-lanes/sql-lane/src/sql/builder.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/4-lanes/sql-lane/src/sql/builder.ts b/packages/2-sql/4-lanes/sql-lane/src/sql/builder.ts
index 8e1c487fe4..7980fa58e3 100644
--- a/packages/2-sql/4-lanes/sql-lane/src/sql/builder.ts
+++ b/packages/2-sql/4-lanes/sql-lane/src/sql/builder.ts
@@ -1,8 +1,6 @@
 import type {
-  CodecTypesOf,
-  ExtractCodecTypes,
-  ExtractOperationTypes,
   ExtractTypeMapsFromContract,
-  OperationTypesOf,
+  ResolveCodecTypes,
+  ResolveOperationTypes,
   SqlContract,
   SqlStorage,
@@ -23,9 +21,8 @@ export function sql<
   TContract extends SqlContract<SqlStorage>,
   TTypeMaps = ExtractTypeMapsFromContract<TContract>,
-  CodecTypesOverride extends Record<string, { readonly output: unknown }> = [TTypeMaps] extends [
-    never,
-  ]
-    ? ExtractCodecTypes<TContract>
-    : CodecTypesOf<TTypeMaps>,
+  CodecTypesOverride extends Record<string, { readonly output: unknown }> = ResolveCodecTypes<
+    TContract,
+    TTypeMaps
+  >,
 >(
   options: SqlBuilderOptions<TContract>,
@@ -34,10 +31,8 @@ export function sql<
   unknown,
   CodecTypesOverride,
-  [TTypeMaps] extends [never] ? ExtractOperationTypes<TContract> : OperationTypesOf<TTypeMaps>
+  ResolveOperationTypes<TContract, TTypeMaps>
 > {
   type CodecTypes = CodecTypesOverride;
-  type Operations = [TTypeMaps] extends [never]
-    ? ExtractOperationTypes<TContract>
-    : OperationTypesOf<TTypeMaps>;
+  type Operations = ResolveOperationTypes<TContract, TTypeMaps>;
   const builder = new SelectBuilderImpl<TContract, unknown, CodecTypes, Record<string, never>>(
     options,
```

## Item 59

Commit subject: Refactor `patch_task_instance` logic (#51528)
File: `airflow-core/src/airflow/api_fastapi/core_api/services/public/task_instances.py` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/api_fastapi/core_api/services/public/task_instances.py b/airflow-core/src/airflow/api_fastapi/core_api/services/public/task_instances.py
index a99e802278..4a25e07340 100644
--- a/airflow-core/src/airflow/api_fastapi/core_api/services/public/task_instances.py
+++ b/airflow-core/src/airflow/api_fastapi/core_api/services/public/task_instances.py
@@ -95,4 +95,62 @@ def _patch_ti_validate_request(
 
 
+def _patch_task_instance_state(
+    task_id: str,
+    dag_run_id: str,
+    dag: DAG,
+    task_instance_body: BulkTaskInstanceBody | PatchTaskInstanceBody,
+    data: dict,
+    session: Session,
+) -> None:
+    map_index = getattr(task_instance_body, "map_index", None)
+    map_indexes = None if map_index is None else [map_index]
+
+    updated_tis = dag.set_task_instance_state(
+        task_id=task_id,
+        run_id=dag_run_id,
+        map_indexes=map_indexes,
+        state=data["new_state"],
+        upstream=task_instance_body.include_upstream,
+        downstream=task_instance_body.include_downstream,
+        future=task_instance_body.include_future,
+        past=task_instance_body.include_past,
+        commit=True,
+        session=session,
+    )
+    if not updated_tis:
+        raise HTTPException(
+            status.HTTP_409_CONFLICT,
+            f"Task id {task_id} is already in {data['new_state']} state",
+        )
+
+    for ti in updated_tis:
+        try:
+            if data["new_state"] == TaskInstanceState.SUCCESS:
+                get_listener_manager().hook.on_task_instance_success(previous_state=None, task_instance=ti)
+            elif data["new_state"] == TaskInstanceState.FAILED:
+                get_listener_manager().hook.on_task_instance_failed(
+                    previous_state=None,
+                    task_instance=ti,
+                    error=f"TaskInstance's state was manually set to `{TaskInstanceState.FAILED}`.",
+                )
+        except Exception:
+            log.exception("error calling listener")
+
+
+def _patch_task_instance_note(
+    task_instance_body: BulkTaskInstanceBody | PatchTaskInstanceBody,
+    tis: list[TI],
+    user: GetUserDep,
+    update_mask: list[str] | None = Query(None),
+) -> None:
+    for ti in tis:
+        if update_mask or task_instance_body.note is not None:
+            if ti.task_instance_note is None:
+                ti.note = (task_instance_body.note, user.get_id())
+            else:
+                ti.task_instance_note.content = task_instance_body.note
+                ti.task_instance_note.user_id = user.get_id()
+
+
 class BulkTaskInstanceService(BulkService[BulkTaskInstanceBody]):
     """Service for handling bulk operations on task instances."""
@@ -135,53 +193,4 @@ class BulkTaskInstanceService(BulkService[BulkTaskInstanceBody]):
         return task_instances_map, matched_task_keys, not_found_task_keys
 
-    def _patch_task_instance_state(
-        self,
-        dag: DAG,
-        task_instance_body: BulkTaskInstanceBody,
-        data: dict,
-    ) -> None:
-        map_indexes = None if task_instance_body.map_index is None else [task_instance_body.map_index]
-
-        updated_tis = dag.set_task_instance_state(
-            task_id=task_instance_body.task_id,
-            run_id=self.dag_run_id,
-            map_indexes=map_indexes,
-            state=data["new_state"],
-            upstream=task_instance_body.include_upstream,
-            downstream=task_instance_body.include_downstream,
-            future=task_instance_body.include_future,
-            past=task_instance_body.include_past,
-            commit=True,
-            session=self.session,
-        )
-        if not updated_tis:
-            raise HTTPException(
-                status.HTTP_409_CONFLICT,
-                f"Task id {task_instance_body.task_id} is already in {data['new_state']} state",
-            )
-        for ti in updated_tis:
-            try:
-                if data["new_state"] == TaskInstanceState.SUCCESS:
-                    get_listener_manager().hook.on_task_instance_success(
-                        previous_state=None, task_instance=ti
-                    )
-                elif data["new_state"] == TaskInstanceState.FAILED:
-                    get_listener_manager().hook.on_task_instance_failed(
-                        previous_state=None,
-                        task_instance=ti,
-                        error=f"TaskInstance's state was manually set to `{TaskInstanceState.FAILED}`.",
-                    )
-            except Exception:
-                log.exception("error calling listener")
-
-    def _patch_task_instance_note(self, task_instance_body: BulkTaskInstanceBody, tis: list[TI]) -> None:
-        for ti in tis:
-            if task_instance_body.note is not None:
-                if ti.task_instance_note is None:
-                    ti.note = (task_instance_body.note, self.user.get_id())
-                else:
-                    ti.task_instance_note.content = task_instance_body.note
-                    ti.task_instance_note.user_id = self.user.get_id()
-
     def handle_bulk_create(
         self, action: BulkCreateAction[BulkTaskInstanceBody], results: BulkActionResponse
@@ -233,11 +242,16 @@ class BulkTaskInstanceService(BulkService[BulkTaskInstanceBody]):
                 for key, _ in data.items():
                     if key == "new_state":
-                        self._patch_task_instance_state(
+                        _patch_task_instance_state(
+                            task_id=task_instance_body.task_id,
+                            dag_run_id=self.dag_run_id,
                             dag=dag,
                             task_instance_body=task_instance_body,
+                            session=self.session,
                             data=data,
                         )
                     elif key == "note":
-                        self._patch_task_instance_note(task_instance_body=task_instance_body, tis=tis)
+                        _patch_task_instance_note(
+                            task_instance_body=task_instance_body, tis=tis, user=self.user
+                        )
 
                 results.success.append(task_instance_body.task_id)
```

## Item 60

Commit subject: DOC Refactor plot_kmeans_digits.py to use DecisionBoundaryDisplay (#34515)
File: `examples/cluster/plot_kmeans_digits.py` (scikit-learn/scikit-learn)

```diff
diff --git a/examples/cluster/plot_kmeans_digits.py b/examples/cluster/plot_kmeans_digits.py
index 3e7c70b9..dd244e3f 100644
--- a/examples/cluster/plot_kmeans_digits.py
+++ b/examples/cluster/plot_kmeans_digits.py
@@ -156,30 +156,20 @@ print(82 * "_")
 import matplotlib.pyplot as plt
 
+from sklearn.inspection import DecisionBoundaryDisplay
+
 reduced_data = PCA(n_components=2).fit_transform(data)
-kmeans = KMeans(init="k-means++", n_clusters=n_digits, n_init=4)
+kmeans = KMeans(init="k-means++", n_clusters=n_digits, n_init=4, random_state=42)
 kmeans.fit(reduced_data)
 
-# Step size of the mesh. Decrease to increase the quality of the VQ.
-h = 0.02  # point in the mesh [x_min, x_max]x[y_min, y_max].
-
-# Plot the decision boundary. For that, we will assign a color to each
-x_min, x_max = reduced_data[:, 0].min() - 1, reduced_data[:, 0].max() + 1
-y_min, y_max = reduced_data[:, 1].min() - 1, reduced_data[:, 1].max() + 1
-xx, yy = np.meshgrid(np.arange(x_min, x_max, h), np.arange(y_min, y_max, h))
-
-# Obtain labels for each point in mesh. Use last trained model.
-Z = kmeans.predict(np.c_[xx.ravel(), yy.ravel()])
-
-# Put the result into a color plot
-Z = Z.reshape(xx.shape)
-plt.figure(1)
-plt.clf()
-plt.imshow(
-    Z,
-    interpolation="nearest",
-    extent=(xx.min(), xx.max(), yy.min(), yy.max()),
-    cmap=plt.cm.Paired,
-    aspect="auto",
-    origin="lower",
+plt.figure()
+
+DecisionBoundaryDisplay.from_estimator(
+    kmeans,
+    reduced_data,
+    ax=plt.gca(),
+    response_method="predict",
+    alpha=0.8,
+    plot_method="pcolormesh",
+    grid_resolution=1000,
 )
 
@@ -200,6 +190,4 @@ plt.title(
     "Centroids are marked with white cross"
 )
-plt.xlim(x_min, x_max)
-plt.ylim(y_min, y_max)
 plt.xticks(())
 plt.yticks(())
```

## Item 61

Commit subject: refactor(sql-orm-client): migrate runtime code from mappings/top-level relations to domain-level fields
File: `packages/3-extensions/sql-orm-client/src/collection-contract.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/sql-orm-client/src/collection-contract.ts b/packages/3-extensions/sql-orm-client/src/collection-contract.ts
index f5d97a2278..6749b766cf 100644
--- a/packages/3-extensions/sql-orm-client/src/collection-contract.ts
+++ b/packages/3-extensions/sql-orm-client/src/collection-contract.ts
@@ -2,18 +2,69 @@ import type { SqlContract, SqlStorage } from '@prisma-next/sql-contract/types';
 import type { RelationCardinalityTag } from './types';
 
-interface RelationWithOn {
+type ModelStorageFields = Record<string, { column?: string }>;
+type ModelEntry = {
+  storage?: { table?: string; fields?: ModelStorageFields };
+  relations?: Record<string, unknown>;
+  fields?: Record<string, { codecId?: string }>;
+};
+type ModelsMap = Record<string, ModelEntry>;
+
+function modelsOf(contract: SqlContract<SqlStorage>): ModelsMap {
+  return contract.models as ModelsMap;
+}
+
+export function resolveFieldToColumn(
+  contract: SqlContract<SqlStorage>,
+  modelName: string,
+  fieldName: string,
+): string {
+  return modelsOf(contract)[modelName]?.storage?.fields?.[fieldName]?.column ?? fieldName;
+}
+
+export function getFieldToColumnMap(
+  contract: SqlContract<SqlStorage>,
+  modelName: string,
+): Record<string, string> {
+  const storageFields = modelsOf(contract)[modelName]?.storage?.fields ?? {};
+  const result: Record<string, string> = {};
+  for (const [f, s] of Object.entries(storageFields)) {
+    if (s?.column) result[f] = s.column;
+  }
+  return result;
+}
+
+export function getColumnToFieldMap(
+  contract: SqlContract<SqlStorage>,
+  modelName: string,
+): Record<string, string> {
+  const storageFields = modelsOf(contract)[modelName]?.storage?.fields ?? {};
+  const result: Record<string, string> = {};
+  for (const [f, s] of Object.entries(storageFields)) {
+    if (s?.column) result[s.column] = f;
+  }
+  return result;
+}
+
+export function findModelNameForTable(
+  contract: SqlContract<SqlStorage>,
+  tableName: string,
+): string | undefined {
+  for (const [modelName, model] of Object.entries(modelsOf(contract))) {
+    if (model?.storage?.table === tableName) {
+      return modelName;
+    }
+  }
+  return undefined;
+}
+
+interface ResolvedRelation {
   readonly to: string;
   readonly cardinality: RelationCardinalityTag | undefined;
   readonly on: {
-    readonly parentCols: readonly string[];
-    readonly childCols: readonly string[];
+    readonly localFields: readonly string[];
+    readonly targetFields: readonly string[];
   };
 }
 
-interface LegacyRelation {
-  readonly model: string;
-  readonly foreignKey: string;
-}
-
 export interface ResolvedIncludeRelation {
   readonly relatedModelName: string;
@@ -29,44 +80,34 @@ export function resolveIncludeRelation(
   relationName: string,
 ): ResolvedIncludeRelation {
-  const parentTableName = resolveModelTableName(contract, modelName);
-  const relation = resolveContractRelation(contract, parentTableName, relationName);
-  if (relation) {
-    const relatedTableName = resolveModelTableName(contract, relation.to);
-    const parentPkColumn = relation.on.parentCols[0];
-    const fkColumn = relation.on.childCols[0];
-    if (parentPkColumn && fkColumn) {
-      return {
-        relatedModelName: relation.to,
-        relatedTableName,
-        fkColumn,
-        parentPkColumn,
-        cardinality: relation.cardinality,
-      };
-    }
+  const relation = resolveModelRelation(contract, modelName, relationName);
+  if (!relation) {
+    throw new Error(`Relation '${relationName}' not found on model '${modelName}'`);
   }
 
-  const legacy = resolveLegacyModelRelation(contract, modelName, relationName);
-  if (legacy) {
-    const parentTable = contract.storage.tables[parentTableName];
-    const parentPkColumn = parentTable?.primaryKey?.columns[0] ?? 'id';
-    return {
-      relatedModelName: legacy.model,
-      relatedTableName: resolveModelTableName(contract, legacy.model),
-      fkColumn: legacy.foreignKey,
-      parentPkColumn,
-      cardinality: '1:N',
-    };
-  }
+  const relatedTableName = resolveModelTableName(contract, relation.to);
+
+  const localColumn = resolveFieldToColumn(contract, modelName, relation.on.localFields[0] ?? '');
+  const targetColumn = resolveFieldToColumn(
+    contract,
+    relation.to,
+    relation.on.targetFields[0] ?? '',
+  );
 
-  throw new Error(`Relation '${relationName}' not found on model '${modelName}'`);
+  return {
+    relatedModelName: relation.to,
+    relatedTableName,
+    fkColumn: targetColumn,
+    parentPkColumn: localColumn,
+    cardinality: relation.cardinality,
+  };
 }
 
-function resolveContractRelation(
+function resolveModelRelation(
   contract: SqlContract<SqlStorage>,
-  parentTableName: string,
+  modelName: string,
   relationName: string,
-): RelationWithOn | undefined {
-  const tableRelations = contract.relations as Record<string, Record<string, unknown>>;
-  const relation = tableRelations[parentTableName]?.[relationName];
+): ResolvedRelation | undefined {
+  const models = modelsOf(contract);
+  const relation = models[modelName]?.relations?.[relationName];
   if (!relation || typeof relation !== 'object') {
     return undefined;
@@ -77,15 +118,15 @@ function resolveContractRelation(
     cardinality?: unknown;
     on?: {
-      parentCols?: unknown;
-      childCols?: unknown;
+      localFields?: unknown;
+      targetFields?: unknown;
     };
   };
-  const parentCols = relationObj.on?.parentCols;
(diff cut at 160 lines)
```

## Item 62

Commit subject: refactor(sql-orm-client): migrate runtime code from mappings/top-level relations to domain-level fields
File: `packages/3-extensions/sql-orm-client/src/filters.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/sql-orm-client/src/filters.ts b/packages/3-extensions/sql-orm-client/src/filters.ts
index 7040cbc535..394ca63a66 100644
--- a/packages/3-extensions/sql-orm-client/src/filters.ts
+++ b/packages/3-extensions/sql-orm-client/src/filters.ts
@@ -10,4 +10,5 @@ import {
 } from '@prisma-next/sql-relational-core/ast';
 import type { ExecutionContext } from '@prisma-next/sql-relational-core/query-lane-context';
+import { getFieldToColumnMap, resolveModelTableName } from './collection-contract';
 import type { ShorthandWhereFilter } from './types';
 
@@ -37,15 +38,6 @@ export function shorthandToWhereExpr<
 ): AnyExpression | undefined {
   const contract = context.contract;
-  const models = contract.models as Record<
-    string,
-    {
-      storage?: {
-        table?: string;
-      };
-    }
-  >;
-  const tableName =
-    contract.mappings.modelToTable?.[modelName] ?? models[modelName]?.storage?.table ?? modelName;
-  const fieldToColumn = contract.mappings.fieldToColumn?.[modelName] ?? {};
+  const tableName = resolveModelTableName(contract, modelName);
+  const fieldToColumn = getFieldToColumnMap(contract, modelName);
 
   const exprs: AnyExpression[] = [];
@@ -63,5 +55,5 @@ export function shorthandToWhereExpr<
     }
 
-    assertFieldHasEqualityTrait(context, tableName, columnName, modelName, fieldName);
+    assertFieldHasEqualityTrait(context, modelName, fieldName);
     exprs.push(BinaryExpr.eq(left, LiteralExpr.of(value)));
   }
@@ -76,13 +68,12 @@ export function shorthandToWhereExpr<
 function assertFieldHasEqualityTrait(
   context: ExecutionContext,
-  tableName: string,
-  columnName: string,
   modelName: string,
   fieldName: string,
 ): void {
-  const tables = context.contract.storage?.tables as
-    | Record<string, { columns?: Record<string, { codecId?: string }> }>
-    | undefined;
-  const codecId = tables?.[tableName]?.columns?.[columnName]?.codecId;
+  const models = context.contract.models as Record<
+    string,
+    { fields?: Record<string, { codecId?: string }> }
+  >;
+  const codecId = models[modelName]?.fields?.[fieldName]?.codecId;
   const traits = codecId ? context.codecs.traitsOf(codecId) : [];
   if (!traits.includes('equality')) {
```

## Item 63

Commit subject: ♻️ Refactor sponsor image handling (#14102)
File: `docs/en/docs/js/custom.js` (fastapi/fastapi)

```diff
diff --git a/docs/en/docs/js/custom.js b/docs/en/docs/js/custom.js
index 425b7fce..48e95901 100644
--- a/docs/en/docs/js/custom.js
+++ b/docs/en/docs/js/custom.js
@@ -136,19 +136,35 @@ async function showRandomAnnouncement(groupId, timeInterval) {
 }
 
-function hideSponsorOnImageError() {
-    const sponsorImages = document.querySelectorAll('.sponsor-image');
+function handleSponsorImages() {
     const announceRight = document.getElementById('announce-right');
+    if(!announceRight) return;
 
-    function hideAnnounceRight() {
-        if (announceRight) {
-            announceRight.style.display = 'none';
-        }
-    }
+    const sponsorImages = document.querySelectorAll('.sponsor-image');
 
-    sponsorImages.forEach(function(img) {
-        img.addEventListener('error', function() {
-            hideAnnounceRight();
+    const imagePromises = Array.from(sponsorImages).map(img => {
+        return new Promise((resolve, reject) => {
+            if (img.complete && img.naturalHeight !== 0) {
+                resolve();
+            } else {
+                img.addEventListener('load', () => {
+                    if (img.naturalHeight !== 0) {
+                        resolve();
+                    } else {
+                        reject();
+                    }
+                });
+                img.addEventListener('error', reject);
+            }
         });
     });
+
+    Promise.all(imagePromises)
+        .then(() => {
+            announceRight.style.display = 'block';
+            showRandomAnnouncement('announce-right', 10000);
+        })
+        .catch(() => {
+            // do nothing
+        });
 }
 
@@ -156,6 +172,5 @@ async function main() {
     setupTermynal();
     showRandomAnnouncement('announce-left', 5000)
-    showRandomAnnouncement('announce-right', 10000)
-    hideSponsorOnImageError();
+    handleSponsorImages();
 }
 document$.subscribe(() => {
```

## Item 64

Commit subject: refactor(examples/react/nextjs-app-optimistic-updates): share the todos query and fetchers with 'queryOptions' (#12071)
File: `examples/react/nextjs-app-optimistic-updates/components/TodoListCache.tsx` (TanStack/query)

```diff
diff --git a/examples/react/nextjs-app-optimistic-updates/components/TodoListCache.tsx b/examples/react/nextjs-app-optimistic-updates/components/TodoListCache.tsx
index 3141aa838..794872394 100644
--- a/examples/react/nextjs-app-optimistic-updates/components/TodoListCache.tsx
+++ b/examples/react/nextjs-app-optimistic-updates/components/TodoListCache.tsx
@@ -4,4 +4,5 @@ import React, { useState } from 'react'
 import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
 import type { Todo } from '@/app/api/todos/data'
+import { addTodo, todosQueryOptions } from '@/app/todos'
 
 interface MutationContext {
@@ -10,23 +11,4 @@ interface MutationContext {
 }
 
-async function fetchTodos(): Promise<Array<Todo>> {
-  const res = await fetch('/api/todos')
-  if (!res.ok) throw new Error('Failed to fetch todos')
-  return res.json()
-}
-
-async function addTodo(text: string): Promise<Todo> {
-  const res = await fetch('/api/todos', {
-    method: 'POST',
-    headers: { 'Content-Type': 'application/json' },
-    body: JSON.stringify({ text }),
-  })
-  if (!res.ok) {
-    const err = (await res.json()) as { error: string }
-    throw new Error(err.error)
-  }
-  return res.json()
-}
-
 export default function TodoListCache() {
   const queryClient = useQueryClient()
@@ -34,8 +16,5 @@ export default function TodoListCache() {
   const [lastError, setLastError] = useState<string | null>(null)
 
-  const { data: todos = [] } = useQuery({
-    queryKey: ['todos'],
-    queryFn: fetchTodos,
-  })
+  const { data: todos = [] } = useQuery(todosQueryOptions)
 
   const addTodoMutation = useMutation<Todo, Error, string, MutationContext>({
@@ -43,7 +22,7 @@ export default function TodoListCache() {
     onMutate: async (text) => {
       setLastError(null)
-      await queryClient.cancelQueries({ queryKey: ['todos'] })
+      await queryClient.cancelQueries({ queryKey: todosQueryOptions.queryKey })
 
-      const previousTodos = queryClient.getQueryData<Array<Todo>>(['todos'])
+      const previousTodos = queryClient.getQueryData(todosQueryOptions.queryKey)
 
       const optimisticId = `optimistic-${Date.now()}`
@@ -54,5 +33,5 @@ export default function TodoListCache() {
       }
 
-      queryClient.setQueryData<Array<Todo>>(['todos'], (old = []) => [
+      queryClient.setQueryData(todosQueryOptions.queryKey, (old = []) => [
         ...old,
         optimisticTodo,
@@ -64,12 +43,16 @@ export default function TodoListCache() {
       setLastError(_err.message)
       if (context?.previousTodos !== undefined) {
-        queryClient.setQueryData(['todos'], context.previousTodos)
+        queryClient.setQueryData(
+          todosQueryOptions.queryKey,
+          context.previousTodos,
+        )
       } else if (context?.optimisticId) {
-        queryClient.setQueryData<Array<Todo>>(['todos'], (old = []) =>
+        queryClient.setQueryData(todosQueryOptions.queryKey, (old = []) =>
           old.filter((todo) => todo.id !== context.optimisticId),
         )
       }
     },
-    onSettled: () => queryClient.invalidateQueries({ queryKey: ['todos'] }),
+    onSettled: () =>
+      queryClient.invalidateQueries({ queryKey: todosQueryOptions.queryKey }),
   })
```

## Item 65

Commit subject: refactor(cli): standardize optional field shaping and ddl preview intent
File: `packages/1-framework/3-tooling/cli/src/control-api/operations/db-init.ts` (prisma/prisma)

```diff
diff --git a/packages/1-framework/3-tooling/cli/src/control-api/operations/db-init.ts b/packages/1-framework/3-tooling/cli/src/control-api/operations/db-init.ts
index e6995cb544..7962f1dd14 100644
--- a/packages/1-framework/3-tooling/cli/src/control-api/operations/db-init.ts
+++ b/packages/1-framework/3-tooling/cli/src/control-api/operations/db-init.ts
@@ -9,4 +9,5 @@ import type {
   TargetMigrationsCapability,
 } from '@prisma-next/core-control-plane/types';
+import { ifDefined } from '@prisma-next/utils/defined';
 import { notOk, ok } from '@prisma-next/utils/result';
 import type { DbInitResult, DbInitSuccess, OnControlProgress } from '../types';
@@ -138,17 +139,19 @@ export async function executeDbInit<TFamilyId extends string, TTargetId extends
         destination: {
           storageHash: migrationPlan.destination.storageHash,
-          ...(migrationPlan.destination.profileHash !== undefined
-            ? { profileHash: migrationPlan.destination.profileHash }
-            : {}),
+          ...ifDefined('profileHash', migrationPlan.destination.profileHash),
         },
-        ...(mode === 'apply'
-          ? {
-              execution: { operationsPlanned: 0, operationsExecuted: 0 },
-              marker: {
+        ...ifDefined(
+          'execution',
+          mode === 'apply' ? { operationsPlanned: 0, operationsExecuted: 0 } : undefined,
+        ),
+        ...ifDefined(
+          'marker',
+          mode === 'apply'
+            ? {
                 storageHash: existingMarker.storageHash,
                 profileHash: existingMarker.profileHash,
-              },
-            }
-          : {}),
+              }
+            : undefined,
+        ),
         summary: 'Database already at target contract state',
       };
@@ -195,11 +198,9 @@ export async function executeDbInit<TFamilyId extends string, TTargetId extends
       plan: {
         operations: stripOperations(migrationPlan.operations),
-        ...(planSql !== undefined ? { sql: planSql } : {}),
+        ...ifDefined('sql', planSql),
       },
       destination: {
         storageHash: migrationPlan.destination.storageHash,
-        ...(migrationPlan.destination.profileHash !== undefined
-          ? { profileHash: migrationPlan.destination.profileHash }
-          : {}),
+        ...ifDefined('profileHash', migrationPlan.destination.profileHash),
       },
       summary: `Planned ${migrationPlan.operations.length} operation(s)`,
@@ -224,5 +225,5 @@ export async function executeDbInit<TFamilyId extends string, TTargetId extends
     destinationContract: contractIR,
     policy,
-    ...(callbacks ? { callbacks } : {}),
+    ...ifDefined('callbacks', callbacks),
     // db init plans and applies back-to-back from a fresh introspection, so per-operation
     // pre/postchecks and the idempotency probe are usually redundant overhead. We still
@@ -268,7 +269,5 @@ export async function executeDbInit<TFamilyId extends string, TTargetId extends
     destination: {
       storageHash: migrationPlan.destination.storageHash,
-      ...(migrationPlan.destination.profileHash !== undefined
-        ? { profileHash: migrationPlan.destination.profileHash }
-        : {}),
+      ...ifDefined('profileHash', migrationPlan.destination.profileHash),
     },
     execution: {
```

## Item 66

Commit subject: chore(infra): further docs build cleanup (#33057)
File: `docs/api_reference/scripts/custom_formatter.py` (langchain-ai/langchain)

```diff
diff --git a/docs/api_reference/scripts/custom_formatter.py b/docs/api_reference/scripts/custom_formatter.py
index b74231eec..d62af6b2b 100644
--- a/docs/api_reference/scripts/custom_formatter.py
+++ b/docs/api_reference/scripts/custom_formatter.py
@@ -1,2 +1,9 @@
+"""Post-process generated HTML files to clean up table-of-contents headers.
+
+Runs after Sphinx generates the API reference HTML. It finds TOC entries like
+"ClassName.method_name()" and shortens them to just "method_name()" for better
+readability in the sidebar navigation.
+"""
+
 import sys
 from glob import glob
```

## Item 67

Commit subject: refactor(examples/solid/{basic,basic-graphql-request}): inline 'createPosts' and 'createPost' that only wrap 'useQuery' (#12378)
File: `examples/solid/basic/src/index.tsx` (TanStack/query)

```diff
diff --git a/examples/solid/basic/src/index.tsx b/examples/solid/basic/src/index.tsx
index 8ac5a2684..edd808ae7 100644
--- a/examples/solid/basic/src/index.tsx
+++ b/examples/solid/basic/src/index.tsx
@@ -9,5 +9,5 @@ import { For, Match, Switch, createSignal } from 'solid-js'
 import { render } from 'solid-js/web'
 import { postsQueries } from './services/posts/queries'
-import type { Accessor, Component, Setter } from 'solid-js'
+import type { Component, Setter } from 'solid-js'
 
 const queryClient = new QueryClient({
@@ -19,10 +19,6 @@ const queryClient = new QueryClient({
 })
 
-function createPosts() {
-  return useQuery(() => postsQueries.list())
-}
-
 function Posts(props: { setPostId: Setter<number> }) {
-  const state = createPosts()
+  const state = useQuery(() => postsQueries.list())
 
   return (
@@ -72,10 +68,6 @@ function Posts(props: { setPostId: Setter<number> }) {
 }
 
-function createPost(postId: Accessor<number>) {
-  return useQuery(() => postsQueries.detail(postId()))
-}
-
 function Post(props: { postId: number; setPostId: Setter<number> }) {
-  const state = createPost(() => props.postId)
+  const state = useQuery(() => postsQueries.detail(props.postId))
 
   return (
```

## Item 68

Commit subject: Refactor: Migrate os.path to pathlib.Path in file_processor_handler.py (#68758)
File: `airflow-core/src/airflow/utils/log/file_processor_handler.py` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/utils/log/file_processor_handler.py b/airflow-core/src/airflow/utils/log/file_processor_handler.py
index 2ef63d55c9..82c671fedd 100644
--- a/airflow-core/src/airflow/utils/log/file_processor_handler.py
+++ b/airflow-core/src/airflow/utils/log/file_processor_handler.py
@@ -47,5 +47,5 @@ class FileProcessorHandler(logging.Handler):
         self.handler = None
         self.base_log_folder = base_log_folder
-        self.dag_dir = os.path.expanduser(settings.DAGS_FOLDER)
+        self.dag_dir = str(Path(settings.DAGS_FOLDER).expanduser())
         self.filename_template, self.filename_jinja_template = parse_template_string(filename_template)
 
@@ -95,7 +95,7 @@ class FileProcessorHandler(logging.Handler):
         airflow_directory = airflow.__path__[0]
         if filename.startswith(airflow_directory):
-            filename = os.path.join("native_dags", os.path.relpath(filename, airflow_directory))
+            filename = str(Path("native_dags") / Path(filename).relative_to(airflow_directory))
         else:
-            filename = os.path.relpath(filename, self.dag_dir)
+            filename = str(Path(filename).relative_to(self.dag_dir))
         ctx = {"filename": filename}
 
@@ -106,5 +106,5 @@ class FileProcessorHandler(logging.Handler):
 
     def _get_log_directory(self):
-        return os.path.join(self.base_log_folder, timezone.utcnow().strftime("%Y-%m-%d"))
+        return str(Path(self.base_log_folder) / timezone.utcnow().strftime("%Y-%m-%d"))
 
     def _symlink_latest_log_directory(self):
@@ -116,15 +116,15 @@ class FileProcessorHandler(logging.Handler):
         :return: None
         """
-        log_directory = self._get_log_directory()
-        latest_log_directory_path = os.path.join(self.base_log_folder, "latest")
-        if os.path.isdir(log_directory):
-            rel_link_target = Path(log_directory).relative_to(Path(latest_log_directory_path).parent)
+        log_directory = Path(self._get_log_directory())
+        latest_log_directory_path = Path(self.base_log_folder) / "latest"
+        if log_directory.is_dir():
+            rel_link_target = log_directory.relative_to(latest_log_directory_path.parent)
             try:
                 # if symlink exists but is stale, update it
-                if os.path.islink(latest_log_directory_path):
-                    if os.path.realpath(latest_log_directory_path) != log_directory:
+                if latest_log_directory_path.is_symlink():
+                    if latest_log_directory_path.resolve() != log_directory.resolve():
                         os.unlink(latest_log_directory_path)
                         os.symlink(rel_link_target, latest_log_directory_path)
-                elif os.path.isdir(latest_log_directory_path) or os.path.isfile(latest_log_directory_path):
+                elif latest_log_directory_path.is_dir() or latest_log_directory_path.is_file():
                     logger.warning(
                         "%s already exists as a dir/file. Skip creating symlink.", latest_log_directory_path
@@ -142,12 +142,12 @@ class FileProcessorHandler(logging.Handler):
         :return: relative log path of the given task instance
         """
-        relative_log_file_path = os.path.join(self._get_log_directory(), self._render_filename(filename))
-        log_file_path = os.path.abspath(relative_log_file_path)
-        directory = os.path.dirname(log_file_path)
+        relative_log_file_path = Path(self._get_log_directory()) / self._render_filename(filename)
+        log_file_path = relative_log_file_path.absolute()
+        directory = log_file_path.parent
 
-        Path(directory).mkdir(parents=True, exist_ok=True)
+        directory.mkdir(parents=True, exist_ok=True)
 
-        if not os.path.exists(log_file_path):
+        if not log_file_path.exists():
             open(log_file_path, "a").close()
 
-        return log_file_path
+        return str(log_file_path)
```

## Item 69

Commit subject: chore(HMR clients): Clean up tryApplyUpdates, reduce differences between app/pages versions (#77219)
File: `packages/next/src/client/components/react-dev-overlay/pages/hot-reloader-client.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/client/components/react-dev-overlay/pages/hot-reloader-client.ts b/packages/next/src/client/components/react-dev-overlay/pages/hot-reloader-client.ts
index 0c8596e426..2b5d2e3339 100644
--- a/packages/next/src/client/components/react-dev-overlay/pages/hot-reloader-client.ts
+++ b/packages/next/src/client/components/react-dev-overlay/pages/hot-reloader-client.ts
@@ -25,4 +25,6 @@
  */
 
+/// <reference types="webpack/module.d.ts" />
+
 // This file is a modified version of the Create React App HMR dev client that
 // can be found here:
@@ -56,8 +58,6 @@ import {
 import { RuntimeErrorHandler } from '../../errors/runtime-error-handler'
 import reportHmrLatency from '../utils/report-hmr-latency'
-import {
-  extractModulesFromTurbopackMessage,
-  TurbopackHmr,
-} from '../utils/turbopack-hot-reloader-common'
+import { TurbopackHmr } from '../utils/turbopack-hot-reloader-common'
+
 // This alternative WebpackDevServer combines the functionality of:
 // https://github.com/webpack/webpack-dev-server/blob/webpack-1/client/index.js
@@ -150,5 +150,5 @@ function handleSuccess() {
     // Attempt to apply hot updates or reload.
     if (isHotUpdate) {
-      tryApplyUpdates(onBeforeFastRefresh, onFastRefresh)
+      tryApplyUpdatesWebpack()
     }
   }
@@ -190,5 +190,5 @@ function handleWarnings(warnings: any) {
   // Attempt to apply hot updates or reload.
   if (isHotUpdate) {
-    tryApplyUpdates(onBeforeFastRefresh, onFastRefresh)
+    tryApplyUpdatesWebpack()
   }
 }
@@ -234,28 +234,4 @@ const turbopackHmr: TurbopackHmr | null = process.env.TURBOPACK
 let isrManifest: Record<string, boolean> = {}
 
-function onBeforeFastRefresh(updatedModules: string[]) {
-  if (updatedModules.length > 0) {
-    // Only trigger a pending state if we have updates to apply
-    // (cf. onFastRefresh)
-    onBeforeRefresh()
-  }
-}
-
-function onFastRefresh(updatedModules: ReadonlyArray<string> = []) {
-  onBuildOk()
-  if (updatedModules.length === 0) {
-    return
-  }
-
-  onRefresh()
-
-  reportHmrLatency(
-    sendMessage,
-    updatedModules,
-    webpackStartMsSinceEpoch!,
-    Date.now()
-  )
-}
-
 // There is a newer version of the code available.
 function handleAvailableHash(hash: string) {
@@ -283,5 +259,5 @@ export function handleStaticIndicator() {
 }
 
-/** Handles messages from the sevrer for the Pages Router. */
+/** Handles messages from the server for the Pages Router. */
 function processMessage(obj: HMR_ACTION_TYPES) {
   if (!('action' in obj)) {
@@ -326,4 +302,5 @@ function processMessage(obj: HMR_ACTION_TYPES) {
       }
 
+      // NOTE: Turbopack does not currently send warnings
       const hasWarnings = Boolean(warnings && warnings.length)
       if (hasWarnings) {
@@ -372,6 +349,5 @@ function processMessage(obj: HMR_ACTION_TYPES) {
     }
     case HMR_ACTIONS_SENT_TO_BROWSER.TURBOPACK_MESSAGE: {
-      const updatedModules = extractModulesFromTurbopackMessage(obj.data)
-      onBeforeFastRefresh([...updatedModules])
+      onBeforeRefresh()
       for (const listener of turbopackMessageListeners) {
         listener({
@@ -425,8 +401,5 @@ function afterApplyUpdates(fn: () => void) {
 
 // Attempt to update code on the fly, fall back to a hard reload.
-function tryApplyUpdates(
-  onBeforeHotUpdate: ((updatedModules: string[]) => unknown) | undefined,
-  onHotUpdateSuccess: (updatedModules: string[]) => unknown
-) {
+function tryApplyUpdatesWebpack() {
   if (!module.hot) {
     // HotModuleReplacementPlugin is not in Webpack configuration.
@@ -441,6 +414,9 @@ function tryApplyUpdates(
   }
 
-  function handleApplyUpdates(err: any, updatedModules: string[] | null) {
-    if (err || RuntimeErrorHandler.hadRuntimeError || !updatedModules) {
+  function handleApplyUpdates(
+    err: any,
+    updatedModules: (string | number)[] | null
+  ) {
+    if (err || RuntimeErrorHandler.hadRuntimeError || updatedModules == null) {
       if (err) {
         console.warn(REACT_REFRESH_FULL_RELOAD)
@@ -452,26 +428,27 @@ function tryApplyUpdates(
     }
 
-    if (typeof onHotUpdateSuccess === 'function') {
-      // Maybe we want to do something.
-      onHotUpdateSuccess(updatedModules)
-    }
+    onBuildOk()
 
     if (isUpdateAvailable()) {
       // While we were updating, there was a new update! Do it again.
-      // However, this time, don't trigger a pending refresh state.
-      tryApplyUpdates(
-        updatedModules.length > 0 ? undefined : onBeforeHotUpdate,
-        updatedModules.length > 0 ? onBuildOk : onHotUpdateSuccess
-      )
-    } else {
-      onBuildOk()
-      if (process.env.__NEXT_TEST_MODE) {
-        afterApplyUpdates(() => {
-          if (self.__NEXT_HMR_CB) {
-            self.__NEXT_HMR_CB()
-            self.__NEXT_HMR_CB = null
-          }
-        })
-      }
+      tryApplyUpdatesWebpack()
+      return
+    }
+
+    onRefresh()
+    reportHmrLatency(
+      sendMessage,
+      updatedModules,
+      webpackStartMsSinceEpoch!,
+      Date.now()
+    )
+
+    if (process.env.__NEXT_TEST_MODE) {
+      afterApplyUpdates(() => {
+        if (self.__NEXT_HMR_CB) {
+          self.__NEXT_HMR_CB()
+          self.__NEXT_HMR_CB = null
+        }
+      })
     }
   }
@@ -480,16 +457,18 @@ function tryApplyUpdates(
   module.hot
     .check(/* autoApply */ false)
-    .then((updatedModules: any) => {
-      if (!updatedModules) {
(diff cut at 160 lines)
```

## Item 70

Commit subject: refactor(sql-builder): parameterize Functions<QC, RS> for rawSql type narrowing
File: `packages/2-sql/4-lanes/sql-builder/src/runtime/functions.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/4-lanes/sql-builder/src/runtime/functions.ts b/packages/2-sql/4-lanes/sql-builder/src/runtime/functions.ts
index 7b8001aaf2..6fe3c39291 100644
--- a/packages/2-sql/4-lanes/sql-builder/src/runtime/functions.ts
+++ b/packages/2-sql/4-lanes/sql-builder/src/runtime/functions.ts
@@ -179,11 +179,23 @@ function createAggregateOnlyFunctions() {
 }
 
+export function createFunctions<QC extends QueryContext>(
+  operations: Readonly<Record<string, SqlOperationEntry>>,
+  rawSqlTag: RawSqlTag,
+): Functions<QC, RawSqlTag>;
+export function createFunctions<QC extends QueryContext>(
+  operations: Readonly<Record<string, SqlOperationEntry>>,
+  rawSqlTag?: undefined,
+): Functions<QC, undefined>;
+export function createFunctions<QC extends QueryContext>(
+  operations: Readonly<Record<string, SqlOperationEntry>>,
+  rawSqlTag: RawSqlTag | undefined,
+): Functions<QC, RawSqlTag | undefined>;
 export function createFunctions<QC extends QueryContext>(
   operations: Readonly<Record<string, SqlOperationEntry>>,
   rawSqlTag?: RawSqlTag,
-): Functions<QC> {
+): Functions<QC, RawSqlTag | undefined> {
   const builtins = createBuiltinFunctions();
 
-  return new Proxy({} as Functions<QC>, {
+  return new Proxy({} as Functions<QC, RawSqlTag | undefined>, {
     get(_target, prop: string) {
       if (prop === 'rawSql') return rawSqlTag;
@@ -199,12 +211,24 @@ export function createFunctions<QC extends QueryContext>(
 }
 
+export function createAggregateFunctions<QC extends QueryContext>(
+  operations: Readonly<Record<string, SqlOperationEntry>>,
+  rawSqlTag: RawSqlTag,
+): AggregateFunctions<QC, RawSqlTag>;
+export function createAggregateFunctions<QC extends QueryContext>(
+  operations: Readonly<Record<string, SqlOperationEntry>>,
+  rawSqlTag?: undefined,
+): AggregateFunctions<QC, undefined>;
+export function createAggregateFunctions<QC extends QueryContext>(
+  operations: Readonly<Record<string, SqlOperationEntry>>,
+  rawSqlTag: RawSqlTag | undefined,
+): AggregateFunctions<QC, RawSqlTag | undefined>;
 export function createAggregateFunctions<QC extends QueryContext>(
   operations: Readonly<Record<string, SqlOperationEntry>>,
   rawSqlTag?: RawSqlTag,
-): AggregateFunctions<QC> {
-  const baseFns = createFunctions<QC>(operations, rawSqlTag);
+): AggregateFunctions<QC, RawSqlTag | undefined> {
+  const baseFns = createFunctions<QC>(operations, rawSqlTag as RawSqlTag);
   const aggregates = createAggregateOnlyFunctions();
 
-  return new Proxy({} as AggregateFunctions<QC>, {
+  return new Proxy({} as AggregateFunctions<QC, RawSqlTag | undefined>, {
     get(_target, prop: string) {
       if (prop === 'rawSql') return rawSqlTag;
```

## Item 71

Commit subject: refactor(sql-contract): replace legacy phantom keys with unique symbol
File: `packages/2-sql/1-core/contract/src/types.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/1-core/contract/src/types.ts b/packages/2-sql/1-core/contract/src/types.ts
index 9c7d25646c..c058c998f7 100644
--- a/packages/2-sql/1-core/contract/src/types.ts
+++ b/packages/2-sql/1-core/contract/src/types.ts
@@ -178,13 +178,11 @@ export type OperationTypesOf<T> = [T] extends [never]
     : Record<string, never>;
 
-export type TypeMapsPhantomKey = '__@prisma-next/sql-contract/typeMaps@__';
+declare const TYPE_MAPS: unique symbol;
+export type TypeMapsPhantomKey = typeof TYPE_MAPS;
 
 export type ContractWithTypeMaps<TContract, TTypeMaps> = TContract & {
-  readonly '__@prisma-next/sql-contract/typeMaps@__'?: TTypeMaps;
+  readonly [TYPE_MAPS]?: TTypeMaps;
 };
 
-export type SqlCodecTypesKey = '__@prisma-next/sql-contract/codecTypes@__';
-export type SqlOperationTypesKey = '__@prisma-next/sql-contract/operationTypes@__';
-
 export type SqlContract<
   S extends SqlStorage = SqlStorage,
@@ -204,35 +202,8 @@ export type SqlContract<
 };
 
-/**
- * Extracts TypeMaps from a contract for lane typing.
- * Handles: phantom typeMaps (no-emit), legacy phantom keys (codecTypes/operationTypes), or never (emitted requires explicit TypeMaps).
- */
 export type ExtractTypeMapsFromContract<T> = TypeMapsPhantomKey extends keyof T
   ? NonNullable<T[TypeMapsPhantomKey & keyof T]>
-  : T extends { readonly [K in SqlCodecTypesKey]: infer C }
-    ? T extends { readonly [K in SqlOperationTypesKey]: infer O }
-      ? TypeMaps<
-          C extends Record<string, { output: unknown }> ? C : Record<string, never>,
-          O extends Record<string, unknown> ? O : Record<string, never>
-        >
-      : never
-    : never;
-
-export type ResolvedTypeMaps<TContract, TTypeMaps = ExtractTypeMapsFromContract<TContract>> = [
-  TTypeMaps,
-] extends [never]
-  ? ExtractTypeMapsFromContract<TContract>
-  : TTypeMaps;
-
-export type ResolvedCodecTypes<
-  TContract,
-  TTypeMaps = ExtractTypeMapsFromContract<TContract>,
-> = CodecTypesOf<ResolvedTypeMaps<TContract, TTypeMaps>>;
-
-export type ResolvedOperationTypes<
-  TContract,
-  TTypeMaps = ExtractTypeMapsFromContract<TContract>,
-> = OperationTypesOf<ResolvedTypeMaps<TContract, TTypeMaps>>;
-
-export type ExtractCodecTypes<T> = ResolvedCodecTypes<T, never>;
-export type ExtractOperationTypes<T> = ResolvedOperationTypes<T, never>;
+  : never;
+
+export type ExtractCodecTypes<T> = CodecTypesOf<ExtractTypeMapsFromContract<T>>;
+export type ExtractOperationTypes<T> = OperationTypesOf<ExtractTypeMapsFromContract<T>>;
```

## Item 72

Commit subject: refactor(sql-family): delete assembly functions and obsolete exports
File: `packages/2-sql/9-family/src/exports/control.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/9-family/src/exports/control.ts b/packages/2-sql/9-family/src/exports/control.ts
index b5407c08bb..591e3014bc 100644
--- a/packages/2-sql/9-family/src/exports/control.ts
+++ b/packages/2-sql/9-family/src/exports/control.ts
@@ -13,10 +13,5 @@ export type {
 } from '@prisma-next/framework-components/control';
 export { assembleAuthoringContributions } from '@prisma-next/framework-components/control';
-export type { SqlControlDescriptorWithContributions } from '../core/assembly';
-export {
-  assembleControlMutationDefaultContributions,
-  assemblePslInterpretationContributions,
-  extractCodecControlHooks,
-} from '../core/assembly';
+export { extractCodecControlHooks } from '../core/assembly';
 export type { SchemaVerifyOptions, SqlControlFamilyInstance } from '../core/control-instance';
 export type {
@@ -42,14 +37,9 @@ export type {
   ComponentDatabaseDependencies,
   ComponentDatabaseDependency,
-  ControlMutationDefaultFunctionEntry,
-  ControlMutationDefaultFunctionHandler,
-  ControlMutationDefaultGeneratorDescriptor,
   CreateSqlMigrationPlanOptions,
   ExpandNativeTypeInput,
-  PslScalarTypeDescriptor,
   ResolveIdentityValueInput,
   SqlControlAdapterDescriptor,
   SqlControlExtensionDescriptor,
-  SqlControlStaticContributions,
   SqlControlTargetDescriptor,
   SqlMigrationPlan,
```

## Item 73

Commit subject: chore: simplify component pop (#16331)
File: `packages/svelte/src/internal/client/context.js` (sveltejs/svelte)

```diff
diff --git a/packages/svelte/src/internal/client/context.js b/packages/svelte/src/internal/client/context.js
index d79d827f..6876a89f 100644
--- a/packages/svelte/src/internal/client/context.js
+++ b/packages/svelte/src/internal/client/context.js
@@ -144,5 +144,4 @@ export function push(props, runes = false, fn) {
 		c: null,
 		e: null,
-		m: false,
 		s: props,
 		x: null,
@@ -172,35 +171,26 @@ export function push(props, runes = false, fn) {
  */
 export function pop(component) {
-	const context_stack_item = component_context;
-	if (context_stack_item !== null) {
-		if (component !== undefined) {
-			context_stack_item.x = component;
-		}
-		const component_effects = context_stack_item.e;
-		if (component_effects !== null) {
-			var previous_effect = active_effect;
-			var previous_reaction = active_reaction;
-			context_stack_item.e = null;
-			try {
-				for (var i = 0; i < component_effects.length; i++) {
-					var component_effect = component_effects[i];
-					set_active_effect(component_effect.effect);
-					set_active_reaction(component_effect.reaction);
-					create_user_effect(component_effect.fn);
-				}
-			} finally {
-				set_active_effect(previous_effect);
-				set_active_reaction(previous_reaction);
-			}
-		}
-		component_context = context_stack_item.p;
-		if (DEV) {
-			dev_current_component_function = context_stack_item.p?.function ?? null;
+	var context = /** @type {ComponentContext} */ (component_context);
+	var effects = context.e;
+
+	if (effects !== null) {
+		context.e = null;
+
+		for (var fn of effects) {
+			create_user_effect(fn);
 		}
-		context_stack_item.m = true;
 	}
-	// Micro-optimization: Don't set .a above to the empty object
-	// so it can be garbage-collected when the return here is unused
-	return component || /** @type {T} */ ({});
+
+	if (component !== undefined) {
+		context.x = component;
+	}
+
+	component_context = context.p;
+
+	if (DEV) {
+		dev_current_component_function = component_context?.function ?? null;
+	}
+
+	return component ?? /** @type {T} */ ({});
 }
```

## Item 74

Commit subject: refactor(target-mongo): use ifDefined() across canonicalize-introspection
File: `packages/3-mongo-target/1-mongo-target/src/core/schema-verify/canonicalize-introspection.ts` (prisma/prisma)

```diff
diff --git a/packages/3-mongo-target/1-mongo-target/src/core/schema-verify/canonicalize-introspection.ts b/packages/3-mongo-target/1-mongo-target/src/core/schema-verify/canonicalize-introspection.ts
index 673c17949c..76ca39f51d 100644
--- a/packages/3-mongo-target/1-mongo-target/src/core/schema-verify/canonicalize-introspection.ts
+++ b/packages/3-mongo-target/1-mongo-target/src/core/schema-verify/canonicalize-introspection.ts
@@ -73,6 +73,6 @@ function canonicalizeLiveCollection(
     name: liveColl.name,
     indexes,
-    ...(liveColl.validator ? { validator: liveColl.validator } : {}),
-    ...(options ? { options } : {}),
+    ...ifDefined('validator', liveColl.validator),
+    ...ifDefined('options', options),
   });
 }
@@ -97,6 +97,6 @@ function canonicalizeExpectedCollection(
     name: expectedColl.name,
     indexes,
-    ...(expectedColl.validator ? { validator: expectedColl.validator } : {}),
-    ...(options ? { options } : {}),
+    ...ifDefined('validator', expectedColl.validator),
+    ...ifDefined('options', options),
   });
 }
@@ -182,16 +182,12 @@ function canonicalizeLiveIndex(
     keys: projectedKeys,
     unique: liveIndex.unique,
-    ...(liveIndex.sparse !== undefined ? { sparse: liveIndex.sparse } : {}),
-    ...(liveIndex.expireAfterSeconds !== undefined
-      ? { expireAfterSeconds: liveIndex.expireAfterSeconds }
-      : {}),
-    ...(liveIndex.partialFilterExpression
-      ? { partialFilterExpression: liveIndex.partialFilterExpression }
-      : {}),
-    ...(liveIndex.wildcardProjection ? { wildcardProjection: liveIndex.wildcardProjection } : {}),
-    ...(collation ? { collation } : {}),
-    ...(weights ? { weights } : {}),
-    ...(default_language !== undefined ? { default_language } : {}),
-    ...(language_override !== undefined ? { language_override } : {}),
+    ...ifDefined('sparse', liveIndex.sparse),
+    ...ifDefined('expireAfterSeconds', liveIndex.expireAfterSeconds),
+    ...ifDefined('partialFilterExpression', liveIndex.partialFilterExpression),
+    ...ifDefined('wildcardProjection', liveIndex.wildcardProjection),
+    ...ifDefined('collation', collation),
+    ...ifDefined('weights', weights),
+    ...ifDefined('default_language', default_language),
+    ...ifDefined('language_override', language_override),
   });
 }
@@ -328,9 +324,9 @@ function canonicalizeLiveOptions(
 
   return new MongoSchemaCollectionOptionsCtor({
-    ...(liveOptions.capped ? { capped: liveOptions.capped } : {}),
-    ...(timeseries ? { timeseries } : {}),
-    ...(collation ? { collation } : {}),
-    ...(changeStreamPreAndPostImages ? { changeStreamPreAndPostImages } : {}),
-    ...(clusteredIndex ? { clusteredIndex } : {}),
+    ...ifDefined('capped', liveOptions.capped),
+    ...ifDefined('timeseries', timeseries),
+    ...ifDefined('collation', collation),
+    ...ifDefined('changeStreamPreAndPostImages', changeStreamPreAndPostImages),
+    ...ifDefined('clusteredIndex', clusteredIndex),
   });
 }
@@ -356,9 +352,9 @@ function canonicalizeExpectedOptions(
 
   return new MongoSchemaCollectionOptionsCtor({
-    ...(expectedOptions.capped ? { capped: expectedOptions.capped } : {}),
-    ...(expectedOptions.timeseries ? { timeseries: expectedOptions.timeseries } : {}),
-    ...(expectedOptions.collation ? { collation: expectedOptions.collation } : {}),
-    ...(changeStreamPreAndPostImages ? { changeStreamPreAndPostImages } : {}),
-    ...(expectedOptions.clusteredIndex ? { clusteredIndex: expectedOptions.clusteredIndex } : {}),
+    ...ifDefined('capped', expectedOptions.capped),
+    ...ifDefined('timeseries', expectedOptions.timeseries),
+    ...ifDefined('collation', expectedOptions.collation),
+    ...ifDefined('changeStreamPreAndPostImages', changeStreamPreAndPostImages),
+    ...ifDefined('clusteredIndex', expectedOptions.clusteredIndex),
   });
 }
```

## Item 75

Commit subject: refactor(mongo-pipeline-builder): cleanup and deduplication from code review (F05,F09-F11,F13,F15)
File: `packages/2-mongo-family/5-query-builders/pipeline-builder/src/types.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo-family/5-query-builders/pipeline-builder/src/types.ts b/packages/2-mongo-family/5-query-builders/pipeline-builder/src/types.ts
index 6e8b6bb997..03290873f6 100644
--- a/packages/2-mongo-family/5-query-builders/pipeline-builder/src/types.ts
+++ b/packages/2-mongo-family/5-query-builders/pipeline-builder/src/types.ts
@@ -1,8 +1,3 @@
-import type {
-  ExtractMongoCodecTypes,
-  MongoContract,
-  MongoContractWithTypeMaps,
-  MongoTypeMaps,
-} from '@prisma-next/mongo-contract';
+import type { MongoContract } from '@prisma-next/mongo-contract';
 import type {
   MongoAggAccumulator,
@@ -17,4 +12,9 @@ export interface DocField {
 }
 
+export type NumericField = { readonly codecId: 'mongo/double@1'; readonly nullable: false };
+export type NullableNumericField = { readonly codecId: 'mongo/double@1'; readonly nullable: true };
+export type StringField = { readonly codecId: 'mongo/string@1'; readonly nullable: false };
+export type ArrayField = { readonly codecId: 'mongo/array@1'; readonly nullable: false };
+
 export type DocShape = Record<string, DocField>;
 
@@ -110,14 +110,2 @@ export type UnwoundShape<S extends DocShape, K extends keyof S & string> = {
   [P in keyof S & string]: P extends K ? UnwrapArrayDocField<S[P]> : S[P];
 };
-
-export type RootModelName<TContract extends MongoContract> = {
-  [K in keyof TContract['roots'] & string]: TContract['roots'][K] extends string &
-    keyof TContract['models']
-    ? K
-    : never;
-}[keyof TContract['roots'] & string];
-
-export type ResolveRowFromContract<
-  Shape extends DocShape,
-  TContract extends MongoContractWithTypeMaps<MongoContract, MongoTypeMaps>,
-> = ResolveRow<Shape, ExtractMongoCodecTypes<TContract>>;
```

## Item 76

Commit subject: refactor(migration-tools): contractSpaceFromJson helper; drop as-unknown-as casts in extension descriptors
File: `packages/3-extensions/paradedb/src/exports/control.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/paradedb/src/exports/control.ts b/packages/3-extensions/paradedb/src/exports/control.ts
index 35bcfdec52..30fab11350 100644
--- a/packages/3-extensions/paradedb/src/exports/control.ts
+++ b/packages/3-extensions/paradedb/src/exports/control.ts
@@ -30,10 +30,5 @@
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
 import baselineMetadata from '../../migrations/20260601T0000_install_pg_search_extension/migration.json' with {
@@ -50,22 +45,15 @@ import { paradedbPackMeta, paradedbQueryOperations } from '../core/descriptor-me
 const BASELINE_DIR_NAME = '20260601T0000_install_pg_search_extension';
 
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
-const paradedbContractSpace: ContractSpace<Contract<SqlStorage>> = {
-  contractJson: contractJson as unknown as Contract<SqlStorage>,
-  migrations: [baselinePackage],
+const paradedbContractSpace = contractSpaceFromJson<Contract<SqlStorage>>({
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
 
 const paradedbExtensionDescriptor: SqlControlExtensionDescriptor<'postgres'> = {
```

## Item 77

Commit subject: refactor(examples/react): move 'QueryClient' into '_app' with 'React.useState' (#11993)
File: `examples/react/load-more-infinite-scroll/src/pages/index.tsx` (TanStack/query)

```diff
diff --git a/examples/react/load-more-infinite-scroll/src/pages/index.tsx b/examples/react/load-more-infinite-scroll/src/pages/index.tsx
index bf10bafb8..b5c20363e 100644
--- a/examples/react/load-more-infinite-scroll/src/pages/index.tsx
+++ b/examples/react/load-more-infinite-scroll/src/pages/index.tsx
@@ -2,22 +2,8 @@ import React from 'react'
 import Link from 'next/link'
 import { useInView } from 'react-intersection-observer'
-import {
-  useInfiniteQuery,
-  QueryClient,
-  QueryClientProvider,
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
-function Example() {
+export default function Example() {
   const { ref, inView } = useInView()
```

## Item 78

Commit subject: Refactor HITL details fetching to use exact dagId and taskId (#54319)
File: `airflow-core/src/airflow/ui/src/pages/Task/Task.tsx` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/ui/src/pages/Task/Task.tsx b/airflow-core/src/airflow/ui/src/pages/Task/Task.tsx
index 282f5df417..cfeb856d82 100644
--- a/airflow-core/src/airflow/ui/src/pages/Task/Task.tsx
+++ b/airflow-core/src/airflow/ui/src/pages/Task/Task.tsx
@@ -60,9 +60,10 @@ export const Task = () => {
   const groupTask = getGroupTask(dagStructure, groupId);
 
-  // Check if this task has any HITL details
   const { data: hitlData } = useHumanInTheLoopServiceGetHitlDetails(
     {
-      dagIdPattern: dagId,
+      dagId,
       dagRunId: runId,
+      taskId: Boolean(groupId) ? undefined : taskId,
+      taskIdPattern: groupId,
     },
     undefined,
@@ -72,15 +73,8 @@ export const Task = () => {
   );
 
-  const hasHitlForTask =
-    (hitlData?.hitl_details.filter((hitl) => hitl.task_instance.task_id === taskId).length ?? 0) > 0;
+  const hasHitlForTask = (hitlData?.total_entries ?? 0) > 0;
 
   const displayTabs = (groupId === undefined ? tabs : tabs.filter((tab) => tab.value !== "events")).filter(
-    (tab) => {
-      if (tab.value === "required_actions" && !hasHitlForTask) {
-        return false;
-      }
-
-      return true;
-    },
+    (tab) => tab.value !== "required_actions" || hasHitlForTask,
   );
```

## Item 79

Commit subject: Cleanup rope conversion (#43407)
File: `src/transformers/models/minimax_m2/configuration_minimax_m2.py` (huggingface/transformers)

```diff
diff --git a/src/transformers/models/minimax_m2/configuration_minimax_m2.py b/src/transformers/models/minimax_m2/configuration_minimax_m2.py
index 3bb2128f1..4adce0d90 100644
--- a/src/transformers/models/minimax_m2/configuration_minimax_m2.py
+++ b/src/transformers/models/minimax_m2/configuration_minimax_m2.py
@@ -185,25 +185,4 @@ class MiniMaxM2Config(PreTrainedConfig):
         super().__init__(**kwargs)
 
-    def convert_rope_params_to_dict(self, ignore_keys_at_rope_validation=None, **kwargs):
-        rope_scaling = kwargs.pop("rope_scaling", None)
-        self.rope_parameters = rope_scaling or self.rope_parameters
-        self.rope_parameters = self.rope_parameters if self.rope_parameters is not None else {}
-
-        # Standardize and validate the correctness of rotary position embeddings parameters
-        # Model uses non-standard naming for rope params, overwrite!
-        self.rope_parameters.setdefault("rope_theta", self.default_theta)
-        self.rope_parameters["partial_rotary_factor"] = (
-            kwargs.pop("rotary_dim", self.head_dim // 2) / self.head_dim
-        )  # Default to `0.5`
-        self.standardize_rope_params()
-
-        if ignore_keys_at_rope_validation is None:
-            ignore_keys_at_rope_validation = {"partial_rotary_factor"}
-        else:
-            ignore_keys_at_rope_validation |= {"partial_rotary_factor"}
-
-        self.validate_rope(ignore_keys=ignore_keys_at_rope_validation)
-        return kwargs
-
 
 __all__ = ["MiniMaxM2Config"]
```

## Item 80

Commit subject: refactor(family-sql): replace hand-rolled narrowing in hydrateSqlNamespaceEntry with an arktype schema
File: `packages/2-sql/9-family/src/core/ir/sql-contract-serializer-base.ts` (prisma/prisma)

```diff
diff --git a/packages/2-sql/9-family/src/core/ir/sql-contract-serializer-base.ts b/packages/2-sql/9-family/src/core/ir/sql-contract-serializer-base.ts
index d5c02979e6..e5fd133820 100644
--- a/packages/2-sql/9-family/src/core/ir/sql-contract-serializer-base.ts
+++ b/packages/2-sql/9-family/src/core/ir/sql-contract-serializer-base.ts
@@ -15,5 +15,14 @@ import {
 } from '@prisma-next/sql-contract/validators';
 import type { JsonObject } from '@prisma-next/utils/json';
-import type { Type } from 'arktype';
+import { type Type, type } from 'arktype';
+
+const NamespaceRawSchema = type({
+  id: 'string',
+  'kind?': 'string',
+});
+
+function isPlainRecord(value: unknown): value is Record<string, unknown> {
+  return typeof value === 'object' && value !== null && !Array.isArray(value);
+}
 
 export type SqlEntityHydrationFactory = (entry: unknown) => SqlStorageTypeEntry;
@@ -122,9 +131,14 @@ export abstract class SqlContractSerializerBase<TContract extends Contract<SqlSt
       return raw;
     }
-    const obj = raw as Record<string, unknown>;
-    const id = (obj['id'] as string | undefined) ?? nsId;
+    const rawRecord = isPlainRecord(raw) ? raw : {};
+    const id = typeof rawRecord['id'] === 'string' ? rawRecord['id'] : nsId;
+    const parsed = NamespaceRawSchema({ ...rawRecord, id });
+    if (parsed instanceof type.errors) {
+      const messages = parsed.map((p: { message: string }) => p.message).join('; ');
+      throw new ContractValidationError(`Namespace hydration failed: ${messages}`, 'structural');
+    }
     const result: Record<string, unknown> = { id };
 
-    for (const [propertyKey, slotValue] of Object.entries(obj)) {
+    for (const [propertyKey, slotValue] of Object.entries(parsed)) {
       if (propertyKey === 'id') continue;
       if (slotValue === null || typeof slotValue !== 'object') continue;
@@ -160,5 +174,5 @@ export abstract class SqlContractSerializerBase<TContract extends Contract<SqlSt
     }
 
-    const typesRaw = obj['types'];
+    const typesRaw = rawRecord['types'];
     const hasUnhydratedPostgresEnumEntry =
       typesRaw !== undefined &&
```
