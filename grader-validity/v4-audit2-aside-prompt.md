# V4 check 2: 40 code review comments

You are labelling code review comments from open-source pull requests. For each item, read the file, the code the comment is attached to, and the comment.

Does the comment ask the author to change the code to make it easier to read, understand or change later, without saying the code is wrong?

- **M**: naming, splitting or restructuring functions/modules, removing duplication, simplifying logic, reducing nesting or complexity, removing dead or unused code, clearer types or fewer casts, explaining code with comments or docstrings, moving code to a better place, consistency with project conventions.
- **O**: anything else: a bug or wrong behaviour, a question, missing or wrong tests, performance, security, API or product behaviour, user-facing text, formatting/whitespace only, praise or thanks, "nit" about style that a formatter would fix, or a comment whose meaning is unclear.

Reply with a table only: `| item | M/O | one-line reason |`, one row per item, all 40 rows.

## Item 1

File: `src/transformers/models/minicpm5_moe/modular_minicpm5_moe.py` (huggingface/transformers)

```diff
+from ...processing_utils import Unpack
+from ...utils import TransformersKwargs, auto_docstring
+from ...utils.generic import maybe_autocast
+from ..deepseek_v3.modeling_deepseek_v3 import (
+    DeepseekV3DecoderLayer,
+    DeepseekV3Experts,
+    DeepseekV3ForCausalLM,
+    DeepseekV3MLP,
+    DeepseekV3Model,
+    DeepseekV3MoE,
+    DeepseekV3PreTrainedModel,
+    DeepseekV3RMSNorm,
+    DeepseekV3TopkRouter,
+)
+from ..llama.modeling_llama import LlamaAttention, apply_rotary_pos_emb, repeat_kv
+
+
+@auto_docstring(checkpoint="openbmb/MiniCPM5-15B-A2.5B")
+@strict
+class MiniCPM5MoeConfig(PreTrainedConfig):
```

Comment:
> Add `MiniCPM5MoeRotaryEmbedding` as a pass subclass of `DeepseekV3RotaryEmbedding`. The generated `modeling_minicpm5_moe.py` currently duplicates the RoPE implementation line-for-line; the modular should inherit it explicitly, just like `MiniCPM5MoeRMSNorm` does.
> 
> ```suggestion
> from ..deepseek_v3.modeling_deepseek_v3 import (
>     DeepseekV3DecoderLayer,
>     DeepseekV3Experts,
>     DeepseekV3ForCausalLM,
>     DeepseekV3MLP,
>     DeepseekV3Model,
>     DeepseekV3MoE,
>     DeepseekV3PreTrainedModel,
>     DeepseekV3RMSNorm,
>     DeepseekV3RotaryEmbedding,
>     DeepseekV3TopkRouter,
> )
> ```

## Item 2

File: `docs/data/material/components/skeleton/skeleton.md` (mui/material-ui)

```diff
@@ -105,7 +105,19 @@ The background color of the skeleton uses the least amount of luminance to be vi
 
 ### ARIA
 
-None.
+Skeletons render empty elements, so screen readers skip them.
```

Comment:
> Skeletons aren't always empty: when children are passed, they're rendered with `visibility: hidden`, which also hides them from assistive technologies. The outcome is the same, so maybe phrase it without "empty":
> 
> ```suggestion
> Skeletons have no accessible content, so screen readers skip them.
> ```

## Item 3

File: `packages/vitest/src/node/pools/rpc.ts` (vitest-dev/vitest)

```diff
@@ -176,27 +176,38 @@ export function createMethodsRPC(project: TestProject, methodsOptions: MethodsOp
       const environment = getEnvironment(environmentName)
       const moduleGraph = environment.moduleGraph
       const seen = new Set<string>()
+      const noSkips: ReadonlySet<string> = new Set()
 
-      async function walkNode(node: EnvironmentModuleNode): Promise<void> {
-        const children: Promise<void>[] = []
+      // `skip`: ids the root test file replaces with a `vi.mock` factory; the
+      // worker never requests them, another root that imports them still does
+      async function walkNode(node: EnvironmentModuleNode, skip: ReadonlySet<string>): Promise<void> {
+        const children: Promise<unknown>[] = []
+        // `import()`-only targets are fetched on demand if the import ever runs
+        const dynamicOnly = getPrewarmHints(environment, node)?.dynamicDeps
         for (const child of node.importedModules) {
           if (child.url == null || seen.has(child.url)) {
             continue
           }
+          if (child.id != null && skip.has(child.id)) {
```

Comment:
> Having two sets that both basically do the same thing feels like over-engineering - can't we combine them? They use different ids now, but they don't have to

## Item 4

File: `lib/rules/no-useless-constructor.js` (eslint/eslint)

```diff
@@ -218,7 +218,13 @@ module.exports = {
 					: body.length === 0
 			) {
 				context.report({
-					node,
+					loc: {
+						start: node.loc.start,
+						end: context.sourceCode.getFirstToken(
```

Comment:
> ```suggestion
> 						end: sourceCode.getFirstToken(
> ```
> 
> Could we also use destructuring (or a similar approach) here to get the `sourceCode` instance at the top of `create(context)`?
> 
> `context.sourceCode` is accessed in three places, so extracting it would be small but could reduce repeated lookups.

## Item 5

