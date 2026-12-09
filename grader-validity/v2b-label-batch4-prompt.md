# V2b labels, batch 4: 40 'refactor' file changes

You are reviewing commits from open-source projects. For each item below, read the commit subject and the diff of one file, then decide:

**Is this a change that keeps the program's behaviour and aims at clearer or simpler code?**

- Answer **Y** if the change is a behaviour-preserving restructuring, renaming, simplification, deduplication or clean-up of this file.
- Answer **N** if it adds or removes a feature, fixes a bug, changes output, API or behaviour, or is mainly something else (dependency bump, formatting only, moving code to another file without improving it).
- Judge only from what you see. If the diff is cut, judge from the visible part.

Reply with a table only: `| item | Y/N | one-line reason |`, one row per item, all 40 rows. Use the item numbers as written.

## Item 121

Commit subject: clean up control-instance.ts and introspect-schema.ts
File: `packages/3-mongo-target/2-mongo-adapter/src/core/introspect-schema.ts` (prisma/prisma)

```diff
diff --git a/packages/3-mongo-target/2-mongo-adapter/src/core/introspect-schema.ts b/packages/3-mongo-target/2-mongo-adapter/src/core/introspect-schema.ts
index 43f2f8cad5..edc226da34 100644
--- a/packages/3-mongo-target/2-mongo-adapter/src/core/introspect-schema.ts
+++ b/packages/3-mongo-target/2-mongo-adapter/src/core/introspect-schema.ts
@@ -30,15 +30,13 @@ function parseIndex(doc: Document): MongoSchemaIndex {
   return new MongoSchemaIndex({
     keys: parseIndexKeys(keySpec),
-    unique: (doc['unique'] as boolean | undefined) ?? undefined,
-    sparse: (doc['sparse'] as boolean | undefined) ?? undefined,
-    expireAfterSeconds: (doc['expireAfterSeconds'] as number | undefined) ?? undefined,
-    partialFilterExpression:
-      (doc['partialFilterExpression'] as Record<string, unknown> | undefined) ?? undefined,
-    wildcardProjection:
-      (doc['wildcardProjection'] as Record<string, 0 | 1> | undefined) ?? undefined,
-    collation: (doc['collation'] as Record<string, unknown> | undefined) ?? undefined,
-    weights: (doc['weights'] as Record<string, number> | undefined) ?? undefined,
-    default_language: (doc['default_language'] as string | undefined) ?? undefined,
-    language_override: (doc['language_override'] as string | undefined) ?? undefined,
+    unique: doc['unique'] as boolean | undefined,
+    sparse: doc['sparse'] as boolean | undefined,
+    expireAfterSeconds: doc['expireAfterSeconds'] as number | undefined,
+    partialFilterExpression: doc['partialFilterExpression'] as Record<string, unknown> | undefined,
+    wildcardProjection: doc['wildcardProjection'] as Record<string, 0 | 1> | undefined,
+    collation: doc['collation'] as Record<string, unknown> | undefined,
+    weights: doc['weights'] as Record<string, number> | undefined,
+    default_language: doc['default_language'] as string | undefined,
+    language_override: doc['language_override'] as string | undefined,
   });
 }
```

