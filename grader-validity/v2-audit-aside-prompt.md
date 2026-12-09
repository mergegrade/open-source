# V2 label audit: 40 'refactor' file changes

You are reviewing commits from open-source projects. For each item below, read the commit subject and the diff of one file, then decide:

**Is this a change that keeps the program's behaviour and aims at clearer or simpler code?**

- Answer **Y** if the change is a behaviour-preserving restructuring, renaming, simplification, deduplication or clean-up of this file.
- Answer **N** if it adds or removes a feature, fixes a bug, changes output, API or behaviour, or is mainly something else (dependency bump, formatting only, moving code to another file without improving it).
- Judge only from what you see. If the diff is cut, judge from the visible part.

Reply with a table only: `| item | Y/N | one-line reason |`, one row per item, all 40 rows.

## Item 1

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

## Item 2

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

## Item 3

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
```
(diff cut at 160 lines)

## Item 4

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

## Item 5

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

## Item 6

Commit subject: ♻️ Simplify internals, remove Pydantic v1 only logic, no longer needed (#14857)
File: `fastapi/_compat/v2.py` (fastapi/fastapi)

```diff
diff --git a/fastapi/_compat/v2.py b/fastapi/_compat/v2.py
index 6c2eec58..57b3d94f 100644
--- a/fastapi/_compat/v2.py
+++ b/fastapi/_compat/v2.py
@@ -2,5 +2,5 @@ import re
 import warnings
 from collections.abc import Sequence
-from copy import copy, deepcopy
+from copy import copy
 from dataclasses import dataclass, is_dataclass
 from enum import Enum
@@ -170,9 +170,9 @@ class ModelField:
         *,
         loc: tuple[Union[int, str], ...] = (),
-    ) -> tuple[Any, Union[list[dict[str, Any]], None]]:
+    ) -> tuple[Any, list[dict[str, Any]]]:
         try:
             return (
                 self._type_adapter.validate_python(value, from_attributes=True),
-                None,
+                [],
             )
         except ValidationError as exc:
@@ -306,92 +306,10 @@ def get_definitions(
             item_description = cast(str, item_def["description"]).split("\f")[0]
             item_def["description"] = item_description
-    new_mapping, new_definitions = _remap_definitions_and_field_mappings(
-        model_name_map=model_name_map,
-        definitions=definitions,  # type: ignore[arg-type]
-        field_mapping=field_mapping,
-    )
-    return new_mapping, new_definitions
-
-
-def _replace_refs(
-    *,
-    schema: dict[str, Any],
-    old_name_to_new_name_map: dict[str, str],
-) -> dict[str, Any]:
-    new_schema = deepcopy(schema)
-    for key, value in new_schema.items():
-        if key == "$ref":
-            value = schema["$ref"]
-            if isinstance(value, str):
-                ref_name = schema["$ref"].split("/")[-1]
-                if ref_name in old_name_to_new_name_map:
-                    new_name = old_name_to_new_name_map[ref_name]
-                    new_schema["$ref"] = REF_TEMPLATE.format(model=new_name)
-            continue
-        if isinstance(value, dict):
-            new_schema[key] = _replace_refs(
-                schema=value,
-                old_name_to_new_name_map=old_name_to_new_name_map,
-            )
-        elif isinstance(value, list):
-            new_value = []
-            for item in value:
-                if isinstance(item, dict):
-                    new_item = _replace_refs(
-                        schema=item,
-                        old_name_to_new_name_map=old_name_to_new_name_map,
-                    )
-                    new_value.append(new_item)
-
-                else:
-                    new_value.append(item)
-            new_schema[key] = new_value
-    return new_schema
-
-
-def _remap_definitions_and_field_mappings(
-    *,
-    model_name_map: ModelNameMap,
-    definitions: dict[str, Any],
-    field_mapping: dict[
-        tuple[ModelField, Literal["validation", "serialization"]], JsonSchemaValue
-    ],
-) -> tuple[
-    dict[tuple[ModelField, Literal["validation", "serialization"]], JsonSchemaValue],
-    dict[str, Any],
-]:
-    old_name_to_new_name_map = {}
-    for field_key, schema in field_mapping.items():
-        model = field_key[0].type_
-        if model not in model_name_map or "$ref" not in schema:
-            continue
-        new_name = model_name_map[model]
-        old_name = schema["$ref"].split("/")[-1]
-        if old_name in {f"{new_name}-Input", f"{new_name}-Output"}:
-            continue
-        old_name_to_new_name_map[old_name] = new_name
-
-    new_field_mapping: dict[
-        tuple[ModelField, Literal["validation", "serialization"]], JsonSchemaValue
-    ] = {}
-    for field_key, schema in field_mapping.items():
-        new_schema = _replace_refs(
-            schema=schema,
-            old_name_to_new_name_map=old_name_to_new_name_map,
-        )
-        new_field_mapping[field_key] = new_schema
-
-    new_definitions = {}
-    for key, value in definitions.items():
-        if key in old_name_to_new_name_map:
-            new_key = old_name_to_new_name_map[key]
-        else:
-            new_key = key
-        new_value = _replace_refs(
-            schema=value,
-            old_name_to_new_name_map=old_name_to_new_name_map,
-        )
-        new_definitions[new_key] = new_value
-    return new_field_mapping, new_definitions
+    # definitions: dict[DefsRef, dict[str, Any]]
+    # but mypy complains about general str in other places that are not declared as
+    # DefsRef, although DefsRef is just str:
+    # DefsRef = NewType('DefsRef', str)
+    # So, a cast to simplify the types here
+    return field_mapping, cast(dict[str, dict[str, Any]], definitions)
 
 
@@ -442,5 +360,5 @@ def serialize_sequence_value(*, field: ModelField, value: Any) -> Sequence[Any]:
 
 
-def get_missing_field_error(loc: tuple[str, ...]) -> dict[str, Any]:
+def get_missing_field_error(loc: tuple[Union[int, str], ...]) -> dict[str, Any]:
     error = ValidationError.from_exception_data(
         "Field required", [{"type": "missing", "loc": loc, "input": {}}]
@@ -500,9 +418,4 @@ def get_model_name_map(unique_models: TypeModelSet) -> dict[TypeModelOrEnum, str
 
 
-def get_compat_model_name_map(fields: list[ModelField]) -> ModelNameMap:
-    flat_models = get_flat_models_from_fields(fields, known_models=set())
-    return get_model_name_map(flat_models)
-
-
 def get_flat_models_from_model(
     model: type["BaseModel"], known_models: Union[TypeModelSet, None] = None
```

## Item 7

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
```
(diff cut at 160 lines)

## Item 8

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

## Item 9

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

## Item 10

Commit subject: refactor: rename isAction to isPossibleServerAction (#77011)
File: `packages/next/src/server/lib/server-action-request-meta.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/server/lib/server-action-request-meta.ts b/packages/next/src/server/lib/server-action-request-meta.ts
index 1e7ab49371..5f4f245456 100644
--- a/packages/next/src/server/lib/server-action-request-meta.ts
+++ b/packages/next/src/server/lib/server-action-request-meta.ts
@@ -11,5 +11,5 @@ export function getServerActionRequestMetadata(
   isMultipartAction: boolean
   isFetchAction: boolean
-  isServerAction: boolean
+  isPossibleServerAction: boolean
 } {
   let actionId: string | null
@@ -36,5 +36,5 @@ export function getServerActionRequestMetadata(
   )
 
-  const isServerAction = Boolean(
+  const isPossibleServerAction = Boolean(
     isFetchAction || isURLEncodedAction || isMultipartAction
   )
@@ -45,11 +45,11 @@ export function getServerActionRequestMetadata(
     isMultipartAction,
     isFetchAction,
-    isServerAction,
+    isPossibleServerAction,
   }
 }
 
-export function getIsServerAction(
+export function getIsPossibleServerAction(
   req: IncomingMessage | BaseNextRequest | NextRequest
 ): boolean {
-  return getServerActionRequestMetadata(req).isServerAction
+  return getServerActionRequestMetadata(req).isPossibleServerAction
 }
```

## Item 11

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

## Item 12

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

## Item 13

Commit subject: refactor: resolve browser trace locations in test run (#11830)
File: `packages/browser/src/node/commands/trace.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/browser/src/node/commands/trace.ts b/packages/browser/src/node/commands/trace.ts
index 69682113..1f4748c7 100644
--- a/packages/browser/src/node/commands/trace.ts
+++ b/packages/browser/src/node/commands/trace.ts
@@ -1,3 +1,3 @@
-import type { BrowserTraceData, BrowserTraceEntry } from '@vitest/utils/trace'
+import type { BrowserTraceData } from '@vitest/utils/trace'
 import type { BrowserCommand } from 'vitest/node'
 import type { SerializedLocator } from '..'
@@ -62,18 +62,7 @@ export const _recordBrowserTrace: BrowserCommand<
   [payload: { testId: string; data: BrowserTraceData }]
 > = async ({ project }, { testId, data }) => {
-  // resolve stack strings → source locations server-side (requires source maps)
-  const entries: BrowserTraceEntry[] = data.entries.map((entry) => {
-    if (!entry.stack || entry.location) {
-      return entry
-    }
-    const stacks = project.browser!.parseStacktrace(entry.stack, { firstOnly: true })
-    if (stacks[0]) {
-      entry.location = stacks[0]
-    }
-    return entry
-  })
   await project.vitest._testRun.recordArtifact(testId, {
     type: 'internal:browserTrace',
-    data: { ...data, entries },
+    data,
   })
 }
```

## Item 14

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

## Item 15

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
```
(diff cut at 160 lines)

## Item 16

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
```
(diff cut at 160 lines)

## Item 17

Commit subject: DOC Refactor cross decomposition example  (#32177)
File: `examples/cross_decomposition/plot_compare_cross_decomposition.py` (scikit-learn/scikit-learn)

```diff
diff --git a/examples/cross_decomposition/plot_compare_cross_decomposition.py b/examples/cross_decomposition/plot_compare_cross_decomposition.py
index 1fce2f70..2e8d07e5 100644
--- a/examples/cross_decomposition/plot_compare_cross_decomposition.py
+++ b/examples/cross_decomposition/plot_compare_cross_decomposition.py
@@ -31,17 +31,18 @@ weak: the point cloud is very spherical.
 import numpy as np
 
+from sklearn.model_selection import train_test_split
+
+rng = np.random.default_rng(42)
+
 n = 500
 # 2 latents vars:
-l1 = np.random.normal(size=n)
-l2 = np.random.normal(size=n)
+l1 = rng.normal(size=n)
+l2 = rng.normal(size=n)
 
 latents = np.array([l1, l1, l2, l2]).T
-X = latents + np.random.normal(size=4 * n).reshape((n, 4))
-Y = latents + np.random.normal(size=4 * n).reshape((n, 4))
+X = latents + rng.normal(size=(n, 4))
+Y = latents + rng.normal(size=(n, 4))
 
-X_train = X[: n // 2]
-Y_train = Y[: n // 2]
-X_test = X[n // 2 :]
-Y_test = Y[n // 2 :]
+X_train, X_test, Y_train, Y_test = train_test_split(X, Y, test_size=0.5, shuffle=False)
 
 print("Corr(X)")
@@ -135,8 +136,8 @@ n = 1000
 q = 3
 p = 10
-X = np.random.normal(size=n * p).reshape((n, p))
+X = rng.normal(size=(n, p))
 B = np.array([[1, 2] + [0] * (p - 2)] * q).T
 # each Yj = 1*X1 + 2*X2 + noize
-Y = np.dot(X, B) + np.random.normal(size=n * q).reshape((n, q)) + 5
+Y = np.dot(X, B) + rng.normal(size=(n, q)) + 5
 
 pls2 = PLSRegression(n_components=3)
@@ -155,6 +156,6 @@ pls2.predict(X)
 n = 1000
 p = 10
-X = np.random.normal(size=n * p).reshape((n, p))
-y = X[:, 0] + 2 * X[:, 1] + np.random.normal(size=n * 1) + 5
+X = rng.normal(size=(n, p))
+y = X[:, 0] + 2 * X[:, 1] + rng.normal(size=n) + 5
 pls1 = PLSRegression(n_components=3)
 pls1.fit(X, y)
```

## Item 18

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
```
(diff cut at 160 lines)

## Item 19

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
```
(diff cut at 160 lines)

## Item 20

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
```
(diff cut at 160 lines)

## Item 21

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

## Item 22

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

## Item 23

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

## Item 24

Commit subject: refactor(worker): set virtual file content in load hook (#20160)
File: `packages/vite/src/node/plugins/worker.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/plugins/worker.ts b/packages/vite/src/node/plugins/worker.ts
index e581aeda..78201ed2 100644
--- a/packages/vite/src/node/plugins/worker.ts
+++ b/packages/vite/src/node/plugins/worker.ts
@@ -263,58 +263,5 @@ export function webWorkerPlugin(config: ResolvedConfig): Plugin {
 
     load: {
-      handler(id) {
-        if (isBuild && workerOrSharedWorkerRE.test(id)) {
-          return ''
-        }
-      },
-    },
-
-    shouldTransformCachedModule({ id }) {
-      if (isBuild && config.build.watch && workerOrSharedWorkerRE.test(id)) {
-        return true
-      }
-    },
-
-    transform: {
-      async handler(raw, id) {
-        const workerFileMatch = workerFileRE.exec(id)
-        if (workerFileMatch) {
-          // if import worker by worker constructor will have query.type
-          // other type will be import worker by esm
-          const workerType = workerFileMatch[1] as WorkerType
-          let injectEnv = ''
-
-          const scriptPath = JSON.stringify(
-            path.posix.join(config.base, ENV_PUBLIC_PATH),
-          )
-
-          if (workerType === 'classic') {
-            injectEnv = `importScripts(${scriptPath})\n`
-          } else if (workerType === 'module') {
-            injectEnv = `import ${scriptPath}\n`
-          } else if (workerType === 'ignore') {
-            if (isBuild) {
-              injectEnv = ''
-            } else {
-              // dynamic worker type we can't know how import the env
-              // so we copy /@vite/env code of server transform result into file header
-              const environment = this.environment
-              const moduleGraph =
-                environment.mode === 'dev' ? environment.moduleGraph : undefined
-              const module = moduleGraph?.getModuleById(ENV_ENTRY)
-              injectEnv = module?.transformResult?.code || ''
-            }
-          }
-          if (injectEnv) {
-            const s = new MagicString(raw)
-            s.prepend(injectEnv + ';\n')
-            return {
-              code: s.toString(),
-              map: s.generateMap({ hires: 'boundary' }),
-            }
-          }
-          return
-        }
-
+      async handler(id) {
         const workerMatch = workerOrSharedWorkerRE.exec(id)
         if (!workerMatch) return
@@ -418,4 +365,52 @@ export function webWorkerPlugin(config: ResolvedConfig): Plugin {
     },
 
+    shouldTransformCachedModule({ id }) {
+      if (isBuild && config.build.watch && workerOrSharedWorkerRE.test(id)) {
+        return true
+      }
+    },
+
+    transform: {
+      async handler(raw, id) {
+        const workerFileMatch = workerFileRE.exec(id)
+        if (workerFileMatch) {
+          // if import worker by worker constructor will have query.type
+          // other type will be import worker by esm
+          const workerType = workerFileMatch[1] as WorkerType
+          let injectEnv = ''
+
+          const scriptPath = JSON.stringify(
+            path.posix.join(config.base, ENV_PUBLIC_PATH),
+          )
+
+          if (workerType === 'classic') {
+            injectEnv = `importScripts(${scriptPath})\n`
+          } else if (workerType === 'module') {
+            injectEnv = `import ${scriptPath}\n`
+          } else if (workerType === 'ignore') {
+            if (isBuild) {
+              injectEnv = ''
+            } else {
+              // dynamic worker type we can't know how import the env
+              // so we copy /@vite/env code of server transform result into file header
+              const environment = this.environment
+              const moduleGraph =
+                environment.mode === 'dev' ? environment.moduleGraph : undefined
+              const module = moduleGraph?.getModuleById(ENV_ENTRY)
+              injectEnv = module?.transformResult?.code || ''
+            }
+          }
+          if (injectEnv) {
+            const s = new MagicString(raw)
+            s.prepend(injectEnv + ';\n')
+            return {
+              code: s.toString(),
+              map: s.generateMap({ hires: 'boundary' }),
+            }
+          }
+        }
+      },
+    },
+
     renderChunk(code, chunk, outputOptions) {
       let s: MagicString
```

## Item 25

Commit subject: CLN: Refactor repr logic in Expression._with_op (#63502)
File: `pandas/core/col.py` (pandas-dev/pandas)

```diff
diff --git a/pandas/core/col.py b/pandas/core/col.py
index ad9271c6..7d21ce03 100644
--- a/pandas/core/col.py
+++ b/pandas/core/col.py
@@ -97,24 +97,7 @@ class Expression:
         return self._func(df)
 
-    def _with_op(self, op: str, other: Any) -> Expression:
-        op_symbol = _OP_SYMBOLS.get(op, op)
-
-        if op == "__getitem__":
-            needs_parentheses = False
-            repr_str = f"{self!r}[{other!r}]"
-        else:
-            needs_parentheses = True
-            self_repr = f"{self!r}"
-            if self._needs_parentheses:
-                self_repr = f"({self_repr})"
-            other_repr = f"{other!r}"
-            if isinstance(other, Expression) and other._needs_parentheses:
-                other_repr = f"({other_repr})"
-
-            if op.startswith("__r"):
-                repr_str = f"{other_repr} {op_symbol} {self_repr}"
-            else:
-                repr_str = f"{self_repr} {op_symbol} {other_repr}"
-
+    def _with_op(
+        self, op: str, other: Any, repr_str: str, needs_parentheses: bool = True
+    ) -> Expression:
         if isinstance(other, Expression):
             return Expression(
@@ -132,77 +115,112 @@ class Expression:
             )
 
+    def _maybe_wrap_parentheses(self, other: Any) -> tuple[str, str]:
+        if self._needs_parentheses:
+            self_repr = f"({self!r})"
+        else:
+            self_repr = f"{self!r}"
+        if isinstance(other, Expression) and other._needs_parentheses:
+            other_repr = f"({other!r})"
+        else:
+            other_repr = f"{other!r}"
+        return self_repr, other_repr
+
     # Binary ops
     def __add__(self, other: Any) -> Expression:
-        return self._with_op("__add__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__add__", other, f"{self_repr} + {other_repr}")
 
     def __radd__(self, other: Any) -> Expression:
-        return self._with_op("__radd__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__radd__", other, f"{other_repr} + {self_repr}")
 
     def __sub__(self, other: Any) -> Expression:
-        return self._with_op("__sub__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__sub__", other, f"{self_repr} - {other_repr}")
 
     def __rsub__(self, other: Any) -> Expression:
-        return self._with_op("__rsub__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__rsub__", other, f"{other_repr} - {self_repr}")
 
     def __mul__(self, other: Any) -> Expression:
-        return self._with_op("__mul__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__mul__", other, f"{self_repr} * {other_repr}")
 
     def __rmul__(self, other: Any) -> Expression:
-        return self._with_op("__rmul__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__rmul__", other, f"{other_repr} * {self_repr}")
 
     def __truediv__(self, other: Any) -> Expression:
-        return self._with_op("__truediv__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__truediv__", other, f"{self_repr} / {other_repr}")
 
     def __rtruediv__(self, other: Any) -> Expression:
-        return self._with_op("__rtruediv__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__rtruediv__", other, f"{other_repr} / {self_repr}")
 
     def __floordiv__(self, other: Any) -> Expression:
-        return self._with_op("__floordiv__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__floordiv__", other, f"{self_repr} // {other_repr}")
 
     def __rfloordiv__(self, other: Any) -> Expression:
-        return self._with_op("__rfloordiv__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__rfloordiv__", other, f"{other_repr} // {self_repr}")
 
     def __ge__(self, other: Any) -> Expression:
-        return self._with_op("__ge__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__ge__", other, f"{self_repr} >= {other_repr}")
 
     def __gt__(self, other: Any) -> Expression:
-        return self._with_op("__gt__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__gt__", other, f"{self_repr} > {other_repr}")
 
     def __le__(self, other: Any) -> Expression:
-        return self._with_op("__le__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__le__", other, f"{self_repr} <= {other_repr}")
 
     def __lt__(self, other: Any) -> Expression:
-        return self._with_op("__lt__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__lt__", other, f"{self_repr} < {other_repr}")
 
     def __eq__(self, other: object) -> Expression:  # type: ignore[override]
-        return self._with_op("__eq__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__eq__", other, f"{self_repr} == {other_repr}")
 
     def __ne__(self, other: object) -> Expression:  # type: ignore[override]
-        return self._with_op("__ne__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__ne__", other, f"{self_repr} != {other_repr}")
 
     def __mod__(self, other: Any) -> Expression:
-        return self._with_op("__mod__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__mod__", other, f"{self_repr} % {other_repr}")
 
     def __rmod__(self, other: Any) -> Expression:
-        return self._with_op("__rmod__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__rmod__", other, f"{other_repr} % {self_repr}")
 
     # Logical ops
     def __and__(self, other: Any) -> Expression:
-        return self._with_op("__and__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__and__", other, f"{self_repr} & {other_repr}")
 
     def __rand__(self, other: Any) -> Expression:
-        return self._with_op("__rand__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__rand__", other, f"{other_repr} & {self_repr}")
 
     def __or__(self, other: Any) -> Expression:
-        return self._with_op("__or__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__or__", other, f"{self_repr} | {other_repr}")
 
     def __ror__(self, other: Any) -> Expression:
-        return self._with_op("__ror__", other)
+        self_repr, other_repr = self._maybe_wrap_parentheses(other)
+        return self._with_op("__ror__", other, f"{other_repr} | {self_repr}")
 
     def __xor__(self, other: Any) -> Expression:
-        return self._with_op("__xor__", other)
```
(diff cut at 160 lines)

## Item 26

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

## Item 27

Commit subject: Gemma 3: Adding explicit GenerationConfig and refactoring conversion … (#36833)
File: `src/transformers/models/gemma3/convert_gemma3_weights_orbax_to_hf.py` (huggingface/transformers)

```diff
diff --git a/src/transformers/models/gemma3/convert_gemma3_weights_orbax_to_hf.py b/src/transformers/models/gemma3/convert_gemma3_weights_orbax_to_hf.py
index 28c0192cc..2d8ecf4ac 100644
--- a/src/transformers/models/gemma3/convert_gemma3_weights_orbax_to_hf.py
+++ b/src/transformers/models/gemma3/convert_gemma3_weights_orbax_to_hf.py
@@ -21,9 +21,7 @@ python -m transformers.models.gemma3.convert_gemma3_weights_orbax_to_hf \
     --tokenizer_path="$HOME/gemma3/tokenizer/gemma3_cleaned_262144_v2.spiece.model" \
     --checkpoint_path="$HOME/gemma3/gemma3_4b_pt_orbax/" \
-    --output_path="$HOME/gemma3/gemma3_4b_pt_safetensors/" \
-    --precision='bfloat16'
+    --output_path="$HOME/gemma3/gemma3_4b_pt_safetensors/"
 """
 
-import dataclasses
 from collections.abc import Iterator, Sequence
 from typing import Any
@@ -36,17 +34,16 @@ from absl import app, flags, logging
 from orbax import checkpoint as obc
 
-from ...image_utils import PILImageResampling
-from ..gemma import GemmaTokenizerFast
-from . import (
+from transformers import (
+    Gemma3Config,
     Gemma3ForCausalLM,
     Gemma3ForConditionalGeneration,
     Gemma3ImageProcessor,
     Gemma3Processor,
-)
-from .configuration_gemma3 import (
-    Gemma3Config,
     Gemma3TextConfig,
+    GemmaTokenizerFast,
+    GenerationConfig,
     SiglipVisionConfig,
 )
+from transformers.image_utils import PILImageResampling
 
 
@@ -96,9 +93,5 @@ _CHAT_TEMPLATE = """{{ bos_token }}
 """
 
-_DTYPES = {
-    "float32": torch.float32,
-    "bfloat16": torch.bfloat16,
-    "float16": torch.float16,
-}
+_DTYPES = {"float32", "bfloat16", "float16"}
 
 _SIGLIP_BASE = "SigLiPFromPatches_0/siglip_encoder"
@@ -210,5 +203,5 @@ _VARIANTS = {
 # ==== Flags ====
 
-CHECKPOINT_PATH = flags.DEFINE_string(
+_CHECKPOINT_PATH = flags.DEFINE_string(
     name="checkpoint_path",
     default=None,
@@ -217,9 +210,9 @@ CHECKPOINT_PATH = flags.DEFINE_string(
 )
 
-INCLUDE_CHAT_TEMPLATE = flags.DEFINE_bool(
+_INCLUDE_CHAT_TEMPLATE = flags.DEFINE_bool(
     name="include_chat_template", default=False, help="If true, will save the default chat template with the tokenizer"
 )
 
-OUTPUT_PATH = flags.DEFINE_string(
+_OUTPUT_PATH = flags.DEFINE_string(
     name="output_path",
     default=None,
@@ -228,22 +221,12 @@ OUTPUT_PATH = flags.DEFINE_string(
 )
 
-PRECISION = flags.DEFINE_enum(
-    name="precision",
-    default=None,
+_TRANSFORMER_DTYPE = flags.DEFINE_enum(
+    name="text_dtype",
+    default="bfloat16",
     help="The floating point precision (aka dtype) of the model.",
-    enum_values=set(_DTYPES.keys()),
-    required=True,
-)
-
-_TEXT_ONLY = flags.DEFINE_bool(
-    name="text_only",
-    default=False,
-    help=(
-        "If True, the model is loaded and saved as a Gemma3ForCausalLM, "
-        "otherwise model saed as Gemma3ForConditionalGeneration."
-    ),
+    enum_values=_DTYPES,
 )
 
-TOKENIZER_PATH = flags.DEFINE_string(
+_TOKENIZER_PATH = flags.DEFINE_string(
     name="tokenizer_path",
     default=None,
@@ -259,4 +242,17 @@ _VARIANT = flags.DEFINE_enum(
 )
 
+_VERBOSE = flags.DEFINE_bool(
+    name="verbose",
+    default=False,
+    help="If true, log the path, shape, and dtype of every converted layer.",
+)
+
+_VISION_DTYPE = flags.DEFINE_enum(
+    name="vision_dtype",
+    default="float32",
+    help="The floating point precision (aka dtype) of the model.",
+    enum_values=_DTYPES,
+)
+
 
 def convert_siglip_weight(
@@ -344,6 +340,4 @@ def convert_siglip_weight(
         raise ValueError(f"Unexpected path `{path}`.")
 
-    if "vision" in normalized_path:
-        print(normalized_path)
     return normalized_path, updated_weights
 
@@ -370,5 +364,5 @@ def convert_transformer_weights(
             converted_paths = ["language_model.model.embed_tokens.weight"]
 
-            if not _TEXT_ONLY.value:
+            if _VARIANT.value != _VARIANT_GEMMA_3_1B:
                 # Gemma3 model doesn't have image soft token in input and output embeddings, resize to avoid bugs we had with Mllama
                 pre_expansion_embeddings = weights
@@ -379,10 +373,10 @@ def convert_transformer_weights(
 
             converted_weights = [weights]
-        elif _TEXT_ONLY.value or prop in ("mm_output_embedding", "mm_input_embedding_extra"):
+        elif _VARIANT.value == _VARIANT_GEMMA_3_1B or prop in ("mm_output_embedding", "mm_input_embedding_extra"):
             return zip([], [])
         else:
             raise ValueError(f"Unexpected member, {prop}, in Embedder.")
     elif path.startswith(f"{_TRANSFORMER_EMBEDDER}/mm"):
-        if _TEXT_ONLY.value:
+        if _VARIANT.value == _VARIANT_GEMMA_3_1B:
             return zip([], [])
 
@@ -464,15 +458,5 @@ def convert_transformer_weights(
 
 
-@dataclasses.dataclass(frozen=True)
-class ConversionResult:
-    state_tree: dict[str, torch.Tensor]
-    config: Gemma3Config
-
-
-def convert(
-    checkpoint_path: str,
-    config: Gemma3Config,
-    target_dtype: torch.dtype,
-) -> ConversionResult:
+def convert(checkpoint_path: str, config: Gemma3Config) -> dict[str, torch.Tensor]:
     """Loads Orbax checkpoint from `input_path` and converts it to HF tree."""
     checkpointer = obc.PyTreeCheckpointer()
@@ -480,13 +464,13 @@ def convert(
     hf_tree: dict[str, torch.Tensor] = {}
```
(diff cut at 160 lines)

## Item 28

Commit subject: Refactor AdvancedSearchToggle and SearchBar components for improved clarity and functionality (#71470)
File: `airflow-core/src/airflow/ui/src/components/SearchBar.tsx` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/ui/src/components/SearchBar.tsx b/airflow-core/src/airflow/ui/src/components/SearchBar.tsx
index 57981808c6..d16251af8e 100644
--- a/airflow-core/src/airflow/ui/src/components/SearchBar.tsx
+++ b/airflow-core/src/airflow/ui/src/components/SearchBar.tsx
@@ -17,8 +17,8 @@
  * under the License.
  */
-import { CloseButton, HStack, Input, InputGroup, Kbd, type InputGroupProps } from "@chakra-ui/react";
+import { Box, Icon, Input, InputGroup, type InputGroupProps } from "@chakra-ui/react";
 import { useEffect, useRef, useState, type ChangeEvent } from "react";
 import { useTranslation } from "react-i18next";
-import { FiSearch } from "react-icons/fi";
+import { FiSearch, FiX } from "react-icons/fi";
 import { useDebouncedCallback } from "use-debounce";
 
@@ -28,4 +28,6 @@ import { useShortcut } from "src/hooks/useShortcut";
 import { getMetaKey } from "src/utils";
 
+import { IconButton } from "./ui";
+
 const debounceDelay = 200;
 
@@ -84,33 +86,32 @@ export const SearchBar = ({
   });
 
-  const inputGroup = (
+  return (
     <InputGroup
       colorPalette="brand"
       {...props}
       endElement={
-        <>
-          {Boolean(value) ? (
-            <CloseButton
-              aria-label={translate("search.clear")}
-              data-testid="clear-search"
-              onClick={clearSearch}
-              size="xs"
-            />
-          ) : undefined}
-          {!hotkeyDisabled && (
-            <Kbd size="sm">
-              {metaKey}
-              {translate("search.hotkey")}
-            </Kbd>
-          )}
-        </>
+        Boolean(value) || advancedSearch ? (
+          <Box alignItems="center" bg="bg" display="flex" gap={1} mr={-2}>
+            {Boolean(value) ? (
+              <IconButton
+                data-testid="clear-search"
+                label={translate("search.clear")}
+                onClick={clearSearch}
+                size="xs"
+                variant="ghost"
+              >
+                <FiX />
+              </IconButton>
+            ) : undefined}
+            {advancedSearch ? <AdvancedSearchToggle size="xs" {...advancedSearch} /> : undefined}
+          </Box>
+        ) : undefined
       }
-      startElement={<FiSearch />}
+      startElement={<Icon as={FiSearch} color="fg.subtle" />}
     >
       <Input
         data-testid="search-dags"
         onChange={onSearchChange}
-        placeholder={placeholder}
-        pr={150}
+        placeholder={`${placeholder}${hotkeyDisabled ? undefined : ` (${metaKey}${translate("search.hotkey")})`}`}
         ref={searchRef}
         value={value}
@@ -118,14 +119,3 @@ export const SearchBar = ({
     </InputGroup>
   );
-
-  if (!advancedSearch) {
-    return inputGroup;
-  }
-
-  return (
-    <HStack alignItems="center" gap={2}>
-      {inputGroup}
-      <AdvancedSearchToggle {...advancedSearch} />
-    </HStack>
-  );
 };
```

## Item 29

Commit subject: Refactor: Decouple request store creation from `req` / `res` (#93499)
File: `packages/next/src/server/async-storage/request-store.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/server/async-storage/request-store.ts b/packages/next/src/server/async-storage/request-store.ts
index 27d66f7212..d72b2c268c 100644
--- a/packages/next/src/server/async-storage/request-store.ts
+++ b/packages/next/src/server/async-storage/request-store.ts
@@ -77,4 +77,37 @@ type RequestResponsePair =
   | { req: NextRequest; res: undefined } // in an api route or middleware
 
+/**
+ * The fields the request store actually reads from `req` / `res`. Decoupling
+ * the store's construction from `IncomingMessage` / `BaseNextRequest` /
+ * `NextRequest` lets it be built without a real `req`/`res` (e.g. by the `'use
+ * cache'` deadlock probe worker, which only has a serializable snapshot of the
+ * outer request).
+ */
+export type RequestStoreInputs = {
+  phase: RequestStore['phase']
+  /**
+   * Raw headers, either as a Web `Headers` instance or Node's
+   * `IncomingHttpHeaders`.
+   */
+  headers: Headers | IncomingHttpHeaders
+  /**
+   * Called whenever userspace mutates cookies (via `cookies().set(...)` etc.).
+   * Real renders wire this to `res.setHeader('Set-Cookie', cookies)`. Pass
+   * `undefined` for callers without a response (e.g. probe workers). Cookie
+   * writes during `'render'` are still gated by
+   * `MutableRequestCookiesAdapter`'s phase guard, so leaving this off doesn't
+   * silently accept writes that would otherwise be rejected.
+   */
+  onUpdateCookies: ((cookies: string[]) => void) | undefined
+  url: { pathname: string; search?: string }
+  rootParams: Params
+  implicitTags: ImplicitTags
+  renderResumeDataCache: RenderResumeDataCache | null
+  previewProps: WrapperRenderOpts['previewProps']
+  isHmrRefresh: boolean | undefined
+  serverComponentsHmrCache: ServerComponentsHmrCache | undefined
+  fallbackParams: OpaqueFallbackRouteParams | null | undefined
+}
+
 /**
  * If middleware set cookies in this request (indicated by `x-middleware-set-cookie`),
@@ -83,12 +116,16 @@ type RequestResponsePair =
  */
 function mergeMiddlewareCookies(
-  req: RequestContext['req'],
+  headers: Headers | IncomingHttpHeaders,
   existingCookies: RequestCookies | ResponseCookies
 ) {
+  // TODO: this only fires for `IncomingHttpHeaders`; `Headers` instances
+  // silently fall through (the `in` check and bracket access don't reach header
+  // values stored in internal slots). Confirm whether edge / Web `Headers`
+  // callers need this merge or already handle it elsewhere.
   if (
-    'x-middleware-set-cookie' in req.headers &&
-    typeof req.headers['x-middleware-set-cookie'] === 'string'
+    'x-middleware-set-cookie' in headers &&
+    typeof headers['x-middleware-set-cookie'] === 'string'
   ) {
-    const setCookieValue = req.headers['x-middleware-set-cookie']
+    const setCookieValue = headers['x-middleware-set-cookie']
     const responseHeaders = new Headers()
 
@@ -119,19 +156,24 @@ export function createRequestStoreForRender(
   fallbackParams: OpaqueFallbackRouteParams | null
 ): RequestStore {
-  return createRequestStoreImpl(
+  return createRequestStore({
     // Pages start in render phase by default
-    'render',
-    req,
-    res,
+    phase: 'render',
+    headers: req.headers,
+    onUpdateCookies:
+      onUpdateCookies ??
+      (res
+        ? (cookies: string[]) => {
+            res.setHeader('Set-Cookie', cookies)
+          }
+        : undefined),
     url,
     rootParams,
     implicitTags,
-    onUpdateCookies,
     renderResumeDataCache,
     previewProps,
     isHmrRefresh,
     serverComponentsHmrCache,
-    fallbackParams
-  )
+    fallbackParams,
+  })
 }
 
@@ -143,40 +185,41 @@ export function createRequestStoreForAPI(
   previewProps: WrapperRenderOpts['previewProps']
 ): RequestStore {
-  return createRequestStoreImpl(
+  return createRequestStore({
     // API routes start in action phase by default
-    'action',
-    req,
-    undefined,
+    phase: 'action',
+    headers: req.headers,
+    onUpdateCookies,
     url,
-    {},
+    rootParams: {},
     implicitTags,
-    onUpdateCookies,
-    null,
+    renderResumeDataCache: null,
     previewProps,
-    false,
-    undefined,
-    null
-  )
+    isHmrRefresh: false,
+    serverComponentsHmrCache: undefined,
+    fallbackParams: null,
+  })
 }
 
-function createRequestStoreImpl(
-  phase: RequestStore['phase'],
-  req: RequestContext['req'],
-  res: RequestContext['res'],
-  url: RequestContext['url'],
-  rootParams: Params,
-  implicitTags: RequestContext['implicitTags'],
-  onUpdateCookies: RenderOpts['onUpdateCookies'],
-  renderResumeDataCache: RenderResumeDataCache | null,
-  previewProps: WrapperRenderOpts['previewProps'],
-  isHmrRefresh: RequestContext['isHmrRefresh'],
-  serverComponentsHmrCache: RequestContext['serverComponentsHmrCache'],
-  fallbackParams: OpaqueFallbackRouteParams | null | undefined
-): RequestStore {
-  function defaultOnUpdateCookies(cookies: string[]) {
-    if (res) {
-      res.setHeader('Set-Cookie', cookies)
-    }
-  }
+/**
+ * Build a `RequestStore` from a serializable, request-shaped input. Used
+ * directly by the existing `createRequestStoreForRender` /
+ * `createRequestStoreForAPI` wrappers, and by side-process consumers like the
+ * `'use cache'` deadlock probe worker that don't have a real `req`/`res` pair
+ * but do have a forwarded snapshot of the outer request's headers etc.
+ */
+export function createRequestStore(inputs: RequestStoreInputs): RequestStore {
+  const {
+    phase,
+    headers,
+    onUpdateCookies,
+    url,
+    rootParams,
+    implicitTags,
+    renderResumeDataCache,
```
(diff cut at 160 lines)

## Item 30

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

## Item 31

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

## Item 32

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

## Item 33

Commit subject: refactor(postgres/control): use `ifDefined()` for conditional `clientOptions` spreads
File: `packages/3-extensions/postgres/src/exports/control.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/postgres/src/exports/control.ts b/packages/3-extensions/postgres/src/exports/control.ts
index 330f46f620..0b9526d007 100644
--- a/packages/3-extensions/postgres/src/exports/control.ts
+++ b/packages/3-extensions/postgres/src/exports/control.ts
@@ -17,4 +17,5 @@ import postgresDriver from '@prisma-next/driver-postgres/control';
 import sql from '@prisma-next/family-sql/control';
 import postgres from '@prisma-next/target-postgres/control';
+import { ifDefined } from '@prisma-next/utils/defined';
 
 export interface PostgresControlClientOptions {
@@ -40,6 +41,6 @@ export function createPostgresControlClient(
     adapter: postgresAdapter,
     driver: postgresDriver,
-    ...(options.connection !== undefined ? { connection: options.connection } : {}),
-    ...(options.extensionPacks !== undefined ? { extensionPacks: options.extensionPacks } : {}),
+    ...ifDefined('connection', options.connection),
+    ...ifDefined('extensionPacks', options.extensionPacks),
   };
   return createControlClient(clientOptions);
```

## Item 34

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

## Item 35

Commit subject: refactor(ui): remove explorer `queueMicrotask` logic (#10980)
File: `packages/ui/client/composables/explorer/tree.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/ui/client/composables/explorer/tree.ts b/packages/ui/client/composables/explorer/tree.ts
index b8a8ae66..f509274f 100644
--- a/packages/ui/client/composables/explorer/tree.ts
+++ b/packages/ui/client/composables/explorer/tree.ts
@@ -79,4 +79,5 @@ export class ExplorerTree {
   startRun() {
     this.startTime = performance.now()
+    // TODO: Replace this bootstrap/run fallback with explicit lifecycle handling.
     this.resumeEndRunId = setTimeout(() => this.endRun(), this.resumeEndTimeout)
     this.collect(true, false)
@@ -88,5 +89,5 @@ export class ExplorerTree {
       clearTimeout(this.resumeEndRunId)
       this.onTaskUpdateCalled = true
-      this.collect(true, false, false)
+      this.collect(true, false)
       this.rafCollector.resume()
     }
@@ -98,5 +99,5 @@ export class ExplorerTree {
       clearTimeout(this.resumeEndRunId)
       this.onTaskUpdateCalled = true
-      this.collect(true, false, false)
+      this.collect(true, false)
       this.rafCollector.resume()
     }
@@ -140,41 +141,20 @@ export class ExplorerTree {
    * @param start Reset summary counters before updates when true; skip the reset when false.
    * @param end Traverse every file and finalize the run when true; process only pending files when false.
-   * @param task Invoke the collector in a microtask when true; invoke it immediately when false.
    */
-  private collect(start: boolean, end: boolean, task = true) {
-    if (task) {
-      queueMicrotask(() => {
-        runCollect(
-          start,
-          end,
-          this.summary,
-          searchMatcher.value.matcher,
-          {
-            failed: filter.failed,
-            success: filter.success,
-            skipped: filter.skipped,
-            slow: filter.slow,
-            onlyTests: filter.onlyTests,
-          },
-          end ? this.executionTime : performance.now() - this.startTime,
-        )
-      })
-    }
-    else {
-      runCollect(
-        start,
-        end,
-        this.summary,
-        searchMatcher.value.matcher,
-        {
-          failed: filter.failed,
-          success: filter.success,
-          skipped: filter.skipped,
-          slow: filter.slow,
-          onlyTests: filter.onlyTests,
-        },
-        end ? this.executionTime : performance.now() - this.startTime,
-      )
-    }
+  private collect(start: boolean, end: boolean) {
+    runCollect(
+      start,
+      end,
+      this.summary,
+      searchMatcher.value.matcher,
+      {
+        failed: filter.failed,
+        success: filter.success,
+        skipped: filter.skipped,
+        slow: filter.slow,
+        onlyTests: filter.onlyTests,
+      },
+      end ? this.executionTime : performance.now() - this.startTime,
+    )
   }
 
@@ -195,48 +175,38 @@ export class ExplorerTree {
 
   collapseNode(id: string) {
-    queueMicrotask(() => {
-      runCollapseNode(id)
-    })
+    runCollapseNode(id)
   }
 
   expandNode(id: string) {
-    queueMicrotask(() => {
-      runExpandNode(id, searchMatcher.value.matcher, {
-        failed: filter.failed,
-        success: filter.success,
-        skipped: filter.skipped,
-        slow: filter.slow,
-        onlyTests: filter.onlyTests,
-      })
+    runExpandNode(id, searchMatcher.value.matcher, {
+      failed: filter.failed,
+      success: filter.success,
+      skipped: filter.skipped,
+      slow: filter.slow,
+      onlyTests: filter.onlyTests,
     })
   }
 
   collapseAllNodes() {
-    queueMicrotask(() => {
-      runCollapseAllTask()
-    })
+    runCollapseAllTask()
   }
 
   expandAllNodes() {
-    queueMicrotask(() => {
-      runExpandAll(searchMatcher.value.matcher, {
-        failed: filter.failed,
-        success: filter.success,
-        skipped: filter.skipped,
-        slow: filter.slow,
-        onlyTests: filter.onlyTests,
-      })
+    runExpandAll(searchMatcher.value.matcher, {
+      failed: filter.failed,
+      success: filter.success,
+      skipped: filter.skipped,
+      slow: filter.slow,
+      onlyTests: filter.onlyTests,
     })
   }
 
   filterNodes() {
-    queueMicrotask(() => {
-      runFilter(searchMatcher.value.matcher, {
-        failed: filter.failed,
-        success: filter.success,
-        skipped: filter.skipped,
-        slow: filter.slow,
-        onlyTests: filter.onlyTests,
-      })
+    runFilter(searchMatcher.value.matcher, {
+      failed: filter.failed,
+      success: filter.success,
+      skipped: filter.skipped,
+      slow: filter.slow,
+      onlyTests: filter.onlyTests,
     })
   }
```

## Item 36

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

## Item 37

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

## Item 38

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

## Item 39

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

## Item 40

Commit subject: refactor(astro): Replaced generic `Error` throws with `AstroError` (#13759)
File: `packages/astro/src/content/loaders/file.ts` (withastro/astro)

```diff
diff --git a/packages/astro/src/content/loaders/file.ts b/packages/astro/src/content/loaders/file.ts
index f64679bb1..5910b7464 100644
--- a/packages/astro/src/content/loaders/file.ts
+++ b/packages/astro/src/content/loaders/file.ts
@@ -4,4 +4,5 @@ import yaml from 'js-yaml';
 import { posixRelative } from '../utils.js';
 import type { Loader, LoaderContext } from './types.js';
+import { AstroError } from '../../core/errors/index.js';
 
 interface FileOptions {
@@ -22,6 +23,8 @@ interface FileOptions {
 export function file(fileName: string, options?: FileOptions): Loader {
 	if (fileName.includes('*')) {
-		// TODO: AstroError
-		throw new Error('Glob patterns are not supported in `file` loader. Use `glob` loader instead.');
+		throw new AstroError({
+			name: 'Glob Pattern Error',
+			message: 'Glob patterns are not supported in `file` loader. Use `glob` loader instead.',
+		});
 	}
 
@@ -40,8 +43,8 @@ export function file(fileName: string, options?: FileOptions): Loader {
 
 	if (parse === null) {
-		// TODO: AstroError
-		throw new Error(
-			`No parser found for file '${fileName}'. Try passing a parser to the \`file\` loader.`,
-		);
+		throw new AstroError({
+			name: 'Parser Not Found',
+			message: `No parser found for file '${fileName}'. Try passing a parser to the \`file\` loader.`,
+		});
 	}
 
```