File: `sklearn/preprocessing/_polynomial.py` (scikit-learn/scikit-learn)

```diff
@@ -967,6 +968,11 @@ def fit(self, X, y=None, sample_weight=None):
         )
         self._unique_knot_mask = n_unique_knots == 1
 
+        # Make sure the array passed to BSpline.construct_fast() is contiguous,
+        # to ensure no mutation happens as a side-effect. Without this
+        # `check_estimator_internal_state_unchanged_by_inference()` fails.
+        knots = check_array(knots, order="F")
```

Comment:
> I'd rather explain the actual reason here than refer to the check. Something like:
> ```suggestion
>         # scipy's BSpline replaces a non-contiguous `t` with a contiguous copy
>         # on first evaluation, which would make `transform` mutate `bsplines_`.
>         knots = np.asfortranarray(knots)
> ```

## Item 6

File: `tests/lib/cli-engine/formatters/stylish.js` (eslint/eslint)

```diff
+				],
+			},
+		];
+
+		it("`color: false` should disable colors", () => {
+			const result = formatter(code, { color: false });
+
+			assert.notMatch(result, ansiEscapePattern);
+			assert.strictEqual(result, util.stripVTControlCharacters(result));
+		});
+
+		it("`color: false` should ignore environment variable", () => {
+			process.env.FORCE_COLOR = 1;
+
+			const result = formatter(code, { color: false });
+
+			assert.notMatch(result, ansiEscapePattern);
+			assert.strictEqual(result, util.stripVTControlCharacters(result));
+
+			delete process.env.FORCE_COLOR;
```

Comment:
> Same as the previous comment, can we restore the original value in an `afterEach()`?

## Item 7

File: `sklearn/ensemble/_hist_gradient_boosting/gradient_boosting.py` (scikit-learn/scikit-learn)

```diff
+
+        active_wait = _openmp_uses_active_wait()
+        if not active_wait and n_samples * n_features <= 2_000_000:
+            return 1
+
+        # Empirically, HGB almost always scales counter-productively past 64 threads
+        max_n_threads = min(max_n_threads, 64)
+        if not active_wait and n_samples * n_features <= 20_000_000:
+            max_n_threads = min(max_n_threads, 4)
+
+        # Compute the per-thread chunk size first, then derive how many threads
+        # are actually needed to cover n_features with that chunk size: this can
+        # be lower than max_n_threads, avoiding threads with little to no work.
+        n_features_per_thread = math.ceil(n_features / max_n_threads)
+        n_threads_for_features = math.ceil(n_features / n_features_per_thread)
+
+        if not active_wait:
+            return n_threads_for_features
+
+        # Very empirical: more samples warrant more threads:
```

Comment:
> ```suggestion
>         # Very empirical: more samples warrant more threads when
>         # sample-wise parallel regions start to dominate which could be the
>         # case on datasets with small number of features but very large
>         # numbers of data points.
> ```

## Item 8

File: `sklearn/utils/_openmp_helpers.pyx` (scikit-learn/scikit-learn)

```diff
+    threads at the start of the next parallel region is fast, while waking up
+    sleeping threads is slow. So with passive wait, multi-threading only pays off on
+    larger workloads.
+
+    How long idle threads spin before sleeping is set by ``GOMP_SPINCOUNT`` for GNU's
+    ``libgomp`` (a number of iterations) and by ``KMP_BLOCKTIME`` for Intel's and
+    LLVM's ``libomp`` (a duration). Their defaults depend on the runtime, its version,
+    its build options and even the CPU, and ``OMP_WAIT_POLICY`` changes them too. So
+    rather than guessing from environment variables, this starts a short-lived
+    subprocess with ``OMP_DISPLAY_ENV=VERBOSE``, in which the runtime prints the
+    values it uses, and looks for one meaning passive wait (see
+    ``_PASSIVE_WAIT_PATTERNS``).
+
+    The result is cached for the process, and written to ``SKLEARN_OMP_WAIT_POLICY``
+    in ``os.environ`` so that processes started later (e.g. joblib workers) skip the
+    detection.
+
+    If ``SKLEARN_OMP_WAIT_POLICY`` is set to ``"active"`` or ``"passive"``
+    (case-insensitive), its value is used without any detection. It does not change
+    the wait policy of the OpenMP runtime itself.
```

Comment:
> ```suggestion
>     If ``SKLEARN_OMP_WAIT_POLICY`` is set (by a user) to ``"active"`` or ``"passive"``
>     (case-insensitive), this value is used without any further automatic detection. Note, however, that it does not change
>     the wait policy of the OpenMP runtime itself.
> ```
> If setting ``SKLEARN_OMP_WAIT_POLICY`` manually does not change the OpenMP runtime policy, what good does it do to set it manually?

## Item 9

File: `fastapi/security/utils.py` (fastapi/fastapi)

```diff
+_SecurityDepFunc = TypeVar(
+    "_SecurityDepFunc", bound=Callable[[Any, HTTPConnection], Awaitable[Any]]
+)
+
+
+def handle_exc_for_ws(func: _SecurityDepFunc) -> _SecurityDepFunc:
+    @wraps(func)
+    async def wrapper(self: Any, request: HTTPConnection) -> Any:
+        try:
+            return await func(self, request)
+        except HTTPException as e:
+            if not isinstance(request, WebSocket):
+                raise e
+            # close before accepted with result a HTTP 403 so the exception argument is ignored
+            # ref: https://asgi.readthedocs.io/en/latest/specs/www.html#close-send-event
+            raise WebSocketException(
+                code=WS_1008_POLICY_VIOLATION, reason=e.detail
+            ) from None
+
+    return wrapper  # type: ignore
```