## Item 122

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
(diff cut at 160 lines)
```

## Item 123

Commit subject: refactor[devtools]: update css for settings and support css variables in shadow dom scnenario (#33487)
File: `packages/react-devtools-shared/src/devtools/views/Settings/GeneralSettings.js` (facebook/react)

```diff
diff --git a/packages/react-devtools-shared/src/devtools/views/Settings/GeneralSettings.js b/packages/react-devtools-shared/src/devtools/views/Settings/GeneralSettings.js
index 098845a5..264cc05e 100644
--- a/packages/react-devtools-shared/src/devtools/views/Settings/GeneralSettings.js
+++ b/packages/react-devtools-shared/src/devtools/views/Settings/GeneralSettings.js
@@ -47,15 +47,14 @@ export default function GeneralSettings(_: {}): React.Node {
 
   return (
-    <div className={styles.Settings}>
+    <div className={styles.SettingList}>
       {isInternalFacebookBuild && (
-        <div className={styles.Setting}>
+        <div className={styles.SettingWrapper}>
           This is an internal build of React DevTools for Meta
         </div>
       )}
 
-      <div className={styles.Setting}>
+      <div className={styles.SettingWrapper}>
         <div className={styles.RadioLabel}>Theme</div>
         <select
-          className={styles.Select}
           value={theme}
           onChange={({currentTarget}) => setTheme(currentTarget.value)}>
@@ -66,8 +65,7 @@ export default function GeneralSettings(_: {}): React.Node {
       </div>
 
-      <div className={styles.Setting}>
+      <div className={styles.SettingWrapper}>
         <div className={styles.RadioLabel}>Display density</div>
         <select
-          className={styles.Select}
           value={displayDensity}
           onChange={({currentTarget}) =>
@@ -80,6 +78,6 @@ export default function GeneralSettings(_: {}): React.Node {
 
       {supportsTraceUpdates && (
-        <div className={styles.Setting}>
-          <label>
+        <div className={styles.SettingWrapper}>
+          <label className={styles.SettingRow}>
             <input
               type="checkbox"
@@ -88,6 +86,7 @@ export default function GeneralSettings(_: {}): React.Node {
                 setTraceUpdatesEnabled(currentTarget.checked)
               }
-            />{' '}
-            Highlight updates when components render.
+              className={styles.SettingRowCheckbox}
+            />
+            Highlight updates when components render
           </label>
         </div>
```

## Item 124

Commit subject: refactor(mongo): read contributions from ContractSourceContext in mongoContract()
File: `packages/2-mongo-family/2-authoring/contract-psl/src/provider.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo-family/2-authoring/contract-psl/src/provider.ts b/packages/2-mongo-family/2-authoring/contract-psl/src/provider.ts
index 70597d7a2e..9674a98c32 100644
--- a/packages/2-mongo-family/2-authoring/contract-psl/src/provider.ts
+++ b/packages/2-mongo-family/2-authoring/contract-psl/src/provider.ts
@@ -10,10 +10,9 @@ import { createMongoScalarTypeDescriptors } from './scalar-type-descriptors';
 export interface MongoContractOptions {
   readonly output?: string;
-  readonly scalarTypeDescriptors?: ReadonlyMap<string, string>;
 }
 
 export function mongoContract(schemaPath: string, options?: MongoContractOptions): ContractConfig {
   return {
-    source: async (_context: ContractSourceContext) => {
+    source: async (context: ContractSourceContext) => {
       const absoluteSchemaPath = resolve(schemaPath);
       let schema: string;
@@ -40,7 +39,13 @@ export function mongoContract(schemaPath: string, options?: MongoContractOptions
       });
 
+      const scalarTypeDescriptors =
+        context.pslScalarTypeDescriptors.size > 0
+          ? context.pslScalarTypeDescriptors
+          : createMongoScalarTypeDescriptors();
+
       const interpreted = interpretPslDocumentToMongoContract({
         document,
-        scalarTypeDescriptors: options?.scalarTypeDescriptors ?? createMongoScalarTypeDescriptors(),
+        scalarTypeDescriptors,
+        codecLookup: context.codecLookup,
       });
       if (!interpreted.ok) {
```

## Item 125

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

## Item 126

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

## Item 127

Commit subject: refactor(example): remove todo comment and normalize network errors (#13755)
File: `examples/ssr/src/api.ts` (withastro/astro)

```diff
diff --git a/examples/ssr/src/api.ts b/examples/ssr/src/api.ts
index 74e09eb73..2d10a85f9 100644
--- a/examples/ssr/src/api.ts
+++ b/examples/ssr/src/api.ts
@@ -18,47 +18,40 @@ interface Cart {
 }
 
-async function get<T>(
+async function getJson<T>(
 	incomingReq: Request,
 	endpoint: string,
-	cb: (response: Response) => Promise<T>
 ): Promise<T> {
 	const origin = new URL(incomingReq.url).origin;
-	const response = await fetch(`${origin}${endpoint}`, {
-		credentials: 'same-origin',
-		headers: incomingReq.headers,
-	});
-	if (!response.ok) {
-		// TODO make this better...
-		throw new Error('Fetch failed');
+	try {
+		const response = await fetch(`${origin}${endpoint}`, {
+			credentials: 'same-origin',
+			headers: incomingReq.headers,
+		});
+		if (!response.ok) {
+			throw new Error(`GET ${endpoint} failed: ${response.statusText}`);
+		}
+		return response.json() as Promise<T>;
+	} catch (error) {
+		if (error instanceof DOMException || error instanceof TypeError) {
+			throw new Error(`GET ${endpoint} failed: ${error.message}`);
+		}
+		throw error;
 	}
-	return cb(response);
 }
 
 export async function getProducts(incomingReq: Request): Promise<Product[]> {
-	return get<Product[]>(incomingReq, '/api/products', async (response) => {
-		const products: Product[] = await response.json();
-		return products;
-	});
+	return getJson<Product[]>(incomingReq, '/api/products');
 }
 
 export async function getProduct(incomingReq: Request, id: number): Promise<Product> {
-	return get<Product>(incomingReq, `/api/products/${id}`, async (response) => {
-		const product: Product = await response.json();
-		return product;
-	});
+	return getJson<Product>(incomingReq, `/api/products/${id}`);
 }
 
 export async function getUser(incomingReq: Request): Promise<User> {
-	return get<User>(incomingReq, `/api/user`, async (response) => {
-		const user: User = await response.json();
-		return user;
-	});
+	return getJson<User>(incomingReq, `/api/user`);
 }
 
 export async function getCart(incomingReq: Request): Promise<Cart> {
-	return get<Cart>(incomingReq, `/api/cart`, async (response) => {
-		const cart: Cart = await response.json();
-		return cart;
-	});
+	return getJson<Cart>(incomingReq, `/api/cart`);
 }
```

## Item 128

Commit subject: refactor(cipherstash): remove transient spec refs; fail fast on impossible codec events
File: `packages/3-extensions/cipherstash/src/core/contract.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/cipherstash/src/core/contract.ts b/packages/3-extensions/cipherstash/src/core/contract.ts
index 591608ee14..4aa2133de2 100644
--- a/packages/3-extensions/cipherstash/src/core/contract.ts
+++ b/packages/3-extensions/cipherstash/src/core/contract.ts
@@ -1,27 +1,24 @@
 /**
  * CipherStash contract space — the typed objects EQL exposes that user
- * columns can name as `nativeType` (project spec § "IR vocabulary
- * boundary").
+ * columns can name as `nativeType`.
  *
- * ## R1 IR coverage and explicit deferral
+ * ## IR coverage and explicit deferral
  *
- * The project spec lists four kinds of typed objects CipherStash should
- * declare in its contract IR: tables, enums, composite types, and
- * domains (project spec FR9 / AC8; M3 sub-spec § 2). Of these, today's
- * `SqlStorage` IR (`@prisma-next/sql-contract/types`) only models tables
- * (`StorageTable`) and parameterised type instances (`StorageTypeInstance`,
- * which is `{ codecId, nativeType, typeParams }` — a fit for things like
- * pgvector's `vector(N)`, but not for codec-less composite types,
- * standalone enums, or domains).
+ * CipherStash installs four kinds of typed objects: tables, enums,
+ * composite types, and domains. The current `SqlStorage` IR
+ * (`@prisma-next/sql-contract/types`) only models tables (`StorageTable`)
+ * and parameterised type instances (`StorageTypeInstance`, which is
+ * `{ codecId, nativeType, typeParams }` — a fit for things like pgvector's
+ * `vector(N)`, but not for codec-less composite types, standalone enums,
+ * or domains).
  *
- * R1 declares the only IR-representable object today —
+ * This module declares the only IR-representable object today —
  * `eql_v2_configuration` — and records the remaining typed objects under
- * `meta.cipherstashFutureIR` as a documentary placeholder. The objects
- * still get **created in the database** by the `installEqlBundle`
+ * `meta.cipherstashFutureIR` as a documentary placeholder. Those objects
+ * are still **created in the database** by the `installEqlBundle`
  * migration op (which carries the vendored bundle SQL byte-for-byte —
  * see `./eql-bundle`), so the runtime contract holds; the gap is purely
  * the verifier's structural visibility of those typed objects until IR
- * vocabulary expansion lands. See M3 R1 return report for the full
- * deferral rationale.
+ * vocabulary expansion lands.
  */
```

## Item 129

Commit subject: refactor(examples/react/rick-morty): type the API responses and share the queries with 'queryOptions' (#12068)
File: `examples/react/rick-morty/src/Episode.tsx` (TanStack/query)

```diff
diff --git a/examples/react/rick-morty/src/Episode.tsx b/examples/react/rick-morty/src/Episode.tsx
index c09e18960..8bd084a65 100644
--- a/examples/react/rick-morty/src/Episode.tsx
+++ b/examples/react/rick-morty/src/Episode.tsx
@@ -1,5 +1,5 @@
 import { Link as RouterLink, useParams } from 'react-router-dom'
 import { useQuery } from '@tanstack/react-query'
-import { getCharacter, getEpisode } from './api'
+import { characterQueryOptions, episodeQueryOptions } from './api'
 
 function Episode() {
@@ -7,8 +7,5 @@ function Episode() {
   const episodeId = params.episodeId!
 
-  const { data, status } = useQuery({
-    queryKey: ['episode', episodeId],
-    queryFn: () => getEpisode(episodeId),
-  })
+  const { data, status } = useQuery(episodeQueryOptions(episodeId))
 
   if (status === 'pending') return <p>Loading...</p>
@@ -22,5 +19,5 @@ function Episode() {
       <br />
       <h4 className="text-2xl">Characters</h4>
-      {data.characters.map((character: any) => {
+      {data.characters.map((character) => {
         const characterUrlParts = character.split('/').filter(Boolean)
         const characterId = characterUrlParts[characterUrlParts.length - 1]
@@ -32,8 +29,5 @@ function Episode() {
 
 function Character({ characterId }: { characterId: string }) {
-  const { data, status } = useQuery({
-    queryKey: ['character', characterId],
-    queryFn: () => getCharacter(characterId),
-  })
+  const { data, status } = useQuery(characterQueryOptions(characterId))
 
   if (status === 'pending') return <p>Loading...</p>
```

## Item 130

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
(diff cut at 160 lines)
```

## Item 131

Commit subject: refactor(adapter-mongo): hoist canonical codec array as mongoStandardCodecs (TML-2324)
File: `packages/3-mongo-target/2-mongo-adapter/src/core/codecs.ts` (prisma/prisma)

```diff
diff --git a/packages/3-mongo-target/2-mongo-adapter/src/core/codecs.ts b/packages/3-mongo-target/2-mongo-adapter/src/core/codecs.ts
index d4dac80e1b..a24033a311 100644
--- a/packages/3-mongo-target/2-mongo-adapter/src/core/codecs.ts
+++ b/packages/3-mongo-target/2-mongo-adapter/src/core/codecs.ts
@@ -79,2 +79,18 @@ export const mongoVectorCodec = mongoCodec({
   },
 });
+
+/**
+ * The canonical set of Mongo wire-type codecs.
+ *
+ * Single source of truth for both control- and runtime-plane adapter
+ * descriptors. Don't duplicate this list — import it.
+ */
+export const mongoStandardCodecs = [
+  mongoObjectIdCodec,
+  mongoStringCodec,
+  mongoDoubleCodec,
+  mongoInt32Codec,
+  mongoBooleanCodec,
+  mongoDateCodec,
+  mongoVectorCodec,
+] as const;
```

## Item 132

Commit subject: [GGUF] Refactor and decouple gguf checkpoint loading logic (#34385)
File: `src/transformers/modeling_gguf_pytorch_utils.py` (huggingface/transformers)

```diff
diff --git a/src/transformers/modeling_gguf_pytorch_utils.py b/src/transformers/modeling_gguf_pytorch_utils.py
index 5565fb152..9b20c1b61 100644
--- a/src/transformers/modeling_gguf_pytorch_utils.py
+++ b/src/transformers/modeling_gguf_pytorch_utils.py
@@ -23,5 +23,4 @@ from tqdm import tqdm
 from .integrations import (
     GGUF_CONFIG_MAPPING,
-    GGUF_TENSOR_MAPPING,
     GGUF_TOKENIZER_MAPPING,
     _gguf_parse_value,
@@ -48,10 +47,9 @@ GGUF_TO_TRANSFORMERS_MAPPING = {
     },
     "config": GGUF_CONFIG_MAPPING,
-    "tensors": GGUF_TENSOR_MAPPING,
     "tokenizer": {"tokenizer": GGUF_TOKENIZER_MAPPING["tokenizer"]},
     "tokenizer_config": {"tokenizer": GGUF_TOKENIZER_MAPPING["tokenizer_config"]},
 }
 
-GGUF_SUPPORTED_ARCHITECTURES = list(GGUF_TO_TRANSFORMERS_MAPPING["tensors"].keys())
+GGUF_SUPPORTED_ARCHITECTURES = list(GGUF_TO_TRANSFORMERS_MAPPING["config"].keys())
 
 
@@ -122,19 +120,8 @@ class Qwen2MoeTensorProcessor(TensorProcessor):
         # Original merge implementation
         # https://github.com/ggerganov/llama.cpp/blob/master/convert_hf_to_gguf.py#L1994-L2022
-        exp_name = ""
-        if "ffn_gate_exps" in name:
-            exp_name = "gate_proj"
-        elif "ffn_down_exps" in name:
-            exp_name = "down_proj"
-        elif "ffn_up_exps" in name:
-            exp_name = "up_proj"
-        else:
-            raise ValueError(f"Cannot map expert tensor {name} in Qwen2Moe architecture.")
-        for tensor_name in tensor_key_mapping:
-            if tensor_name in name:
-                name = name.replace(tensor_name, tensor_key_mapping[tensor_name])
+        name = tensor_key_mapping[name]
         w_counter = self.config.get("num_experts", 60)
         for i in range(0, w_counter):
-            temp_name = name.replace(".weight", f".{i}.{exp_name}.weight")
+            temp_name = name.replace("mlp.experts.", f"mlp.experts.{i}.")
             exp_weight = weights[i]
             parsed_parameters["tensors"][temp_name] = torch.from_numpy(np.copy(exp_weight))
@@ -224,8 +211,4 @@ class MambaTensorProcessor(TensorProcessor):
 
     def process(self, weights, name, **kwargs):
-        if "ssm_d" in name and "bias" not in name and "weight" not in name:
-            # ssm_d has conflicts with ssm_dt in name checking
-            # we have to explicitly check that name is exactly ssm_d
-            name = name.replace("ssm_d", "mixer.D")
         if "ssm_conv1d.weight" in name:
             # for compatibility tensor ssm_conv1d must be (5120, 1, 4]) dim,
@@ -268,5 +251,82 @@ def read_field(reader, field):
 
 
-def load_gguf_checkpoint(gguf_checkpoint_path, return_tensors=False):
+# modified from https://github.com/vllm-project/vllm/blob/v0.6.4.post1/vllm/model_executor/model_loader/loader.py#L1115-L1147
+def get_gguf_hf_weights_map(
+    hf_model,
+    model_type: Optional[str] = None,
+    num_layers: Optional[int] = None,
+    qual_name: str = "",
+):
+    """
+    GGUF uses this naming convention for their tensors from HF checkpoint:
+    `blk.N.BB.weight` and `blk.N.BB.bias`
+    where N signifies the block number of a layer, and BB signifies the
+    attention/mlp layer components.
+    See "Standardized tensor names" in
+    https://github.com/ggerganov/ggml/blob/master/docs/gguf.md for details.
+    """
+    if is_gguf_available() and is_torch_available():
+        from gguf import MODEL_ARCH_NAMES, get_tensor_name_map
+    else:
+        logger.error(
+            "Loading a GGUF checkpoint in PyTorch, requires both PyTorch and GGUF>=0.10.0 to be installed. Please see "
+            "https://pytorch.org/ and https://github.com/ggerganov/llama.cpp/tree/master/gguf-py for installation instructions."
+        )
+        raise ImportError("Please install torch and gguf>=0.10.0 to load a GGUF checkpoint in PyTorch.")
+
+    model_type = hf_model.config.model_type if model_type is None else model_type
+    num_layers = hf_model.config.num_hidden_layers if num_layers is None else num_layers
+    # hack: ggufs have a different name for cohere
+    if model_type == "cohere":
+        model_type = "command-r"
+    if model_type == "qwen2_moe":
+        model_type = "qwen2moe"
+    arch = None
+    for key, value in MODEL_ARCH_NAMES.items():
+        if value == model_type:
+            arch = key
+            break
+    if arch is None:
+        raise NotImplementedError(
+            f"Unknown gguf model_type: {model_type} in gguf-py. "
+            "This might because you're using an outdated version of gguf-py package, "
+            "you can install `gguf` package from source refer to "
+            "https://github.com/ggerganov/llama.cpp/tree/master/gguf-py#development"
+        )
+    name_map = get_tensor_name_map(arch, num_layers)
+
+    # Use a dummy conversion to get the mapping, because
+    # hf => gguf and gguf => hf mappings are reversed
+    gguf_to_hf_name_map = {}
+    state_dict = hf_model.state_dict()
+    for hf_name in state_dict.keys():
+        # An exception for qwen2moe model, where the expert layers are packed
+        if model_type == "qwen2moe" and "mlp.experts." in hf_name:
+            hf_name = re.sub(r"mlp.experts.\d+.", "mlp.experts.", hf_name)
+
+        name, suffix = hf_name, ""
+        if hf_name.endswith(".weight") or hf_name.endswith(".bias"):
+            name, suffix = hf_name.rsplit(".", 1)
+            suffix = "." + suffix
+
+        gguf_name = name_map.get_name(name)
+        if gguf_name is None:
+            continue
+
+        gguf_to_hf_name_map[gguf_name + suffix] = qual_name + hf_name
+
+    # Some model like Bloom converted from BloomModel instead of BloomForCausalLM
+    # Therefore, we need to check submodule as well to get a correct mapping
+    if named_children := hf_model.named_children():
+        for name, child in named_children:
+            sub_map = get_gguf_hf_weights_map(child, model_type, num_layers, qual_name=f"{qual_name}{name}.")
+            # Ignore the keys that are already in the main map to avoid overwriting
+            sub_map = {k: v for k, v in sub_map.items() if k not in gguf_to_hf_name_map}
+            gguf_to_hf_name_map.update(sub_map)
+
+    return gguf_to_hf_name_map
+
+
+def load_gguf_checkpoint(gguf_checkpoint_path, return_tensors=False, model_to_load=None):
     """
     Load a GGUF file and return a dictionary of parsed parameters containing tensors, the parsed
@@ -324,18 +384,6 @@ def load_gguf_checkpoint(gguf_checkpoint_path, return_tensors=False):
         parsed_parameters["config"]["use_parallel_residual"] = not use_parallel_residual
 
-    model_size = ""
-    # extract the number of params from file name as architectures can differ ;
-    # eg. for falcon : `...falcon-7b-...`
-    if "falcon" in architecture:
-        gguf_file_name = gguf_checkpoint_path.split("/")[-1].lower()
-        m = re.search(r"-\d+b-", gguf_file_name)  # regex to catch `-7b-`
-        if m is None:
-            raise ValueError(
-                f"From file name, cannot determine the number of parameters for {architecture} architecture"
-            )
-        model_size = m.group().strip("-")  # only keeps `7b`
-
-    if architecture + model_size not in GGUF_SUPPORTED_ARCHITECTURES:
-        raise ValueError(f"Architecture {architecture + model_size} not supported")
+    if architecture not in GGUF_SUPPORTED_ARCHITECTURES:
+        raise ValueError(f"GGUF model with architecture {architecture} is not supported yet.")
 
     # Handle tie_word_embeddings, if lm_head.weight is not present in tensors,
@@ -389,5 +437,7 @@ def load_gguf_checkpoint(gguf_checkpoint_path, return_tensors=False):
 
(diff cut at 160 lines)
```

## Item 133

Commit subject: Refactor Opensearch log formatter to use timezone.from_timestamp (#66856)
File: `providers/opensearch/src/airflow/providers/opensearch/log/os_json_formatter.py` (apache/airflow)

```diff
diff --git a/providers/opensearch/src/airflow/providers/opensearch/log/os_json_formatter.py b/providers/opensearch/src/airflow/providers/opensearch/log/os_json_formatter.py
index e41530ac66..e8ea47accc 100644
--- a/providers/opensearch/src/airflow/providers/opensearch/log/os_json_formatter.py
+++ b/providers/opensearch/src/airflow/providers/opensearch/log/os_json_formatter.py
@@ -17,8 +17,5 @@
 from __future__ import annotations
 
-from datetime import datetime
-
-import pendulum
-
+from airflow.providers.opensearch.version_compat import AIRFLOW_V_3_3_PLUS
 from airflow.utils.log.json_formatter import JSONFormatter
 
@@ -33,7 +30,16 @@ class OpensearchJSONFormatter(JSONFormatter):
     def formatTime(self, record, datefmt=None):
         """Return the creation time of the LogRecord in ISO 8601 date/time format in the local time zone."""
-        # TODO: Use airflow.utils.timezone.from_timestamp(record.created, tz="local")
-        #  as soon as min Airflow 2.9.0
-        dt = datetime.fromtimestamp(record.created, tz=pendulum.local_timezone())
+        if AIRFLOW_V_3_3_PLUS:
+            from airflow.sdk import timezone
+
+            dt = timezone.from_timestamp(record.created, tz="local")
+        else:
+            # TODO: Remove this fallback when the minimum Airflow version is 3.3.0
+            from datetime import datetime
+
+            import pendulum
+
+            dt = datetime.fromtimestamp(record.created, tz=pendulum.local_timezone())
+
         s = dt.strftime(datefmt or self.default_time_format)
         if self.default_msec_format:
```

## Item 134

Commit subject: refactor[devtools]: update css for settings and support css variables in shadow dom scnenario (#33487)
File: `packages/react-devtools-shared/src/devtools/views/Settings/DebuggingSettings.js` (facebook/react)

```diff
diff --git a/packages/react-devtools-shared/src/devtools/views/Settings/DebuggingSettings.js b/packages/react-devtools-shared/src/devtools/views/Settings/DebuggingSettings.js
index c48cdb58..5dfce3a6 100644
--- a/packages/react-devtools-shared/src/devtools/views/Settings/DebuggingSettings.js
+++ b/packages/react-devtools-shared/src/devtools/views/Settings/DebuggingSettings.js
@@ -58,7 +58,7 @@ export default function DebuggingSettings({
 
   return (
-    <div className={styles.Settings}>
-      <div className={styles.Setting}>
-        <label>
+    <div className={styles.SettingList}>
+      <div className={styles.SettingWrapper}>
+        <label className={styles.SettingRow}>
           <input
             type="checkbox"
@@ -67,11 +67,12 @@ export default function DebuggingSettings({
               setAppendComponentStack(currentTarget.checked)
             }
-          />{' '}
-          Append component stacks to console warnings and errors.
+            className={styles.SettingRowCheckbox}
+          />
+          Append component stacks to console warnings and errors
         </label>
       </div>
 
-      <div className={styles.Setting}>
-        <label>
+      <div className={styles.SettingWrapper}>
+        <label className={styles.SettingRow}>
           <input
             type="checkbox"
@@ -80,11 +81,12 @@ export default function DebuggingSettings({
               setShowInlineWarningsAndErrors(currentTarget.checked)
             }
-          />{' '}
-          Show inline warnings and errors.
+            className={styles.SettingRowCheckbox}
+          />
+          Show inline warnings and errors
         </label>
       </div>
 
-      <div className={styles.Setting}>
-        <label>
+      <div className={styles.SettingWrapper}>
+        <label className={styles.SettingRow}>
           <input
             type="checkbox"
@@ -93,11 +95,12 @@ export default function DebuggingSettings({
               setBreakOnConsoleErrors(currentTarget.checked)
             }
-          />{' '}
+            className={styles.SettingRowCheckbox}
+          />
           Break on warnings
         </label>
       </div>
 
-      <div className={styles.Setting}>
-        <label>
+      <div className={styles.SettingWrapper}>
+        <label className={styles.SettingRow}>
           <input
             type="checkbox"
@@ -106,6 +109,7 @@ export default function DebuggingSettings({
               setHideConsoleLogsInStrictMode(currentTarget.checked)
             }
-          />{' '}
-          Hide logs during additional invocations in{' '}
+            className={styles.SettingRowCheckbox}
+          />
+          Hide logs during additional invocations in&nbsp;
           <a
             className={styles.StrictModeLink}
```

## Item 135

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
(diff cut at 160 lines)
```

## Item 136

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

## Item 137

Commit subject: Minor cleanup on grid endpoint (#48371)
File: `airflow-core/src/airflow/api_fastapi/core_api/services/ui/grid.py` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/api_fastapi/core_api/services/ui/grid.py b/airflow-core/src/airflow/api_fastapi/core_api/services/ui/grid.py
index 74c44318a5..61f84f33e0 100644
--- a/airflow-core/src/airflow/api_fastapi/core_api/services/ui/grid.py
+++ b/airflow-core/src/airflow/api_fastapi/core_api/services/ui/grid.py
@@ -18,6 +18,7 @@
 from __future__ import annotations
 
-import operator
 from functools import cache
+from operator import methodcaller
+from typing import Callable
 
 from typing_extensions import Any
@@ -32,5 +33,4 @@ from airflow.api_fastapi.core_api.datamodels.ui.grid import (
 )
 from airflow.configuration import conf
-from airflow.exceptions import AirflowConfigException
 from airflow.models.baseoperator import BaseOperator as DBBaseOperator
 from airflow.models.taskmap import TaskMap
@@ -42,12 +42,10 @@ from airflow.utils.state import TaskInstanceState
 
 @cache
-def get_task_group_children_getter() -> operator.methodcaller:
+def get_task_group_children_getter() -> Callable:
     """Get the Task Group Children Getter for the DAG."""
-    sort_order = conf.get("webserver", "grid_view_sorting_order", fallback="topological")
+    sort_order = conf.get("webserver", "grid_view_sorting_order")
     if sort_order == "topological":
-        return operator.methodcaller("topological_sort")
-    if sort_order == "hierarchical_alphabetical":
-        return operator.methodcaller("hierarchical_alphabetical_sort")
-    raise AirflowConfigException(f"Unsupported grid_view_sorting_order: {sort_order}")
+        return methodcaller("topological_sort")
+    return methodcaller("hierarchical_alphabetical_sort")
 
 
@@ -84,8 +82,9 @@ def get_task_group_map(dag: DAG) -> dict[str, dict[str, Any]]:
         task_node: BaseOperator | MappedTaskGroup | TaskMap | None,
         parent_node: BaseOperator | MappedTaskGroup | TaskMap | None,
-    ):
+    ) -> None:
         """Recursively fill the Task Group Map."""
         if task_node is None:
             return
+
         if isinstance(task_node, MappedOperator):
             task_nodes[task_node.node_id] = {
@@ -97,10 +96,7 @@ def get_task_group_map(dag: DAG) -> dict[str, dict[str, Any]]:
             _append_child_task_count_to_parent(child_task_count=task_node, parent_node=parent_node)
             return
-        elif isinstance(task_node, TaskGroup):
-            task_count = (
-                task_node
-                if _is_task_node_mapped_task_group(task_node)
-                else len([child for child in get_task_group_children_getter()(task_node)])
-            )
+
+        if isinstance(task_node, TaskGroup):
+            task_count = task_node if _is_task_node_mapped_task_group(task_node) else len(task_node.children)
             task_nodes[task_node.node_id] = {
                 "is_group": True,
@@ -108,9 +104,9 @@ def get_task_group_map(dag: DAG) -> dict[str, dict[str, Any]]:
                 "task_count": [task_count],
             }
-            return [
+            for child in get_task_group_children_getter()(task_node):
                 _fill_task_group_map(task_node=child, parent_node=task_node)
-                for child in get_task_group_children_getter()(task_node)
-            ]
-        elif isinstance(task_node, BaseOperator):
+            return
+
+        if isinstance(task_node, BaseOperator):
             task_nodes[task_node.task_id] = {
                 "is_group": False,
```

## Item 138

Commit subject: DOC refactor examples/ensemble/plot_forest_iris.py to use DecisionBoundaryDisplay (#34556)
File: `examples/ensemble/plot_forest_iris.py` (scikit-learn/scikit-learn)

```diff
diff --git a/examples/ensemble/plot_forest_iris.py b/examples/ensemble/plot_forest_iris.py
index c3fefdcb..959b989b 100644
--- a/examples/ensemble/plot_forest_iris.py
+++ b/examples/ensemble/plot_forest_iris.py
@@ -56,4 +56,5 @@ from sklearn.ensemble import (
     RandomForestClassifier,
 )
+from sklearn.inspection import DecisionBoundaryDisplay
 from sklearn.tree import DecisionTreeClassifier
 
@@ -61,6 +62,4 @@ from sklearn.tree import DecisionTreeClassifier
 n_classes = 3
 n_estimators = 30
-cmap = plt.cm.RdYlBu
-plot_step = 0.02  # fine step width for decision surface contours
 plot_step_coarser = 0.5  # step widths for coarse classifier guesses
 RANDOM_SEED = 13  # fix the seed on each iteration
@@ -109,5 +108,5 @@ for pair in ([0, 1], [0, 2], [2, 3]):
         print(model_details + " with features", pair, "has a score of", scores)
 
-        plt.subplot(3, 4, plot_idx)
+        ax = plt.subplot(3, 4, plot_idx)
         if plot_idx <= len(models):
             # Add a title at the top of each column
@@ -118,14 +117,16 @@ for pair in ([0, 1], [0, 2], [2, 3]):
         x_min, x_max = X[:, 0].min() - 1, X[:, 0].max() + 1
         y_min, y_max = X[:, 1].min() - 1, X[:, 1].max() + 1
-        xx, yy = np.meshgrid(
-            np.arange(x_min, x_max, plot_step), np.arange(y_min, y_max, plot_step)
-        )
 
         # Plot either a single DecisionTreeClassifier or alpha blend the
         # decision surfaces of the ensemble of classifiers
         if isinstance(model, DecisionTreeClassifier):
-            Z = model.predict(np.c_[xx.ravel(), yy.ravel()])
-            Z = Z.reshape(xx.shape)
-            cs = plt.contourf(xx, yy, Z, cmap=cmap)
+            DecisionBoundaryDisplay.from_estimator(
+                model,
+                X,
+                target_colors="RdYlBu",
+                alpha=0.8,
+                response_method="predict",
+                ax=ax,
+            )
         else:
             # Choose alpha blend level with respect to the number
@@ -135,7 +136,12 @@ for pair in ([0, 1], [0, 2], [2, 3]):
             estimator_alpha = 1.0 / len(model.estimators_)
             for tree in model.estimators_:
-                Z = tree.predict(np.c_[xx.ravel(), yy.ravel()])
-                Z = Z.reshape(xx.shape)
-                cs = plt.contourf(xx, yy, Z, alpha=estimator_alpha, cmap=cmap)
+                DecisionBoundaryDisplay.from_estimator(
+                    tree,
+                    X,
+                    target_colors="RdYlBu",
+                    alpha=estimator_alpha,
+                    response_method="predict",
+                    ax=ax,
+                )
 
         # Build a coarser grid to plot a set of ensemble classifications
@@ -155,5 +161,5 @@ for pair in ([0, 1], [0, 2], [2, 3]):
             s=15,
             c=Z_points_coarser,
-            cmap=cmap,
+            cmap=plt.cm.RdYlBu,
             edgecolors="none",
         )
```

## Item 139

Commit subject: refactor: remove `experimental.enableNativePlugin: 'resolver'` (#21510)
File: `packages/vite/src/node/idResolver.ts` (vitejs/vite)

```diff
diff --git a/packages/vite/src/node/idResolver.ts b/packages/vite/src/node/idResolver.ts
index 6f43238d..144cc5b4 100644
--- a/packages/vite/src/node/idResolver.ts
+++ b/packages/vite/src/node/idResolver.ts
@@ -4,5 +4,5 @@ import type { ResolvedConfig } from './config'
 import type { EnvironmentPluginContainer } from './server/pluginContainer'
 import { createEnvironmentPluginContainer } from './server/pluginContainer'
-import { oxcResolvePlugin, resolvePlugin } from './plugins/resolve'
+import { oxcResolvePlugin } from './plugins/resolve'
 import type { InternalResolveOptions } from './plugins/resolve'
 import type { Environment } from './environment'
@@ -62,32 +62,18 @@ export function createIdResolver(
           // @ts-expect-error  the aliasPlugin uses rollup types
           aliasPlugin({ entries: environment.config.resolve.alias }),
-          ...(config.experimental.enableNativePlugin
-            ? oxcResolvePlugin(
-                {
-                  root: config.root,
-                  isProduction: config.isProduction,
-                  isBuild: config.command === 'build',
-                  asSrc: true,
-                  preferRelative: false,
-                  tryIndex: true,
-                  ...options,
-                  // Ignore sideEffects and other computations as we only need the id
-                  idOnly: true,
-                },
-                environment.config,
-              )
-            : [
-                resolvePlugin({
-                  root: config.root,
-                  isProduction: config.isProduction,
-                  isBuild: config.command === 'build',
-                  asSrc: true,
-                  preferRelative: false,
-                  tryIndex: true,
-                  ...options,
-                  // Ignore sideEffects and other computations as we only need the id
-                  idOnly: true,
-                }),
-              ]),
+          ...oxcResolvePlugin(
+            {
+              root: config.root,
+              isProduction: config.isProduction,
+              isBuild: config.command === 'build',
+              asSrc: true,
+              preferRelative: false,
+              tryIndex: true,
+              ...options,
+              // Ignore sideEffects and other computations as we only need the id
+              idOnly: true,
+            },
+            environment.config,
+          ),
         ],
         undefined,
```

## Item 140

Commit subject: refactor(mongo-pipeline-builder): cleanup and deduplication from code review (F05,F09-F11,F13,F15)
File: `packages/2-mongo-family/5-query-builders/pipeline-builder/src/accumulator-helpers.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo-family/5-query-builders/pipeline-builder/src/accumulator-helpers.ts b/packages/2-mongo-family/5-query-builders/pipeline-builder/src/accumulator-helpers.ts
index d6fd2e987e..e69e519e2f 100644
--- a/packages/2-mongo-family/5-query-builders/pipeline-builder/src/accumulator-helpers.ts
+++ b/packages/2-mongo-family/5-query-builders/pipeline-builder/src/accumulator-helpers.ts
@@ -1,8 +1,11 @@
 import { MongoAggAccumulator } from '@prisma-next/mongo-query-ast';
-import type { DocField, TypedAccumulatorExpr, TypedAggExpr } from './types';
-
-type NumericField = { readonly codecId: 'mongo/double@1'; readonly nullable: false };
-type NullableNumericField = { readonly codecId: 'mongo/double@1'; readonly nullable: true };
-type ArrayField = { readonly codecId: 'mongo/array@1'; readonly nullable: false };
+import type {
+  ArrayField,
+  DocField,
+  NullableNumericField,
+  NumericField,
+  TypedAccumulatorExpr,
+  TypedAggExpr,
+} from './types';
 
 export const acc = {
@@ -77,3 +80,3 @@ export const acc = {
     };
   },
-} as const;
+};
```

## Item 141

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

## Item 142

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

## Item 143

Commit subject: chore(HMR clients): Clean up and share code between app and pages router (#76960)
File: `packages/next/src/client/components/react-dev-overlay/pages/hot-reloader-client.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/client/components/react-dev-overlay/pages/hot-reloader-client.ts b/packages/next/src/client/components/react-dev-overlay/pages/hot-reloader-client.ts
index 9c7a04579a..83432d76ba 100644
--- a/packages/next/src/client/components/react-dev-overlay/pages/hot-reloader-client.ts
+++ b/packages/next/src/client/components/react-dev-overlay/pages/hot-reloader-client.ts
@@ -48,6 +48,11 @@ import type {
 } from '../../../../server/dev/hot-reloader-types'
 import { extractModulesFromTurbopackMessage } from '../../../../server/dev/extract-modules-from-turbopack-message'
-import { REACT_REFRESH_FULL_RELOAD_FROM_ERROR } from '../shared'
+import {
+  REACT_REFRESH_FULL_RELOAD,
+  REACT_REFRESH_FULL_RELOAD_FROM_ERROR,
+  reportInvalidHmrMessage,
+} from '../shared'
 import { RuntimeErrorHandler } from '../../errors/runtime-error-handler'
+import reportHmrLatency from '../utils/report-hmr-latency'
 // This alternative WebpackDevServer combines the functionality of:
 // https://github.com/webpack/webpack-dev-server/blob/webpack-1/client/index.js
@@ -63,5 +68,4 @@ declare global {
   interface Window {
     __nextDevClientId: number
-    __NEXT_HMR_LATENCY_CB: any
   }
 }
@@ -71,7 +75,5 @@ window.__nextDevClientId = Math.round(Math.random() * 100 + Date.now())
 let customHmrEventHandler: any
 let turbopackMessageListeners: ((msg: TurbopackMsgToBrowser) => void)[] = []
-let MODE: 'webpack' | 'turbopack' = 'webpack'
-export default function connect(mode: 'webpack' | 'turbopack') {
-  MODE = mode
+export default function connect() {
   register()
 
@@ -83,11 +85,6 @@ export default function connect(mode: 'webpack' | 'turbopack') {
     try {
       processMessage(payload)
-    } catch (err: any) {
-      console.warn(
-        '[HMR] Invalid message: ' +
-          JSON.stringify(payload) +
-          '\n' +
-          (err?.stack ?? '')
-      )
+    } catch (err: unknown) {
+      reportInvalidHmrMessage(payload, err)
     }
   })
@@ -130,5 +127,13 @@ function handleSuccess() {
   clearOutdatedErrors()
 
-  if (MODE === 'webpack') {
+  if (process.env.TURBOPACK) {
+    reportHmrLatency(
+      sendMessage,
+      [...turbopackUpdatedModules],
+      startLatency!,
+      turbopackLastUpdateLatency ?? Date.now()
+    )
+    onBuildOk()
+  } else {
     const isHotUpdate =
       !isFirstCompilation ||
@@ -141,7 +146,4 @@ function handleSuccess() {
       tryApplyUpdates(onBeforeFastRefresh, onFastRefresh)
     }
-  } else {
-    reportHmrLatency([...turbopackUpdatedModules])
-    onBuildOk()
   }
 }
@@ -239,30 +241,10 @@ function onFastRefresh(updatedModules: ReadonlyArray<string> = []) {
   onRefresh()
 
-  reportHmrLatency()
-}
-
-function reportHmrLatency(updatedModules: ReadonlyArray<string> = []) {
-  if (!startLatency) return
-  // turbopack has a debounce for the BUILT event which we don't want to
-  // incorrectly show in this number, use the last TURBOPACK_MESSAGE time
-  let endLatency = turbopackLastUpdateLatency ?? Date.now()
-  const latency = endLatency - startLatency
-  console.log(`[Fast Refresh] done in ${latency}ms`)
-  sendMessage(
-    JSON.stringify({
-      event: 'client-hmr-latency',
-      id: window.__nextDevClientId,
-      startTime: startLatency,
-      endTime: endLatency,
-      page: window.location.pathname,
-      updatedModules,
-      // Whether the page (tab) was hidden at the time the event occurred.
-      // This can impact the accuracy of the event's timing.
-      isPageHidden: document.visibilityState === 'hidden',
-    })
+  reportHmrLatency(
+    sendMessage,
+    updatedModules,
+    startLatency!,
+    turbopackLastUpdateLatency ?? Date.now()
   )
-  if (self.__NEXT_HMR_LATENCY_CB) {
-    self.__NEXT_HMR_LATENCY_CB(latency)
-  }
 }
 
@@ -279,5 +261,5 @@ export function handleStaticIndicator() {
     const appComponent = window.next.router.components['/_app']?.Component
     const isDynamicPage =
-      Boolean(pageComponent?.getInitialProps) || Boolean(routeInfo.__N_SSP)
+      Boolean(pageComponent?.getInitialProps) || Boolean(routeInfo?.__N_SSP)
     const hasAppGetInitialProps =
       Boolean(appComponent?.getInitialProps) &&
@@ -298,5 +280,4 @@ function processMessage(obj: HMR_ACTION_TYPES) {
   }
 
-  // Use turbopack message for analytics, (still need built for webpack)
   switch (obj.action) {
     case HMR_ACTIONS_SENT_TO_BROWSER.ISR_MANIFEST: {
@@ -459,16 +440,7 @@ function tryApplyUpdates(
     if (err || RuntimeErrorHandler.hadRuntimeError || !updatedModules) {
       if (err) {
-        console.warn(
-          '[Fast Refresh] performing full reload\n\n' +
-            "Fast Refresh will perform a full reload when you edit a file that's imported by modules outside of the React rendering tree.\n" +
-            'You might have a file which exports a React component but also exports a value that is imported by a non-React component file.\n' +
-            'Consider migrating the non-React component export to a separate file and importing it into both files.\n\n' +
-            'It is also possible the parent component of the component you edited is a class component, which disables Fast Refresh.\n' +
-            'Fast Refresh requires at least one parent function component in your React tree.'
-        )
+        console.warn(REACT_REFRESH_FULL_RELOAD)
       } else if (RuntimeErrorHandler.hadRuntimeError) {
-        console.warn(
-          '[Fast Refresh] performing full reload because your application had an unrecoverable error'
-        )
+        console.warn(REACT_REFRESH_FULL_RELOAD_FROM_ERROR)
       }
       performFullReload(err)
```

## Item 144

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

## Item 145

Commit subject: refactor(examples/react/react-native): replace the deprecated 'Paragraph' and 'Title' with 'Text' variants from 'react-native-paper' (#12094)
File: `examples/react/react-native/src/screens/MovieDetailsScreen.tsx` (TanStack/query)

```diff
diff --git a/examples/react/react-native/src/screens/MovieDetailsScreen.tsx b/examples/react/react-native/src/screens/MovieDetailsScreen.tsx
index 763803198..c26ad52b5 100644
--- a/examples/react/react-native/src/screens/MovieDetailsScreen.tsx
+++ b/examples/react/react-native/src/screens/MovieDetailsScreen.tsx
@@ -1,5 +1,5 @@
 import * as React from 'react'
 import { RefreshControl, ScrollView, StyleSheet, View } from 'react-native'
-import { Paragraph, Title } from 'react-native-paper'
+import { Text } from 'react-native-paper'
 import { useQuery, useQueryClient } from '@tanstack/react-query'
 import { LoadingIndicator } from '../components/LoadingIndicator'
@@ -51,19 +51,19 @@ export function MovieDetailsScreen({ route }: Props) {
     >
       <View style={styles.titleRow}>
-        <Title>
+        <Text variant="titleLarge">
           {data.title} ({data.year})
-        </Title>
+        </Text>
       </View>
       {'info' in data ? (
         <>
           <View style={styles.infoRow}>
-            <Paragraph>{data.info.plot}</Paragraph>
+            <Text variant="bodyMedium">{data.info.plot}</Text>
           </View>
           <View style={styles.actorsRow}>
-            <Paragraph>
+            <Text variant="bodyMedium">
               {data.info.actors.slice(0, -1).join(', ') +
                 ' or ' +
                 data.info.actors.slice(-1)}
-            </Paragraph>
+            </Text>
           </View>
         </>
```

## Item 146

Commit subject: refactor(cli): migrate loads aggregate once before --to
File: `packages/1-framework/3-tooling/cli/src/commands/migrate.ts` (prisma/prisma)

```diff
diff --git a/packages/1-framework/3-tooling/cli/src/commands/migrate.ts b/packages/1-framework/3-tooling/cli/src/commands/migrate.ts
index fc6303325a..92ff42b262 100644
--- a/packages/1-framework/3-tooling/cli/src/commands/migrate.ts
+++ b/packages/1-framework/3-tooling/cli/src/commands/migrate.ts
@@ -36,5 +36,4 @@ import {
   addGlobalOptions,
   collectDeclaredInvariants,
-  loadMigrationPackages,
   maskConnectionUrl,
   resolveContractPath,
@@ -44,5 +43,9 @@ import {
   targetSupportsMigrations,
 } from '../utils/command-helpers';
-import { buildContractSpaceAggregate } from '../utils/contract-space-aggregate-loader';
+import {
+  loadContractSpaceAggregateForCli,
+  refuseContractSpaceIntegrity,
+} from '../utils/contract-space-aggregate-loader';
+import { toDeclaredExtensionsFromRaw } from '../utils/extension-pack-inputs';
 import { formatMigrationApplyCommandOutput } from '../utils/formatters/migrations';
 import { formatStyledHeader } from '../utils/formatters/styled';
@@ -100,6 +103,8 @@ async function executeMigrateCommand(
 ): Promise<Result<MigrateResult, CliStructuredErrorType>> {
   const config = await loadConfig(options.config);
-  const { configPath, migrationsDir, appMigrationsDir, appMigrationsRelative, refsDir } =
-    resolveMigrationPaths(options.config, config);
+  const { configPath, migrationsDir, appMigrationsRelative, refsDir } = resolveMigrationPaths(
+    options.config,
+    config,
+  );
 
   const dbConnection = options.db ?? config.db?.connection;
@@ -129,29 +134,6 @@ async function executeMigrateCommand(
   }
 
-  let refEntry: RefEntry | undefined;
   const toArg = options.to;
 
-  if (toArg) {
-    try {
-      const refs = await readRefs(refsDir);
-      const { graph } = await loadMigrationPackages(appMigrationsDir);
-      const refResult = parseContractRef(toArg, { graph, refs });
-      if (!refResult.ok) {
-        return notOk(mapRefResolutionError(refResult.failure));
-      }
-      if (refResult.value.provenance.kind === 'ref') {
-        const resolved = refs[refResult.value.provenance.refName];
-        if (resolved) refEntry = resolved;
-      } else {
-        refEntry = { hash: refResult.value.hash, invariants: [] };
-      }
-    } catch (error) {
-      if (MigrationToolsError.is(error)) {
-        return notOk(mapMigrationToolsError(error));
-      }
-      throw error;
-    }
-  }
-
   // Construct the family instance up-front so the on-disk contract read
   // crosses the serializer seam (`familyInstance.deserializeContract`) at
@@ -195,4 +177,40 @@ async function executeMigrateCommand(
   }
 
+  const loadedAggregate = await loadContractSpaceAggregateForCli({
+    targetId: config.target.targetId,
+    migrationsDir,
+    appContract: contractRaw,
+    extensionPacks: config.extensionPacks ?? [],
+    deserializeContract: (json) => familyInstance.deserializeContract(json),
+  });
+  if (!loadedAggregate.ok) {
+    return notOk(loadedAggregate.failure);
+  }
+  const aggregate = loadedAggregate.value;
+  const integrityFailure = refuseContractSpaceIntegrity(aggregate, {
+    declaredExtensions: toDeclaredExtensionsFromRaw(
+      (config.extensionPacks ?? []) as ReadonlyArray<unknown>,
+    ),
+    checkContracts: true,
+  });
+  if (integrityFailure) {
+    return notOk(integrityFailure);
+  }
+
+  let refEntry: RefEntry | undefined;
+  if (toArg) {
+    const refs = await readRefs(refsDir);
+    const refResult = parseContractRef(toArg, { graph: aggregate.app.graph(), refs });
+    if (!refResult.ok) {
+      return notOk(mapRefResolutionError(refResult.failure));
+    }
+    if (refResult.value.provenance.kind === 'ref') {
+      const resolved = refs[refResult.value.provenance.refName];
+      if (resolved) refEntry = resolved;
+    } else {
+      refEntry = { hash: refResult.value.hash, invariants: [] };
+    }
+  }
+
   if (!flags.json && !flags.quiet) {
     const details: Array<{ label: string; value: string }> = [
@@ -219,31 +237,6 @@ async function executeMigrateCommand(
   }
 
-  let appPackages: Awaited<ReturnType<typeof loadMigrationPackages>>;
-  try {
-    appPackages = await loadMigrationPackages(appMigrationsDir);
-  } catch (error) {
-    if (MigrationToolsError.is(error)) {
-      return notOk(mapMigrationToolsError(error));
-    }
-    throw error;
-  }
-
-  // Gate the contract-space aggregate before opening a DB connection.
-  // `checkIntegrity` is a pure offline check (on-disk migration state +
-  // the live app contract — no driver), and the transitional constraint
-  // forbids any window where a broken set touches a database. Refusing
-  // here preserves the original "refuse before connecting" safety
-  // property: a tampered/inconsistent set fails with the `5002` integrity
-  // envelope before the driver is ever created.
-  const gate = await buildContractSpaceAggregate({
-    targetId: config.target.targetId,
-    migrationsDir,
-    appContract: contractRaw,
-    extensionPacks: config.extensionPacks ?? [],
-    deserializeContract: (json) => familyInstance.deserializeContract(json),
-  });
-  if (!gate.ok) {
-    return notOk(gate.failure);
-  }
+  const appGraph = aggregate.app.graph();
+  const appBundles = aggregate.app.packages;
 
   const client = createControlClient({
@@ -260,12 +253,11 @@ async function executeMigrateCommand(
     const allMarkers = await client.readAllMarkers();
     const appMarker = allMarkers.get('app') ?? null;
-    const { graph } = appPackages;
 
-    if (appMarker !== null && !isGraphNode(appMarker.storageHash, graph)) {
+    if (appMarker !== null && !isGraphNode(appMarker.storageHash, appGraph)) {
       return notOk(
         errorMarkerMismatch(
           appMarker.storageHash,
-          [...graph.nodes].sort(),
-          findLatestMigration(graph)?.to ?? null,
+          [...appGraph.nodes].sort(),
+          findLatestMigration(appGraph)?.to ?? null,
         ),
       );
@@ -273,5 +265,5 @@ async function executeMigrateCommand(
 
     if (refEntry && refEntry.invariants.length > 0) {
-      const declared = collectDeclaredInvariants(appPackages.graph);
+      const declared = collectDeclaredInvariants(appGraph);
       const known = new Set<string>(declared);
       for (const id of appMarker?.invariants ?? []) known.add(id);
(diff cut at 160 lines)
```

## Item 147

Commit subject: chore: simplify `<select>` initialization (#16251)
File: `packages/svelte/src/internal/client/dom/elements/bindings/select.js` (sveltejs/svelte)

```diff
diff --git a/packages/svelte/src/internal/client/dom/elements/bindings/select.js b/packages/svelte/src/internal/client/dom/elements/bindings/select.js
index e3263c65..5e89686d 100644
--- a/packages/svelte/src/internal/client/dom/elements/bindings/select.js
+++ b/packages/svelte/src/internal/client/dom/elements/bindings/select.js
@@ -1,5 +1,4 @@
-import { effect } from '../../../reactivity/effects.js';
+import { effect, teardown } from '../../../reactivity/effects.js';
 import { listen_to_event_and_reset_event } from './shared.js';
-import { untrack } from '../../../runtime.js';
 import { is } from '../../../proxy.js';
 import { is_array } from '../../../../shared/utils.js';
@@ -52,38 +51,27 @@ export function select_option(select, value, mounting) {
  * changes could for example occur when options are
  * inside an `#each` block.
- * @template V
  * @param {HTMLSelectElement} select
- * @param {() => V} [get_value]
  */
-export function init_select(select, get_value) {
-	let mounting = true;
-	effect(() => {
-		if (get_value) {
-			select_option(select, untrack(get_value), mounting);
-		}
-		mounting = false;
+export function init_select(select) {
+	var observer = new MutationObserver(() => {
+		// @ts-ignore
+		select_option(select, select.__value);
+		// Deliberately don't update the potential binding value,
+		// the model should be preserved unless explicitly changed
+	});
+
+	observer.observe(select, {
+		// Listen to option element changes
+		childList: true,
+		subtree: true, // because of <optgroup>
+		// Listen to option element value attribute changes
+		// (doesn't get notified of select value changes,
+		// because that property is not reflected as an attribute)
+		attributes: true,
+		attributeFilter: ['value']
+	});
 
-		var observer = new MutationObserver(() => {
-			// @ts-ignore
-			var value = select.__value;
-			select_option(select, value);
-			// Deliberately don't update the potential binding value,
-			// the model should be preserved unless explicitly changed
-		});
-
-		observer.observe(select, {
-			// Listen to option element changes
-			childList: true,
-			subtree: true, // because of <optgroup>
-			// Listen to option element value attribute changes
-			// (doesn't get notified of select value changes,
-			// because that property is not reflected as an attribute)
-			attributes: true,
-			attributeFilter: ['value']
-		});
-
-		return () => {
-			observer.disconnect();
-		};
+	teardown(() => {
+		observer.disconnect();
 	});
 }
@@ -137,5 +125,4 @@ export function bind_select_value(select, get, set = get) {
 	});
 
-	// don't pass get_value, we already initialize it in the effect above
 	init_select(select);
 }
```

## Item 148

Commit subject: refactor(codec): collapse encode/decode union into a single ctx-bearing signature
File: `packages/2-mongo-family/1-foundation/mongo-codec/src/codecs.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo-family/1-foundation/mongo-codec/src/codecs.ts b/packages/2-mongo-family/1-foundation/mongo-codec/src/codecs.ts
index bedc69280f..03c1a1af90 100644
--- a/packages/2-mongo-family/1-foundation/mongo-codec/src/codecs.ts
+++ b/packages/2-mongo-family/1-foundation/mongo-codec/src/codecs.ts
@@ -49,4 +49,6 @@ type JsonRoundTripConfig<TInput> = [TInput] extends [JsonValue]
  * produces a {@link MongoCodec} whose query-time methods follow the
  * boundary contract documented on the framework {@link BaseCodec}.
+ * Authors receive a second `ctx` options argument carrying the per-call
+ * context; ignore it if you don't need it.
  *
  * Both `encode` and `decode` are required so `TInput` and `TWire` are
@@ -66,10 +68,6 @@ export function mongoCodec<
     targetTypes: readonly string[];
     traits?: TTraits;
-    encode:
-      | ((value: TInput) => TWire | Promise<TWire>)
-      | ((value: TInput, ctx?: CodecCallContext) => TWire | Promise<TWire>);
-    decode:
-      | ((wire: TWire) => TInput | Promise<TInput>)
-      | ((wire: TWire, ctx?: CodecCallContext) => TInput | Promise<TInput>);
+    encode: (value: TInput, ctx?: CodecCallContext) => TWire | Promise<TWire>;
+    decode: (wire: TWire, ctx?: CodecCallContext) => TInput | Promise<TInput>;
     renderOutputType?: (typeParams: Record<string, unknown>) => string | undefined;
   } & JsonRoundTripConfig<TInput>,
@@ -77,13 +75,9 @@ export function mongoCodec<
   const identity = (v: unknown) => v;
   // `ctx?` matches the runtime contract: `runtime.execute(plan)` (no
-  // signal) constructs `codecCtx = undefined`, so two-arg authors must
-  // accept undefined. The union typing on `config.encode` /
-  // `config.decode` (single- or two-arg authors) preserves TInput
-  // inference at call sites; widen to the two-arg shape inside the
-  // factory body so the lift can forward ctx.
-  type CtxEncode = (value: TInput, ctx?: CodecCallContext) => TWire | Promise<TWire>;
-  type CtxDecode = (wire: TWire, ctx?: CodecCallContext) => TInput | Promise<TInput>;
-  const userEncode = config.encode as CtxEncode;
-  const userDecode = config.decode as CtxDecode;
+  // signal) constructs `codecCtx = undefined`, so authors must accept
+  // undefined. Authors that don't reference ctx are still legal because
+  // function parameters are bivariant on optional trailing args.
+  const userEncode = config.encode;
+  const userDecode = config.decode;
   const widenedConfig = config as {
     encodeJson?: (value: TInput) => JsonValue;
```

## Item 149

Commit subject: refactor(ui): remove explorer `queueMicrotask` logic (#10980)
File: `packages/ui/client/composables/explorer/collector.ts` (vitest-dev/vitest)

```diff
diff --git a/packages/ui/client/composables/explorer/collector.ts b/packages/ui/client/composables/explorer/collector.ts
index 72cf36fe..a2ad8fb1 100644
--- a/packages/ui/client/composables/explorer/collector.ts
+++ b/packages/ui/client/composables/explorer/collector.ts
@@ -48,22 +48,20 @@ export function runLoadFiles(
 
 export function preparePendingTasks(packs: TaskResultPack[]) {
-  queueMicrotask(() => {
-    const pending = explorerTree.pendingTasks
-    const idMap = client.state.idMap
-    for (const pack of packs) {
-      const result = pack[1]
-      if (result) {
-        const task = idMap.get(pack[0])
-        if (task) {
-          let file = pending.get(task.file.id)
-          if (!file) {
-            file = new Set()
-            pending.set(task.file.id, file)
-          }
-          file.add(task.id)
+  const pending = explorerTree.pendingTasks
+  const idMap = client.state.idMap
+  for (const pack of packs) {
+    const result = pack[1]
+    if (result) {
+      const task = idMap.get(pack[0])
+      if (task) {
+        let file = pending.get(task.file.id)
+        if (!file) {
+          file = new Set()
+          pending.set(task.file.id, file)
         }
+        file.add(task.id)
       }
     }
-  })
+  }
 }
 
@@ -105,29 +103,21 @@ export function runCollect(
 
   const collect = !start
-  queueMicrotask(() => {
-    if (end) {
-      traverseFiles(collect)
-    }
-    else {
-      traverseReceivedFiles(collect)
-    }
-  })
+  if (end) {
+    traverseFiles(collect)
+  }
+  else {
+    traverseReceivedFiles(collect)
+  }
 
-  queueMicrotask(() => {
-    collectData(summary, executionTime)
-  })
+  collectData(summary, executionTime)
 
-  queueMicrotask(() => {
-    if (end) {
-      summary.failedSnapshot = uiFiles.value && hasFailedSnapshot(
-        uiFiles.value.map(f => findById(f.id)!),
-      )
-      summary.failedSnapshotEnabled = true
-    }
-  })
+  if (end) {
+    summary.failedSnapshot = uiFiles.value && hasFailedSnapshot(
+      uiFiles.value.map(f => findById(f.id)!),
+    )
+    summary.failedSnapshotEnabled = true
+  }
 
-  queueMicrotask(() => {
-    doRunFilter(search, filter, end)
-  })
+  doRunFilter(search, filter, end)
 }
 
@@ -230,30 +220,21 @@ function doRunFilter(
   const applyExpandNodes = (ids.size > 0 && expandAll === false) || resetExpandAll
 
-  // refresh explorer
-  queueMicrotask(() => {
-    refreshExplorer(search, filter, end)
-  })
+  refreshExplorer(search, filter, end)
 
   // initialize the explorer
   if (!initialized.value) {
-    queueMicrotask(() => {
-      if (uiEntries.value.length || end) {
-        initialized.value = true
-      }
-    })
+    if (uiEntries.value.length || end) {
+      initialized.value = true
+    }
   }
 
   if (applyExpandNodes) {
     // expand all nodes
-    queueMicrotask(() => {
-      expandNodesOnEndRun(ids, end)
-      if (resetExpandAll) {
-        treeFilter.value.expandAll = false
-      }
-    })
+    expandNodesOnEndRun(ids, end)
+    if (resetExpandAll) {
+      treeFilter.value.expandAll = false
+    }
     // refresh explorer
-    queueMicrotask(() => {
-      refreshExplorer(search, filter, end)
-    })
+    refreshExplorer(search, filter, end)
   }
 }
```

## Item 150

Commit subject: Refactor Elasticsearch log formatter to use timezone.from_timestamp (#67245)
File: `providers/elasticsearch/src/airflow/providers/elasticsearch/log/es_json_formatter.py` (apache/airflow)

```diff
diff --git a/providers/elasticsearch/src/airflow/providers/elasticsearch/log/es_json_formatter.py b/providers/elasticsearch/src/airflow/providers/elasticsearch/log/es_json_formatter.py
index 49e3f54a50..9cff71b18b 100644
--- a/providers/elasticsearch/src/airflow/providers/elasticsearch/log/es_json_formatter.py
+++ b/providers/elasticsearch/src/airflow/providers/elasticsearch/log/es_json_formatter.py
@@ -17,8 +17,5 @@
 from __future__ import annotations
 
-from datetime import datetime
-
-import pendulum
-
+from airflow.providers.elasticsearch.version_compat import AIRFLOW_V_3_3_PLUS
 from airflow.utils.log.json_formatter import JSONFormatter
 
@@ -33,7 +30,16 @@ class ElasticsearchJSONFormatter(JSONFormatter):
     def formatTime(self, record, datefmt=None):
         """Return the creation time of the LogRecord in ISO 8601 date/time format in the local time zone."""
-        # TODO: Use airflow.utils.timezone.from_timestamp(record.created, tz="local")
-        #  as soon as min Airflow 2.9.0
-        dt = datetime.fromtimestamp(record.created, tz=pendulum.local_timezone())
+        if AIRFLOW_V_3_3_PLUS:
+            from airflow.sdk import timezone
+
+            dt = timezone.from_timestamp(record.created, tz="local")
+        else:
+            # TODO: Remove this fallback when the minimum Airflow version is 3.3.0
+            from datetime import datetime
+
+            import pendulum
+
+            dt = datetime.fromtimestamp(record.created, tz=pendulum.local_timezone())
+
         s = dt.strftime(datefmt or self.default_time_format)
         if self.default_msec_format:
```

## Item 151

Commit subject: Refactor GTM implementation to support google tag gateway (#81011)
File: `packages/third-parties/src/google/gtm.tsx` (vercel/next.js)

```diff
diff --git a/packages/third-parties/src/google/gtm.tsx b/packages/third-parties/src/google/gtm.tsx
index 458923711c..40a2e8ee78 100644
--- a/packages/third-parties/src/google/gtm.tsx
+++ b/packages/third-parties/src/google/gtm.tsx
@@ -11,5 +11,5 @@ export function GoogleTagManager(props: GTMParams) {
   const {
     gtmId,
-    gtmScriptUrl = 'https://www.googletagmanager.com/gtm.js',
+    gtmScriptUrl,
     dataLayerName = 'dataLayer',
     auth,
@@ -21,7 +21,20 @@ export function GoogleTagManager(props: GTMParams) {
   currDataLayerName = dataLayerName
 
-  const gtmLayer = dataLayerName !== 'dataLayer' ? `&l=${dataLayerName}` : ''
-  const gtmAuth = auth ? `&gtm_auth=${auth}` : ''
-  const gtmPreview = preview ? `&gtm_preview=${preview}&gtm_cookies_win=x` : ''
+  const scriptUrl = new URL(
+    gtmScriptUrl || 'https://www.googletagmanager.com/gtm.js'
+  )
+  if (gtmId) {
+    scriptUrl.searchParams.set('id', gtmId)
+  }
+  if (dataLayerName !== 'dataLayer') {
+    scriptUrl.searchParams.set('l', dataLayerName)
+  }
+  if (auth) {
+    scriptUrl.searchParams.set('gtm_auth', auth)
+  }
+  if (preview) {
+    scriptUrl.searchParams.set('gtm_preview', preview)
+    scriptUrl.searchParams.set('gtm_cookies_win', 'x')
+  }
 
   useEffect(() => {
@@ -55,5 +68,5 @@ export function GoogleTagManager(props: GTMParams) {
         id="_next-gtm"
         data-ntpc="GTM"
-        src={`${gtmScriptUrl}?id=${gtmId}${gtmLayer}${gtmAuth}${gtmPreview}`}
+        src={scriptUrl.href}
         nonce={nonce}
       />
```

## Item 152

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

## Item 153

Commit subject: Simplify poolbar total slots (#53869)
File: `airflow-core/src/airflow/ui/src/pages/Dashboard/PoolSummary/PoolSummary.tsx` (apache/airflow)

```diff
diff --git a/airflow-core/src/airflow/ui/src/pages/Dashboard/PoolSummary/PoolSummary.tsx b/airflow-core/src/airflow/ui/src/pages/Dashboard/PoolSummary/PoolSummary.tsx
index f6e31fa263..8446542e40 100644
--- a/airflow-core/src/airflow/ui/src/pages/Dashboard/PoolSummary/PoolSummary.tsx
+++ b/airflow-core/src/airflow/ui/src/pages/Dashboard/PoolSummary/PoolSummary.tsx
@@ -38,15 +38,5 @@ export const PoolSummary = () => {
 
   const pools = data?.pools;
-  const totalSlots =
-    pools?.reduce(
-      (sum, pool) =>
-        sum +
-        pool.running_slots +
-        pool.queued_slots +
-        pool.deferred_slots +
-        pool.scheduled_slots +
-        pool.open_slots,
-      0,
-    ) ?? 0;
+  const totalSlots = pools?.reduce((sum, pool) => sum + pool.slots, 0) ?? 0;
   const aggregatePool: Slots = {
     deferred_slots: 0,
```

## Item 154

Commit subject: refactor: clean up places that needlessly list all RenderStages (#96907)
File: `packages/next/src/server/app-render/staged-rendering.ts` (vercel/next.js)

```diff
diff --git a/packages/next/src/server/app-render/staged-rendering.ts b/packages/next/src/server/app-render/staged-rendering.ts
index be71ad2e69..7ae3e30551 100644
--- a/packages/next/src/server/app-render/staged-rendering.ts
+++ b/packages/next/src/server/app-render/staged-rendering.ts
@@ -64,13 +64,6 @@ export class StagedRenderingController {
   syncInterruptReason: Error | null = null
 
-  triggers: Record<AdvanceableRenderStage, StageTrigger> = {
-    [RenderStage.ShellStatic]: createStageTrigger(),
-    [RenderStage.Static]: createStageTrigger(),
-    //
-    [RenderStage.ShellRuntime]: createStageTrigger(),
-    [RenderStage.Runtime]: createStageTrigger(),
-    //
-    [RenderStage.Dynamic]: createStageTrigger(),
-  }
+  triggers: Record<AdvanceableRenderStage, StageTrigger> =
+    createAdvanceableStageTriggers()
 
   constructor({
@@ -121,34 +114,27 @@ export class StagedRenderingController {
 
   shouldTrackSyncInterrupt(): boolean {
-    if (this.syncIOMode === SyncIOMode.Untracked) {
-      return false
-    }
-
-    switch (this.currentStage) {
-      case RenderStage.Before:
-        // If we haven't started the render yet, it can't be interrupted.
+    const { syncIOMode, currentStage } = this
+    switch (syncIOMode) {
+      case SyncIOMode.Untracked: {
         return false
-      case RenderStage.ShellStatic:
-      case RenderStage.Static:
-        return true
-      case RenderStage.ShellRuntime:
-      case RenderStage.Runtime: {
-        switch (this.syncIOMode) {
-          case SyncIOMode.AllowedInRuntimeOrDynamic: {
-            // Before `partialPrefetching`: Sync IO only errors in static stages.
-            return false
-          }
-          case SyncIOMode.AllowedInDynamic: {
-            return true
-          }
-        }
-        // NOT a fallthrough, but eslint doesn't understand that
       }
-      case RenderStage.Dynamic:
-      case RenderStage.Abandoned:
-        return false
-      default:
-        this.currentStage satisfies never
-        return false
+      case SyncIOMode.AllowedInRuntimeOrDynamic: {
+        // Legacy: track Sync IO only in static stages.
+        // Do not track it before the render, or in runtime/dynamic stages.
+        return (
+          currentStage > RenderStage.Before &&
+          currentStage <= RenderStage.Static
+        )
+      }
+      case SyncIOMode.AllowedInDynamic: {
+        // Track sync IO in all cacheable stages.
+        // This means all stages except:
+        // - before the render
+        // - in the dynamic stage
+        return (
+          currentStage > RenderStage.Before &&
+          currentStage < RenderStage.Dynamic
+        )
+      }
     }
   }
@@ -308,4 +294,15 @@ export class StagedRenderingController {
 }
 
+function createAdvanceableStageTriggers(): Record<
+  AdvanceableRenderStage,
+  StageTrigger
+> {
+  const triggers: Partial<Record<AdvanceableRenderStage, StageTrigger>> = {}
+  for (const stage of RENDER_STAGE_ADVANCE_ORDER) {
+    triggers[stage] = createStageTrigger()
+  }
+  return triggers as Record<AdvanceableRenderStage, StageTrigger>
+}
+
 function ignoreReject() {}
```

## Item 155

Commit subject: refactor(sql-orm-client): stream the mutation include read-back
File: `packages/3-extensions/sql-orm-client/src/collection-mutation-dispatch.ts` (prisma/prisma)

```diff
diff --git a/packages/3-extensions/sql-orm-client/src/collection-mutation-dispatch.ts b/packages/3-extensions/sql-orm-client/src/collection-mutation-dispatch.ts
index 090ef5029f..5911f93d7a 100644
--- a/packages/3-extensions/sql-orm-client/src/collection-mutation-dispatch.ts
+++ b/packages/3-extensions/sql-orm-client/src/collection-mutation-dispatch.ts
@@ -54,5 +54,6 @@ export function dispatchMutationRows<Row>(
   // are reloaded through the read path so relations resolve via the same
   // single-query builders, decode, and hidden-column stripping the read
-  // path uses — no parallel read-back implementation.
+  // path uses — no parallel read-back implementation. The reload streams;
+  // only the small set of identities is buffered to key it.
   const generator = async function* (): AsyncGenerator<Row, void, unknown> {
     const identityRows = await executeQueryPlan<Record<string, unknown>>(
@@ -60,5 +61,5 @@ export function dispatchMutationRows<Row>(
       compiled,
     ).toArray();
-    const rows = await reloadMutationRowsByIdentities<Row>({
+    yield* reloadMutationRowsByIdentities<Row>({
       contract,
       runtime,
@@ -69,7 +70,4 @@ export function dispatchMutationRows<Row>(
       includes,
     });
-    for (const row of rows) {
-      yield row;
-    }
   };
 
@@ -112,5 +110,5 @@ export function dispatchSplitMutationRows<Row>(
         );
       }
-      const rows = await reloadMutationRowsByIdentities<Row>({
+      yield* reloadMutationRowsByIdentities<Row>({
         contract,
         runtime,
@@ -121,16 +119,12 @@ export function dispatchSplitMutationRows<Row>(
         includes,
       });
-      for (const row of rows) {
-        yield row;
-      }
       return;
     }
 
     for (const plan of plans) {
-      const rows = await executeQueryPlan<Record<string, unknown>>(runtime, plan).toArray();
-      for (const rawRow of rows) {
-        const mapped = mapStorageRowToModelFields(contract, tableName, rawRow);
+      for await (const rawRow of executeQueryPlan<Record<string, unknown>>(runtime, plan)) {
+        const mapped = mapStorageRowToModelFields(contract, modelName, rawRow);
         if (hiddenColumns.length > 0) {
-          stripHiddenMappedFields(contract, tableName, mapped, hiddenColumns);
+          stripHiddenMappedFields(contract, modelName, mapped, hiddenColumns);
         }
         yield mapRow(mapped);
@@ -190,5 +184,7 @@ export async function executeMutationReturningSingleRow<Row>(
   }
 
-  const rows = await reloadMutationRowsByIdentities<Row>({
+  // Pull only the first reloaded row — a single mutated identity reloads
+  // to a single row, so the stream is advanced once rather than drained.
+  for await (const row of reloadMutationRowsByIdentities<Row>({
     contract,
     runtime,
@@ -198,9 +194,7 @@ export async function executeMutationReturningSingleRow<Row>(
     selectedFields,
     includes,
-  });
-  const result = rows[0];
-  if (!result) {
-    throw new Error(onMissingRowMessage);
+  })) {
+    return row;
   }
-  return result;
+  throw new Error(onMissingRowMessage);
 }
```

## Item 156

Commit subject: refactor: eliminate silent no-op writes in cart and order data layer
File: `examples/retail-store/src/data/carts.ts` (prisma/prisma)

```diff
diff --git a/examples/retail-store/src/data/carts.ts b/examples/retail-store/src/data/carts.ts
index 86a5d8d7a9..b59bff7006 100644
--- a/examples/retail-store/src/data/carts.ts
+++ b/examples/retail-store/src/data/carts.ts
@@ -34,7 +34,4 @@ export function clearCart(db: Db, userId: string) {
 }
 
-// Raw commands pass filter objects directly to the MongoDB driver, so bare
-// ObjectId values work without MongoParamRef wrapping (unlike ORM filters
-// which go through AST lowering — see objectIdEq).
 export async function addToCart(
   db: Db,
@@ -51,5 +48,9 @@ export async function addToCart(
   const plan = db.raw
     .collection('carts')
-    .updateOne({ userId: new ObjectId(userId) }, { $push: { items: item } })
+    .findOneAndUpdate(
+      { userId: new ObjectId(userId) },
+      { $push: { items: item }, $setOnInsert: { userId: new ObjectId(userId) } },
+      { upsert: true },
+    )
     .build();
   await executeRaw(db, plan);
```

## Item 157

Commit subject: refactor(sql-contract,mongo-contract): re-key validator fragments on discriminator
File: `packages/2-mongo-family/1-foundation/mongo-contract/src/contract-schema.ts` (prisma/prisma)

```diff
diff --git a/packages/2-mongo-family/1-foundation/mongo-contract/src/contract-schema.ts b/packages/2-mongo-family/1-foundation/mongo-contract/src/contract-schema.ts
index e90b7dd7a8..7ec3678634 100644
--- a/packages/2-mongo-family/1-foundation/mongo-contract/src/contract-schema.ts
+++ b/packages/2-mongo-family/1-foundation/mongo-contract/src/contract-schema.ts
@@ -318,27 +318,46 @@ const StorageCollectionSchema = type({
 });
 
+function collectionEntrySchema(fragments?: ReadonlyMap<string, Type<unknown>>): Type<unknown> {
+  if (fragments === undefined || fragments.size === 0) {
+    return StorageCollectionSchema;
+  }
+  return type('unknown').narrow((entry, ctx) => {
+    if (typeof entry !== 'object' || entry === null || Array.isArray(entry)) {
+      return ctx.mustBe('an object');
+    }
+    const kind = (entry as { kind?: unknown }).kind;
+    if (typeof kind === 'string') {
+      const fragment = fragments.get(kind);
+      if (fragment !== undefined) {
+        const parsed = fragment(entry);
+        if (parsed instanceof type.errors) {
+          return ctx.reject({ expected: parsed.summary });
+        }
+        return true;
+      }
+    }
+    const parsed = StorageCollectionSchema(entry);
+    if (parsed instanceof type.errors) {
+      return ctx.reject({ expected: parsed.summary });
+    }
+    return true;
+  });
+}
+
 /**
  * Builds the per-namespace envelope schema for Mongo storage. Pack
- * contributions are folded in as optional `'<slotKey>?': type({
- * '[string]': fragment })` entries so the structural check covers
- * slots introduced outside the family core. Mongo today has no pack
- * contributions; the composition surface exists for symmetry with SQL
- * and as the substrate for future entity kinds.
+ * contributions are keyed by the descriptor's `discriminator` and
+ * validate each entry by matching the entry's `kind` field. Mongo today
+ * has no pack contributions; the composition surface exists for symmetry
+ * with SQL and as the substrate for future entity kinds.
  */
 export function createMongoNamespaceEnvelopeSchema(
   fragments?: ReadonlyMap<string, Type<unknown>>,
 ): Type<unknown> {
-  const slotEntries: Record<string, Type<unknown>> = {};
-  if (fragments) {
-    for (const [slotKey, fragment] of fragments) {
-      slotEntries[`${slotKey}?`] = type({ '[string]': fragment });
-    }
-  }
   return type({
     '+': 'reject',
     id: 'string',
     'kind?': 'string',
-    'collections?': type({ '[string]': StorageCollectionSchema }),
-    ...slotEntries,
+    'collections?': type({ '[string]': collectionEntrySchema(fragments) }),
   }) as Type<unknown>;
 }
```

## Item 158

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

## Item 159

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

## Item 160

Commit subject: refactor(target-postgres): make PostgresMigrationPlanner satisfy MigrationPlanner directly
File: `packages/3-targets/3-targets/postgres/src/exports/control.ts` (prisma/prisma)

```diff
diff --git a/packages/3-targets/3-targets/postgres/src/exports/control.ts b/packages/3-targets/3-targets/postgres/src/exports/control.ts
index d840354a76..d8d75fe158 100644
--- a/packages/3-targets/3-targets/postgres/src/exports/control.ts
+++ b/packages/3-targets/3-targets/postgres/src/exports/control.ts
@@ -4,5 +4,4 @@ import {
 } from '@prisma-next/adapter-postgres/control';
 import type { ColumnDefault, Contract } from '@prisma-next/contract/types';
-import { errorPlanDoesNotSupportAuthoringSurface } from '@prisma-next/errors/migration';
 import type {
   SqlControlFamilyInstance,
@@ -19,8 +18,5 @@ import type { TargetBoundComponentDescriptor } from '@prisma-next/framework-comp
 import type {
   ControlTargetInstance,
-  MigrationPlanner,
-  MigrationPlanWithAuthoringSurface,
   MigrationRunner,
-  MigrationScaffoldContext,
   OperationDescriptor,
 } from '@prisma-next/framework-components/control';
@@ -131,36 +127,6 @@ const postgresTargetDescriptor: SqlControlTargetDescriptor<'postgres', PostgresP
     ...postgresTargetDescriptorMeta,
     migrations: {
-      createPlanner(_family: SqlControlFamilyInstance): MigrationPlanner<'sql', 'postgres'> {
-        const inner = createPostgresMigrationPlanner();
-        return {
-          plan(options) {
-            // The framework's planner options omit `schemaName`; Postgres's
-            // own planner defaults to `'public'` when it's absent, so this
-            // cast is safe for the framework-facing surface.
-            const result = inner.plan(options as never);
-            if (result.kind === 'failure') {
-              return { kind: 'failure', conflicts: result.conflicts };
-            }
-            return {
-              kind: 'success',
-              plan: {
-                ...result.plan,
-                renderTypeScript(): string {
-                  throw errorPlanDoesNotSupportAuthoringSurface({ targetId: 'postgres' });
-                },
-              },
-            };
-          },
-          emptyMigration(context: MigrationScaffoldContext): MigrationPlanWithAuthoringSurface {
-            return {
-              targetId: 'postgres',
-              destination: { storageHash: context.toHash },
-              operations: [],
-              renderTypeScript(): string {
-                return renderDescriptorTypeScript([], context);
-              },
-            };
-          },
-        };
+      createPlanner(_family: SqlControlFamilyInstance) {
+        return createPostgresMigrationPlanner();
       },
       createRunner(family) {
```