Comment:
> With the new Starlette version (0.37.0), you don't need this.

## Item 10

File: `docs/src/use/migrate-to-10.0.0.md` (eslint/eslint)

```diff
@@ -19,6 +19,7 @@ The lists below are ordered roughly by the number of users each change is expect
 - [`eslint:recommended` has been updated](#eslint-recommended)
 - [New configuration file lookup algorithm](#config-lookup-from-file)
 - [Old config format no longer supported](#remove-eslintrc)
+- [JSX references are now tracked](#jsx-reference-tracking)
```

Comment:
> I think we should add this to `### Breaking changes for plugin developers` as well, because it can affect custom rules that might have not been expecting JSXIdentifier references.

## Item 11

File: `src/transformers/models/step3p7/modular_step3p7.py` (huggingface/transformers)

```diff
+            for shape, stacked_patches in grouped_patches.items():
+                resized = self.resize(
+                    stacked_patches, SizeDict(height=patch_size, width=patch_size), resample=resample
+                )
+                grouped_patches[shape] = self.rescale_and_normalize(
+                    resized, do_rescale, rescale_factor, do_normalize, image_mean, image_std
+                )
+            nested_pixel_values_local = reorder_images(grouped_patches, grouped_index, is_nested=True)
+            # Flatten back to (total_patches, C, H, W): `Step3p7Model.get_image_features` slices this
+            # flat tensor per image using `num_local_patches`.
+            data["pixel_values_local"] = torch.stack(
+                [patch for per_image_patches in nested_pixel_values_local for patch in per_image_patches]
+            )
+
+        result = BatchFeature(data=data, tensor_type=return_tensors)
+        if max_patches:
+            # Pad every image's mask to `max_patches` so the output is a uniform (batch, max_patches)
+            result["patch_newline_masks"] = [
+                mask + [False] * (max_patches - len(mask)) for mask in patch_newline_masks
+            ]
```

Comment:
> nit: can be under the prev block where:
> 
> ```
> if num_local_patches > 0: group_images_by_shape/rescale/resize patches
> ```

## Item 12

File: `doc/source/user_guide/indexing.rst` (pandas-dev/pandas)

```diff
+
+In addition to existing columns, computed columns can be included via
+:func:`pandas.col` expressions or callables. A positional expression keeps the
+name of the underlying column, while a keyword argument names the resulting
+column. Later arguments can refer to columns computed earlier in the same call:
+
+.. ipython:: python
+
+   df.select('A', pd.col('B') * 2, C=pd.col('A') + pd.col('B'), D=pd.col('C') > 0)
+
+A computed column with the same name as an existing column replaces it for
+later arguments. It does not replace a column that was already selected, so
+the result can contain duplicate column labels:
+
+.. ipython:: python
+
+   df.select('A', A=pd.col('A') * 2, E=pd.col('A'))
+
+
 .. warning::
```

Comment:
> The warning will now appear to be about `select`, so maybe move the ``` Selecting columns with ``select`` ``` section just after this warning?

## Item 13

File: `airflow-core/src/airflow/models/taskinstance.py` (apache/airflow)

```diff
@@ -1815,6 +1859,7 @@ def get_last_try_numbers(
 
     def prepare_db_for_next_try(self, session: Session) -> TaskInstance:
         """Archive this UUID and return its successor in the caller's transaction."""
+        # _reset_orphaned_attempts writes the same rows in bulk; change both.
```

Comment:
> **[warning]** Two writers of the same rows, kept in step by a "change both" comment.
> 
> `_reset_orphaned_attempts` repeats three things that `archive()` and `prepare_db_for_next_try()` already do: lock the current rows and refuse an attempt that left the working set, write the archived columns, and build the successor row plus its carried note. The two helpers this PR extracts (`_get_archived_changes`, `_get_successor_overrides`) share the decisions, and the column-by-column test catches a drift in what is written today, but a column or child row added to one path later still has to be remembered in the other, and the comment is the only thing that says so.
> 
> Would it work to have one writer and make the single attempt its one-element case? The bulk method already takes the per-row inputs from the objects; with the successor's `state` and `retry_at` passed per attempt (today fixed to `None`), `prepare_db_for_next_try` could call it with `[self]` and load the successor it returns, and the `up_for_retry` detour inside the bulk method would go away with it. The cost is that the single path then archives through a Core `UPDATE` followed by `set_committed_value`, as the bulk path does now, where it flushes ORM changes today, so every caller of `prepare_db_for_next_try` would need the same before/after check your new test does for the orphan path.
> 
> If that is more than this PR should carry, I am fine with it as a follow-up, but I would rather see it tracked than left to the comment.

## Item 14

File: `sklearn/preprocessing/_data.py` (scikit-learn/scikit-learn)

```diff
@@ -2879,24 +2912,32 @@ def fit(self, X, y=None):
             )
 
         X = self._check_inputs(X, in_fit=True, copy=False)
-        n_samples = X.shape[0]
+        if sample_weight is None:
+            n_samples = X.shape[0]
+        else:
+            sample_weight = _check_sample_weight(sample_weight, X, dtype=X.dtype)
+            n_samples = np.sum(sample_weight)
 
         if self.n_quantiles > n_samples:
             warnings.warn(
                 "n_quantiles (%s) is greater than the total number "
                 "of samples (%s). n_quantiles is set to "
                 "n_samples." % (self.n_quantiles, n_samples)
             )
```

Comment:
> Here is the warning message in question in https://github.com/scikit-learn/scikit-learn/pull/32761#discussion_r2817893415

## Item 15

File: `src/transformers/models/bailing_hybrid/modeling_bailing_hybrid.py` (huggingface/transformers)

```diff
@@ -947,6 +950,11 @@ def _init_weights(self, module):
         elif isinstance(module, BailingHybridRMSNormGated):
             init.ones_(module.weight)
 
+    def get_correct_experts_implementation(self, requested_experts: str | None) -> str:
+        if requested_experts == "sonicmoe" and any(self.config.expert_swiglu_limit_list or []):
+            raise ValueError("SonicMoE does not support Ling's post-activation SwiGLU clipping.")
+        return super().get_correct_experts_implementation(requested_experts)
```

Comment:
> it's sonicmoe experts impl (in sonicmoe.py) that should raise an error if expert_swiglu_limit_list is defined not here

## Item 16

File: `packages/core/test/router/router-execution-context.spec.ts` (nestjs/nest)

```diff
+
+      it('should watch the raw response when the request socket cannot report the close', async () => {
+        const { producer, observable } = createProducer();
+        const socketlessRequest = { socket: { remoteAddress: '127.0.0.1' } };
+        const rawResponse = new PassThrough();
+
+        const pending = handler(
+          observable,
+          { raw: rawResponse },
+          socketlessRequest,
+        );
+        await new Promise(resolve => setImmediate(resolve));
+        rawResponse.emit('close');
+        await new Promise(resolve => setImmediate(resolve));
+
+        expect(producer.tornDown).toBe(true);
+        expect(rawResponse.listenerCount('close')).toBe(0);
+
+        rawResponse.destroy();
+        await pending.catch(() => undefined);
```

Comment:
> nit: `pending` already resolves once the close is seen, so `destroy()` and the `.catch()` aren't needed. Ending like the previous spec also asserts nothing is sent in the raw case:
> 
> ```suggestion
>         await pending;
>         expect(adapterReplySpy).not.toHaveBeenCalled();
> ```

## Item 17

File: `src/transformers/models/step3p7/modular_step3p7.py` (huggingface/transformers)

```diff
+            if config.mlp_layer_types[layer_idx] == "sparse"
+            else Step3p7MLP(config, swiglu_limit=swiglu_limit_shared)
+        )
+
+        self.input_layernorm = Step3p7RMSNorm(config.hidden_size, eps=config.rms_norm_eps)
+        self.post_attention_layernorm = Step3p7RMSNorm(config.hidden_size, eps=config.rms_norm_eps)
+
+
+class Step3p7TextModel(Gemma3TextModel):
+    _no_split_modules = ["Step3p7DecoderLayer"]
+    config: Step3p7TextConfig
+    _can_record_outputs = {"hidden_states": Step3p7DecoderLayer}
+
+    def __init__(self, config: Step3p7TextConfig):
+        super().__init__(config)
+        self.embed_tokens = nn.Embedding(config.vocab_size, config.hidden_size, self.padding_idx)
+        self.layers = nn.ModuleList([Step3p7DecoderLayer(config, i) for i in range(config.num_hidden_layers)])
+        self.norm = Step3p7RMSNorm(config.hidden_size, eps=config.rms_norm_eps)
+        self.rotary_emb = Step3p7RotaryEmbedding(config=config)
+        if config.num_nextn_predict_layers:
```

Comment:
> this is mtp right? full support for mtp was merged you can probably remove this here

## Item 18

File: `packages/excalidraw/components/App.tsx` (excalidraw/excalidraw)

```diff
+
+    const initializedImageElementsMap = new Map(
+      initializedImageElements.map((el) => [el.id, el]),
+    );
+
+    const selectedElementIds = Object.fromEntries(
+      initializedImageElements.map((el) => [el.id, true as const]),
+    );
+    const nextElements = this.scene
+      .getElementsIncludingDeleted()
+      .map((element) => initializedImageElementsMap.get(element.id) ?? element);
+
+    this.updateScene({
+      appState: {
+        selectedElementIds: makeNextSelectedElementIds(
+          selectedElementIds,
+          this.state,
+        ),
+      },
+      elements: nextElements,
```

Comment:
> I would suggest using explicit captureUpdate action here, so it's clear we want to capture this update (instead of relying on `actionFinalize`).

## Item 19

File: `sklearn/ensemble/_hist_gradient_boosting/gradient_boosting.py` (scikit-learn/scikit-learn)

```diff
@@ -1734,7 +1740,7 @@ class HistGradientBoostingRegressor(RegressorMixin, BaseHistGradientBoosting):
     >>> X, y = load_diabetes(return_X_y=True)
     >>> est = HistGradientBoostingRegressor().fit(X, y)
     >>> est.score(X, y)
-    0.92...
+    0.93...
```

Comment:
> Why is that?

## Item 20

File: `src/transformers/distributed/tensor_parallel.py` (huggingface/transformers)

```diff
+        config = module.config
+        head_dim = getattr(config, "head_dim", None) or config.hidden_size // config.num_attention_heads
+        unit = weight.shape[-1] // head_dim
+        module._unit_mesh = _unit_mesh(mesh, unit)
+        # bias is added once after the reduce, so it stays replicated
+        placements = [Replicate(), Replicate()] if param == "bias" else [Shard(meta.ndim - 1), Replicate()]
+        module._parameters[param] = torch.nn.Parameter(
+            distribute_tensor(meta, module._unit_mesh, placements, src_data_rank=None),
+            requires_grad=meta.requires_grad,
+        )
+
+    def transform_inputs_pre_forward(self, module, args, kwargs, mesh):
+        x = args[0]
+        if self.should_use_local_tensors(module):
+            return (x.to_local() if isinstance(x, DTensor) else x,) + args[1:], kwargs
+        # `UnitColwiseParallel` already leaves its output on an equivalent unit mesh.
+        if not isinstance(x, DTensor):
+            x = DTensor.from_local(x, module._unit_mesh, [Shard(-1), Replicate()], run_check=True)
+        elif x.device_mesh != module._unit_mesh:
+            x = DTensor.from_local(x.to_local(), module._unit_mesh, [Shard(-1), Replicate()], run_check=True)
```

Comment:
> same comment as for UnitColwise about why `run_check=True`

## Item 21

File: `airflow-core/src/airflow/models/dagrun.py` (apache/airflow)

```diff
@@ -1355,15 +1383,15 @@ def recalculate(self) -> _UnfinishedStates:
             self.notify_dagrun_state_changed(msg="success")
 
             if dag.has_on_success_callback:
-                last_succeeded_ti: TI | None = max(
+                last_succeeded_ti: TI | FinishedTI | None = max(
                     (ti for ti in tis if ti.state == TaskInstanceState.SUCCESS),
                     key=lambda ti: ti.end_date or timezone.make_aware(datetime.min),
                     default=None,
                 )
                 callback = self.produce_dag_callback(
                     dag=dag,
                     success=True,
-                    relevant_ti=last_succeeded_ti,
+                    relevant_ti=self._ensure_type_task_instance(last_succeeded_ti, session=session),
```

Comment:
> Same as above, always finished ti

## Item 22

File: `providers/keycloak/src/airflow/providers/keycloak/auth_manager/services/token.py` (apache/airflow)

```diff
+    """
+    auth_manager = get_auth_manager()
+    try:
+        user = cast("KeycloakAuthManagerUser | None", async_to_sync(auth_manager.get_user_from_token)(token))
+    except jwt.PyJWTError:
+        user = None
+    if not user or not user.refresh_token:
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid token")
+
+    client = KeycloakAuthManager.get_keycloak_client()
+    try:
+        tokens = client.refresh_token(user.refresh_token)
+    except KeycloakError:
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid token")
+
+    user.access_token = tokens["access_token"]
+    user.refresh_token = tokens["refresh_token"]
+    # The signature and expiry were verified by get_user_from_token above.
+    expires_at = jwt.decode(token, options={"verify_signature": False})["exp"]
+    return auth_manager.generate_api_jwt(user, expiration_time_in_seconds=int(expires_at - time.time()))
```

Comment:
>  A refresh can return a token that is already expired. services/token.py:322 computes the lifetime as int(exp - time.time()), but validation allows jwt_leeway (10s by default). A token that expired 5 seconds ago passes validation and comes back with a lifetime of -5. Fix: reject a remaining lifetime of 0 or less.

## Item 23

File: `src/transformers/integrations/finegrained_fp8.py` (huggingface/transformers)

```diff
@@ -711,6 +711,7 @@ def fp8_grouped_mm_experts_forward(
 
 
 class FP8Experts(nn.Module):
+    _fp8_experts_clamp_after_activation = False
```

Comment:
> ok so this is specific to fp8 to additionally clamp after the activation? I'd rather we do not add this here and have a proper attr, even if not used in the non fp8 path we can comment on that attribute
> 
> So e.g. a common attr `self.limit_after_act = True`

## Item 24

File: `docs/data/material/customization/focus-visible/FullFocusVisibleDemo.tsx` (mui/material-ui)

```diff
@@ -204,6 +224,23 @@ export default function FullFocusVisibleDemo() {
           <Row label="Switch">
             <FormControlLabel control={<Switch defaultChecked />} label="Switch" />
           </Row>
+          <Row label="InputBase">
+            <InputBase placeholder="Test" />
+          </Row>
+          <Row label="TextField" secondary="(filled + disableUnderline)">
+            <TextField
```

Comment:
> <img width="386" height="142" alt="Image" src="https://github.com/user-attachments/assets/a500f118-3ce1-4607-a689-2a9a1fb53c28" />
> 
> should we leave a bit of space between the floating label and the outline?

## Item 25

File: `src/transformers/models/llava_onevision1_5/modular_llava_onevision1_5.py` (huggingface/transformers)

```diff
+        vision_start_token_id (`int`, *optional*, defaults to 151652):
+            The token index to denote start of vision input.
+        vision_end_token_id (`int`, *optional*, defaults to 151653):
+            The token index to denote end of vision input.
+
+    ```python
+    >>> from transformers import LlavaOnevision1_5Model, LlavaOnevision1_5Config
+
+    >>> # Initializing a LlavaOnevision1_5 style configuration
+    >>> configuration = LlavaOnevision1_5Config()
+
+    >>> # Initializing a model from the Llava-Onevision-1.5-8B style configuration
+    >>> model = LlavaOnevision1_5Model(configuration)
+
+    >>> # Accessing the model configuration
+    >>> configuration = model.config
+    ```"""
+
+    model_type = "llava_onevision1_5"
+    sub_configs = {"vision_config": LlavaOnevision1_5VisionConfig, "text_config": CONFIG_MAPPING["qwen3"]}
```

Comment:
> the text config in this case is mapped to `AutoConfig` as it can be any LM technically

## Item 26

File: `packages/next/src/server/dev/hot-reloader-shared-utils.ts` (vercel/next.js)

```diff
 
-    let res
+    let response
 
     try {
-      // use NPM registry regardless user using Yarn
-      res = await fetch('https://registry.npmjs.org/-/package/next/dist-tags')
+      const registry = await getRegistry()
+      response = await fetch(`${registry}-/package/next/dist-tags`)
     } catch {
-      // ignore fetch errors
+      return { installed, staleness: 'unknown' }
     }
+    const contentType = response.headers.get('content-type')
 
-    if (!res || !res.ok) return { installed, staleness: 'unknown' }
+    if (
+      !response.ok ||
+      // only reject if content-type is explicitly not JSON, absent content-type is treated as valid registry response
+      (contentType !== null && contentType !== 'application/json')
```

Comment:
> could be `application/json; charset=utf-8` so this is too fragile. try-catch it is then.

## Item 27

File: `sklearn/ensemble/_hist_gradient_boosting/binning.py` (scikit-learn/scikit-learn)

```diff
+
+    # Calculate midpoints if distinct values <= max_bins
     if len(distinct_values) <= max_bins:
         midpoints = distinct_values[:-1] + distinct_values[1:]
-        midpoints *= 0.5
+        bin_thresholds = midpoints * 0.5
+
+    elif sample_weight is None:
+        percentiles = np.linspace(0, 100, num=max_bins + 1)
+        percentiles = percentiles[1:-1]
+        bin_thresholds = np.percentile(
+            col_data, percentiles, method="averaged_inverted_cdf"
+        )
+        assert bin_thresholds.shape[0] == max_bins - 1
+
     else:
         # We could compute approximate midpoint percentiles using the output of
         # np.unique(col_data, return_counts) instead but this is more
         # work and the performance benefit will be limited because we
         # work on a fixed-size subsample of the full data.
```

Comment:
> I think this comment belongs to the `elif sample_weight is None:` block above. 

## Item 28

File: `examples/workflow/app/api/runs/[runId]/stream/route.ts` (vercel/next.js)

```diff
@@ -0,0 +1,19 @@
+import { getRun } from "workflow/api";
+
+export async function GET(
+  request: Request,
+  { params }: { params: Promise<{ runId: string }> },
```

Comment:
> Could you follow up with, https://nextjs.org/docs/app/api-reference/file-conventions/route#route-context-helper
> 

## Item 29

File: `tools/internal-rules/no-debug-template-literals.js` (eslint/eslint)

```diff
+					templateLiteral,
+					newArguments.join(", "),
+				);
+			};
+		}
+
+		return {
+			CallExpression(node) {
+				if (!isDebugCallee(node.callee, methodNames)) {
+					return;
+				}
+
+				const [formatArgument] = node.arguments;
+
+				if (formatArgument?.type !== "TemplateLiteral") {
+					return;
+				}
+
+				// No suggestion is provided when there are multiple arguments.
+				const suggest =
```

Comment:
> This condition (`node.arguments.length === 1`) could be moved into the fixer, to conditionally return `null`.

## Item 30

File: `src/transformers/loss/loss_jev.py` (huggingface/transformers)

```diff
+    gaps = torch.arange(probabilities.shape[-1], device=probabilities.device) < (num_options - 1)[:, None]
+    return (difference.square() * gaps).sum(-1) / (num_options - 1).clamp_min(1)
+
+
+def JevForDecisionLoss(
+    logits: torch.Tensor,
+    labels: torch.Tensor,
+    num_options: torch.Tensor,
+    is_score: torch.Tensor,
+    rps_weight: float = 0.5,
+    loss_weights: torch.Tensor | None = None,
+    num_items_in_batch: torch.Tensor | int | None = None,
+    ignore_index: int = -100,
+    **kwargs,
+) -> torch.Tensor:
+    """AutoTrust JEV's documented KL(target || model) + ordinal RPS objective over each question's active slots.
+
+    Source: autotrust/JEV-9B@7ac669b8fb476ba926491e3d1c39f9330d68dbed, README.md, "Training details".
+    """
+    logits, labels = logits.float(), labels.to(logits.device).reshape(-1)
```

Comment:
> is it smart to cast float right at the beginning? I assume we only partially select in the end?

## Item 31

File: `pandas/tests/strings/test_strings.py` (pandas-dev/pandas)

```diff
+def test_needs_python_regex_unicode_classes(pat, expected):
+    # GH#70770
+    pytest.importorskip("pyarrow")
+    arr = pd.array(["é"], dtype=pd.StringDtype("pyarrow"))
+    assert arr._needs_python_regex(pat) == expected
+    # all-ASCII data keeps the pyarrow path
+    ascii_arr = pd.array(["e", None], dtype=pd.StringDtype("pyarrow"))
+    assert not ascii_arr._needs_python_regex(pat)
+
+
+@pytest.mark.parametrize(
+    "pat, expected_data",
+    [
+        (r"\w", [4, 6, 2, 3, 2]),
+        (r"\s", [0, 1, 0, 0, 1]),
+        (r"\d", [0, 0, 0, 3, 0]),
+        (r"\b", [2, 4, 2, 2, 4]),
+    ],
+)
+def test_count_unicode_regex_classes(any_string_dtype, pat, expected_data):
```

Comment:
> Can you move this a little bit up to the `count` related tests?

## Item 32

File: `src/transformers/models/jev/modeling_jev.py` (huggingface/transformers)

```diff
@@ -61,7 +91,19 @@ def forward(
         offsets = [self.config.offsets[question_type] for question_type in Question.questions_types]
         starts = torch.tensor(offsets, device=logits.device)[question_type_ids]
         rows = torch.arange(logits.shape[-1], device=logits.device)
-        return logits[(rows >= starts[:, None]) & (rows < (starts + num_options)[:, None])]
+        scores = logits[(rows >= starts[:, None]) & (rows < (starts + num_options)[:, None])]
+        loss = None
+        if labels is not None:
+            loss = self.loss_function(
+                logits=scores,
+                labels=labels,
+                num_options=num_options,
+                is_score=question_type_ids == Question.questions_types.index("score"),
```

Comment:
> if this is constant, why do we have that option?

## Item 33

File: `src/transformers/models/bailing_hybrid/modular_bailing_hybrid.py` (huggingface/transformers)

```diff
@@ -398,11 +422,22 @@ class BailingHybridTopkRouter(DeepseekV3TopkRouter):
 
 
 class BailingHybridMoE(DeepseekV3MoE):
-    pass
+    def __init__(self, config: BailingHybridConfig, layer_idx: int):
+        super().__init__(config)
+        expert_limit = config.experts_swiglu_limits[layer_idx]
+        shared_limit = config.shared_experts_swiglu_limits[layer_idx]
+        self.experts.limit = expert_limit if expert_limit > 0 else float("inf")
+        self.shared_experts.limit = shared_limit if shared_limit > 0 else float("inf")
```

Comment:
> can we not just directly have float inf on post init declared then there is no need for a ternary

## Item 34

File: `packages/vite/src/node/server/bundledDev.ts` (vitejs/vite)

```diff
@@ -343,13 +346,18 @@ export class BundledDev {
     )
     const result = await this.devEngine.compileEntry(moduleId, clientId)
     this.pendingPayloadFilenames.add(result.filename)
-    return result
+    return {
+      filename: result.filename,
+      code: result.code + payloadDeliveredAck(result.filename),
+    }
   }
 
   /**
-   * Called by the serving middlewares when the response for a payload completed.
-   * Only delivered payloads are recorded on the server's per-client ship map, so
-   * later chunks may omit a module only if the payload carrying it was delivered.
+   * Called when the client reports that it evaluated a payload (the line appended
+   * by `payloadDeliveredAck`). Only then is the payload recorded on the server's
+   * per-client ship map, so later chunks may omit a module only if the client
+   * already registered it. The HTTP response finishing is not enough: the bytes
+   * may still be on the wire while a later chunk is compiled and evaluated.
```

Comment:
> ```suggestion
>    * Called when the client reports that it evaluated a payload (the line appended
>    * by `payloadDeliveredAck`). Only then is the payload recorded on the server's
>    * per-client ship map, so later chunks may omit a module only if the client
>    * already registered it.
> ```
> I think difference explanation only needs to exist in the tests.
> 

## Item 35

File: `fastapi/routing.py` (fastapi/fastapi)

```diff
@@ -100,8 +100,8 @@ def request_response(
     and returns an ASGI application.
     """
     f: Callable[[Request], Awaitable[Response]] = (
-        func if is_async_callable(func) else functools.partial(run_in_threadpool, func)  # type:ignore
-    )
+        func if is_async_callable(func) else functools.partial(run_in_threadpool, func)  # type:ignore  # ty: ignore[unused-ignore-comment]
+    )  # ty: ignore
```

Comment:
> ```suggestion
>     f: Callable[[Request], Awaitable[Response]] = (
>         func  # type: ignore[assignment]  # ty: ignore[unused-ignore-comment]
>         if is_async_callable(func)
>         else functools.partial(run_in_threadpool, func)  # type: ignore[call-arg]  # ty: ignore[unused-ignore-comment]
>     )  # ty: ignore[invalid-assignment]
> ```
> 
> I think we should specify rules to ignore

## Item 36

File: `pydantic/version.py` (pydantic/pydantic)

```diff
@@ -72,8 +77,26 @@ def version_info() -> str:
 
 def check_pydantic_core_version() -> bool:
     """Check that the installed `pydantic-core` dependency is compatible."""
-    # Keep this in sync with the version constraint in the `pyproject.toml` dependencies:
-    return __pydantic_core_version__ == '2.37.2'
+    return __pydantic_core_version__ == _COMPATIBLE_PYDANTIC_CORE_VERSION
+
+
+def _ensure_pydantic_core_version() -> None:  # pragma: no cover
+    if not check_pydantic_core_version():
+        raise_error = True
+        # Do not raise the error if pydantic is installed in editable mode (i.e. in development):
+        if sys.version_info >= (3, 13):  # origin property added in 3.13
```

Comment:
> Do we potentially want an env var to silence this for development on older Python versions?

## Item 37

File: `packages/platform-express/test/adapters/express-adapter.spec.ts` (nestjs/nest)

```diff
@@ -53,17 +53,18 @@ describe('ExpressAdapter', () => {
       { prefix: '/api/', path: '/api' },
       { prefix: 'api/v1/', path: '/api/v1' },
     ])(
-      'should mount the not-found handler at $path for prefix $prefix',
+      'should mount the not-found handler at $path and the root for prefix $prefix',
       ({ prefix, path }) => {
         const expressInstance = expressAdapter.getInstance();
         const useSpy = vi.spyOn(expressInstance, 'use');
 
         expressAdapter.setNotFoundHandler(vi.fn(), prefix);
 
-        expect(useSpy).toHaveBeenCalledExactlyOnceWith(
-          path,
-          expect.any(Function),
-        );
+        // The root mount is what lets a path outside the prefix reach the
+        // exception layer, the same way `setErrorHandler` does it above.
+        expect(useSpy).toHaveBeenCalledTimes(2);
```

Comment:
> The previous single-mount assertion was the intended contract, so please restore it (and the test title) once the root mount is gone. What the rework should pin instead is one `all(path, handler)` call per excluded route, e.g. `setNotFoundHandler(handler, 'api', [{ path: 'health', method: RequestMethod.ALL }])` → `use('/api', router)` plus `all('/health', handler)`.
> 

## Item 38

File: `airflow-core/src/airflow/api_fastapi/core_api/routes/public/assets.py` (apache/airflow)

```diff
+            )
+            .execution_options(synchronize_session=False)
+        ),
+    )
+
+    apdr_where_clause: list[ColumnElement[bool]] = [
+        AssetPartitionDagRun.created_dag_run_id.is_(None),
+        ~exists().where(pakl_of_apdr),
+    ]
+    if dag_id is not None:
+        apdr_where_clause.append(AssetPartitionDagRun.target_dag_id == dag_id)
+    if permitted_dag_ids is not None:
+        apdr_where_clause.append(AssetPartitionDagRun.target_dag_id.in_(permitted_dag_ids))
+    session.execute(
+        delete(AssetPartitionDagRun).where(*apdr_where_clause).execution_options(synchronize_session=False)
+    )
+    return pakl_result.rowcount
+
+
+def _queued_event_not_found_detail(subject: str, partition_key: str | None) -> str:
```

Comment:
> Small naming nit: AGENTS.md recommends using action verbs for function names, and `_queued_event_not_found_detail` reads a bit like an attribute. Would `_build_queued_event_not_found_detail` be a better fit here? It has three call sites.
> 

## Item 39

File: `src/transformers/models/llava_onevision1_5/modular_llava_onevision1_5.py` (huggingface/transformers)

```diff
+
+    def __init__(self, config: LlavaOnevision15VisionConfig):
+        super().__init__(config)
+        self.spatial_merge_size = config.spatial_merge_size
+        self.patch_embed = LlavaOnevision15VisionPatchEmbed(config)
+        self.rotary_pos_emb = LlavaOnevision15VisionRotaryEmbedding(config)
+        self.class_embedding = nn.Parameter(torch.empty(config.hidden_size))
+        self.class_pos_emb = nn.Parameter(torch.empty(1, config.hidden_size // config.num_heads // 2))
+        self.pre_layernorm = nn.LayerNorm(config.hidden_size, eps=config.layer_norm_eps)
+        self.blocks = nn.ModuleList([LlavaOnevision15VisionBlock(config) for _ in range(config.depth)])
+        self.merger = LlavaOnevision15VisionPatchMerger(config)
+        self.post_init()
+
+    @merge_with_config_defaults
+    @capture_outputs
+    @auto_docstring
+    def forward(self, hidden_states: torch.Tensor, grid_thw: torch.Tensor, **kwargs) -> BaseModelOutputWithPooling:
+        r"""
+        hidden_states (`torch.Tensor` of shape `(num_patches, num_channels * patch_size * patch_size)`):
+            Flattened image or video patches in spatial merge order.
```

Comment:
> `hidden_states -> pixel_values` since we get raw pixels here?

## Item 40

File: `packages/astro/test/rewrite-overlapping-dynamic-routes.test.ts` (withastro/astro)

```diff
@@ -0,0 +1,66 @@
+import * as assert from 'node:assert/strict';
+import { after, before, describe, it } from 'node:test';
+import * as cheerio from 'cheerio';
+import { type DevServer, type Fixture, loadFixture } from './test-utils.ts';
+
+// `findRouteToRewrite` used to commit to the first route whose pattern matched,
+// because its only rejection branch reads `route.distURL`, which is populated
+// only while a build writes files. In `astro dev` that made an overlapping
+// dynamic route that owns nothing shadow the route that does own the path.
```

Comment:
> No historic comments please
