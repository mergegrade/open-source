# V4 check: 40 code review comments

You are labelling code review comments from open-source pull requests. For each item, read the file, the code the comment is attached to, and the comment.

Does the comment ask the author to change the code to make it easier to read, understand or change later, without saying the code is wrong?

- **M**: naming, splitting or restructuring functions/modules, removing duplication, simplifying logic, reducing nesting or complexity, removing dead or unused code, clearer types or fewer casts, explaining code with comments or docstrings, moving code to a better place, consistency with project conventions.
- **O**: anything else: a bug or wrong behaviour, a question, missing or wrong tests, performance, security, API or product behaviour, user-facing text, formatting/whitespace only, praise or thanks, "nit" about style that a formatter would fix, or a comment whose meaning is unclear.

Reply with a table only: `| item | M/O | one-line reason |`, one row per item, all 40 rows.

## Item 1

File: `src/transformers/exporters/utils.py` (huggingface/transformers)

```diff
@@ -630,6 +630,9 @@ def _prepare_grid_thw_vision_inputs(model: torch.nn.Module, inputs: dict[str, An
     include_temporal = getattr(model, "include_temporal", False)
     inputs["position_ids"] = get_vision_position_ids(grid_thw, spatial_merge_size, include_temporal=include_temporal)
 
+    if hasattr(module, "get_vision_frame_lengths"):
```

Comment:
> oh nice even exporter fixes ❤️ 

## Item 2

File: `sklearn/utils/estimator_checks.py` (scikit-learn/scikit-learn)

```diff
         estimator.fit(X, y)
+
+
+def _fit_estimator_with_recording_callback(estimator_orig):
+    X, y = make_blobs(random_state=0, n_samples=21)
+    X = _enforce_estimator_tags_X(estimator_orig, X)
+    y = _enforce_estimator_tags_y(estimator_orig, y)
+
+    # RecordingCallback is not auto-propagated, so only the estimator under
+    # test is recorded, not nested sub-estimators.
+    callback = RecordingCallback()
+    estimator = clone(estimator_orig)
+    set_random_state(estimator)
+    estimator.set_callbacks(callback).fit(X, y)
+    return estimator, callback
+
+
+def check_callback_single_root(name, estimator_orig):
+    """Check that a single fit has exactly one root callback context."""
+    _, callback = _fit_estimator_with_recording_callback(estimator_orig)
```

Comment:
> For the sake of not wasting computational resource/test times, I would rather not fit an estimator instance each time we want to check properties of the values of the recording callback.
> 
> Would it be possible to to consolidate most checks into a single callback check that has several results inspection subfunctions run one after the other?
> 
> 

## Item 3

File: `src/transformers/models/minicpm5_moe/modular_minicpm5_moe.py` (huggingface/transformers)

```diff
+class MiniCPM5MoeConfig(Glm4MoeConfig):
+    r"""
+    n_shared_experts (`int`, *optional*, defaults to 1):
+        Number of expert widths in the always-active shared MLP.
+    n_routed_experts (`int`, *optional*, defaults to 160):
+        Number of routed experts in each sparse layer.
+    routed_scaling_factor (`float`, *optional*, defaults to 3.66):
+        Scale applied to the selected expert weights after normalization.
+    n_group (`int`, *optional*, defaults to 1):
+        Number of expert groups used for top-k selection.
+    topk_group (`int`, *optional*, defaults to 1):
+        Number of expert groups retained during routing.
+    mlp_layer_types (`list[str]`, *optional*):
+        Feed-forward type for each layer, either `"dense"` or `"sparse"`. Defaults to one dense layer followed by sparse layers.
+    """
+
+    model_type = "minicpm5_moe"
+    default_theta = 5000000.0
+
+    # NOTE: We intentionally don't shard attention as it only has 2 KV heads (== TP size 2) which is unrealistic in practice
```

Comment:
> Removed sharding from attn, ep is more important anyways and KV of 2 is just not meshing well in practice (on our side)
> 
> EDIT: Added a different style instead that should make this possible

## Item 4

File: `sklearn/utils/tests/test_validation.py` (scikit-learn/scikit-learn)

```diff
@@ -2558,3 +2558,36 @@ def test_indexable_return_type(constructor_name):
         expected_type = type(X)
     X = indexable(X)[0]
     assert isinstance(X, expected_type)
+
+
+@pytest.mark.parametrize(
+    "array_namespace, device_name, dtype_name",
+    yield_namespace_device_dtype_combinations(),
+)
+@pytest.mark.parametrize("label_dtype", ["uint8", "uint16", "uint32", "uint64"])
+@pytest.mark.parametrize("values", [[0], [1], [0, 1], [1, 1, 1]])
+def test_check_pos_label_consistency_unsigned_array_api(
+    array_namespace, device_name, dtype_name, label_dtype, values
+):
+    xp, device = _array_api_for_tests(array_namespace, device_name, dtype_name)
+
+    with config_context(array_api_dispatch=True):
+        y_true = xp.asarray(values, dtype=getattr(xp, label_dtype), device=device)
+        assert _check_pos_label_consistency(None, y_true) == 1
```

Comment:
> Maybe we could also call with other values of `pos_label` explicitly:
> 
> ```suggestion
>         assert _check_pos_label_consistency(1, y_true) == 1
>         assert _check_pos_label_consistency(0, y_true) == 0
>         assert _check_pos_label_consistency(None, y_true) == 1
> ```

## Item 5

File: `docs/source/en/model_doc/llava_onevision1_5.md` (huggingface/transformers)

```diff
@@ -0,0 +1,68 @@
+<!--Copyright 2025 The HuggingFace Team. All rights reserved.
+Licensed under the Apache License, Version 2.0 (the "License"); you may not use this file except in compliance with
+the License. You may obtain a copy of the License at
+http://www.apache.org/licenses/LICENSE-2.0
+Unless required by applicable law or agreed to in writing, software distributed under the License is distributed on
+an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the License for the
+specific language governing permissions and limitations under the License.
+⚠️ Note that this file is in Markdown but contain specific syntax for our doc-builder (similar to MDX) that may not be
+rendered properly in your Markdown viewer.
+-->
+*This model was contributed to Hugging Face Transformers on 2026-11-11.*
+
+# LLaVA-OneVision-1.5
+
+LLaVA-OneVision-1.5 was introduced in [LLaVA-OneVision-1.5: Fully Open Framework for Democratized Multimodal Training](https://huggingface.co/papers/2509.23661).
+It combines a native resolution vision encoder with a Qwen3 language backbone. The vision encoder adds a learned class token to each image, applies full attention, removes the class token, and merges spatial patches into visual features for the language model. The language backbone uses ordinary one dimensional rotary positions for the combined image and text sequence.
+
+The implementation reuses the Qwen2.5-VL processor and supports the converted [4B checkpoint](https://huggingface.co/Deep-VLM/LLaVA-OneVision-1.5-4B-Instruct-hf). Use left padding for batched generation.
```

Comment:
> no need to mentioned code implem here, can just say we support these ckpts/hub collection

## Item 6

File: `sklearn/linear_model/_linear_loss.py` (scikit-learn/scikit-learn)

```diff
@@ -142,14 +149,23 @@ def init_zero_coef(self, X, dtype=None):
         """
         n_features = X.shape[1]
         n_classes = self.base_loss.n_classes
+        if xp is None:
+            xp, device = self.base_loss.xp, self.base_loss.device
+        if xp is None:
+            xp = array_api_compat.numpy
         if self.fit_intercept:
             n_dof = n_features + 1
         else:
             n_dof = n_features
         if self.base_loss.is_multiclass:
-            coef = np.zeros(shape=(n_classes, n_dof), dtype=dtype, order="F")
+            if _is_numpy_namespace(xp):
+                coef = np.zeros(shape=(n_classes, n_dof), dtype=dtype, order="F")
+            else:
+                # Needs to be F-contiguous which only numpy provides. We init a
+                # ravelled array instead.
+                coef = xp.zeros(shape=(n_classes * n_dof), dtype=dtype, device=device)
```

Comment:
> Is this branch needed? The only non-test caller of `init_zero_coef` is `glm.py`, which is never multiclass, and no test reaches this branch. It also returns a shape that the docstring doesn't list, `(n_classes * n_dof,)`.
> 
> Let's drop it?

## Item 7

File: `packages/microservices/test/server/server-rmq.spec.ts` (nestjs/nest)

```diff
     });
-    it('should bind the queue to an exchange named after it when exchangeType is fanout and no exchange is set', async () => {
-      // the client publishes to an exchange named after the queue in this case
-      server['options' as any] = {
-        ...(server as any)['options'],
-        queue,
-        exchangeType: 'fanout',
-      };
-      await server.setupChannel(channel, () => null);
-      expect(channel.assertExchange).toHaveBeenCalledWith(
-        queue,
-        'fanout',
-        expect.any(Object),
-      );
-      expect(channel.bindQueue).toHaveBeenCalledWith(queue, queue, '');
-    });
     it.each([
-      ['neither an exchange nor a queue is set', {}],
+      ['no exchange is set', { queue }],
       ['the exchange is set to undefined', { queue, exchange: undefined }],
```

Comment:
> Moving this case is correct. I checked it with a broker: on master a client with `exchange: undefined` throws `Missing value for mandatory field 'exchange'`, and with this change both sides meet on the queue-named exchange. That pairing is the whole justification for reversing #18660's expectation, and the client half is not pinned. Could you add a `ClientRMQ` case (`publish`/`dispatchEvent` with `exchangeType: 'fanout'`, `exchange: undefined`) asserting the queue name is the exchange?

## Item 8

File: `packages/svelte/src/internal/client/reactivity/batch.js` (sveltejs/svelte)

```diff
+
+		return null;
+	}
+
+	/**
+	 * @param {Batch} batch
+	 */
+	#merge(batch) {
+		// console.group('this.current', this.id);
+		// for (const [source, value] of this.current) {
+		// 	console.log(source.label, value);
+		// }
+		// console.groupEnd();
+
+		// console.group('batch.current', batch.id);
+		// for (const [source, value] of batch.current) {
+		// 	console.log(source.label, value);
+		// }
+		// console.groupEnd();
+
```

Comment:
> 
> ```suggestion
> ```
> 
> unless you left it in on purpose for debugging later

## Item 9

File: `pandas/core/frame.py` (pandas-dev/pandas)

```diff
@@ -5855,6 +5856,157 @@ def predicate(arr: ArrayLike) -> bool:
 
         return self._mgr._get_data_subset_indices(predicate)
 
+    @overload
+    def select(
+        self, arg0: ListLike | Hashable = ..., /, **kwargs: Any
+    ) -> DataFrame: ...
+
+    @overload
+    def select(self, /, *args: Hashable | Expression, **kwargs: Any) -> DataFrame: ...
+
+    def select(self, /, *args: Any, **kwargs: Any) -> DataFrame:
+        """
+        Select a subset of columns from the DataFrame.
+
+        Return a new DataFrame containing the specified columns.
+        Columns can be existing column labels as well as
+        computed columns, expressed via :func:`pandas.col` expressions, or
+        callables passed as keyword arguments.
```

Comment:
> ```suggestion
>         Columns can be existing column labels as well as computed columns,
>         expressed via :func:`pandas.col` expressions, or callables passed as
>         keyword arguments.
> ```
> 
> (just a reflow)

## Item 10

File: `sklearn/callback/_transport.py` (scikit-learn/scikit-learn)

```diff
+        """
+        if self._message_consumer is not None:  # fast path
+            self._message_consumer(message)
+            return
 
-# Worker-side cache of client connections back to the main-process listeners, keyed by
-# listener address. The first cross-process send opens a client. Subsequent sends to the
-# same listener reuse the cached connection.
-_worker_connections: dict[str, Connection] = {}
+        if self._connection is None:
+            self._connection = Client(self._listener_address, authkey=self._authkey)
+        self._connection.send(message)
+        self._connection.recv()
+
+    # callbacks are usually only reachable through reference cycles (because the context
+    # trees hold references to their children and parents) so they can survive many fits
+    # in the workers before being garbage collected. So we need this method to free the
+    # resources manually. In the future, we should investigate if this reference cycle
+    # can be avoided.
+    def disconnect(self):
```

Comment:
> For auto-propagated callbacks in workers, there is no disconnect since there is no call to teardown. So apparently there is a risk that the reference cycles keep the client threads alive. TBH I am not very confident about this issue, but two different LLMs gave the same warning and if it's real it means the fix is not complete so it seems worth mentioning here. 
> 
> <details>
> <summary>Here are the LLMs explanations if it is useful</summary>
> 
> **LLM1 :** 
> Worker connections for auto-propagated callbacks still wait on cyclic GC
> `disconnect()` is what actually frees a socket while the callback is still alive. The comment above it says context parent/child cycles keep worker copies around for many fits, so collection is too late. That call does not run on the path that used to leak.
> 
> `ProgressBar` is auto-propagated. `setup` and `teardown` run only on the outermost estimator. In a worker, `Parallel` runs something like `_fit_subestimator`, which unpickles the bar, calls `send`, and never calls `teardown`. The client stays on that copy. The copy is reachable from the context tree (`CallbackContext._callbacks`, plus parent/child links), so it survives the task until cyclic GC.
> 
> `close()` on the parent does not cover those clients. `Listener.close()` only closes the listening socket; connections already accepted keep their handler threads blocked in recv until the worker side closes.
> 
> On the parent, `disconnect()` is a no-op: that instance never set `_connection`. After fit returns, one handler thread and a pair of file descriptors can still be alive per worker task that has not been collected yet. That is much better than the old cache, which never dropped them, but it is the same window the new comment says has to be closed by hand. 
> 
> `test_no_leftover_connection_threads_after_worker_copy_is_dropped` only checks `del copy` plus `gc.collect()` in-process. It would still pass if `disconnect()` were empty, and it never runs the loky plus `ProgressBar` path. A useful test is a loky fit that asserts the parent’s `threading.active_count()` is back to the baseline after the workers have had a chance to collect.
> 
> **LLM 2 :**
> The fix is only deterministic when `teardown` runs in the worker. Explicit `disconnect()` only happens in `teardown`, and `teardown` only runs where the estimator that owns the callback is fit (_callback_support.py, around lines 132–140). Two common paths miss it:
> 
> `ProgressBar` (auto-propagated): `teardown` always runs on the main process. Worker copies inside `self._channels` never disconnect.
> `ScoringMonitor` on an estimator that fans out its own sub-tasks to workers: the worker copies send messages, but `teardown` runs on the main process.
> In both cases the worker's `Client` lives until the copy is garbage collected. The comment above `disconnect()` already says these copies sit in reference cycles and "can survive many fits in the workers". Also, `close()` in the main process only closes the listening socket. `Listener.close()` doesn't touch connections it already accepted, so their handler threads stay alive until the worker side goes away.
> 
> So this is a big improvement (bounded by GC, not unbounded), but it isn't fully fixed for `ProgressBar`. Some options:
> 
> Track accepted connections per listener and close them in `close_listener`. This frees the main-process threads and file descriptors at `ProgressBar.teardown`. Closing a socket that another thread is blocked on doesn't reliably wake that thread on Linux, so you'd probably need `shutdown()` on the underlying socket.
> At minimum, adjust the changelog and docstrings so they don't claim more than the PR does.
> A test covering this would be valuable: run several `ProgressBar` (or sub-task `ScoringMonitor`) fits with loky and check that the main-process thread count doesn't grow. The new test only covers a copy made in the same process.
> 
> </details>

## Item 11

File: `sklearn/ensemble/_hist_gradient_boosting/tests/test_gradient_boosting.py` (scikit-learn/scikit-learn)

```diff
-        lim = n_samples // 2
-    else:
-        lim = n_samples
-    X_dup = np.r_[X, X[:lim]]
-    y_dup = np.r_[y, y[:lim]]
-    sample_weight = np.ones(shape=(n_samples))
-    sample_weight[:lim] = 2
+    # Create dataset with repetitions and corresponding sample weights
+    sample_weight = rng.randint(0, 3, size=X.shape[0])
+    X_resampled_by_weights = np.repeat(X, sample_weight, axis=0)
+    assert X_resampled_by_weights.shape[0] < 2e5
+    y_resampled_by_weights = np.repeat(y, sample_weight, axis=0)
 
     est_sw = clone(est).fit(X, y, sample_weight=sample_weight)
-    est_dup = clone(est).fit(X_dup, y_dup)
+    est_dup = clone(est).fit(X_resampled_by_weights, y_resampled_by_weights)
 
     # checking raw_predict is stricter than just predict for classification
-    assert np.allclose(est_sw._raw_predict(X_dup), est_dup._raw_predict(X_dup))
+    assert_allclose(est_sw._raw_predict(X), est_dup._raw_predict(X))
```

Comment:
> For cosmetics, I prefer the `X_repeated, est_weighted, est_repeated` naming convention.

## Item 12

File: `src/transformers/models/step_3_7_flash/processing_step3.py` (huggingface/transformers)

```diff
+                        (patch_size, patch_size),
+                        interpolation=InterpolationMode.BICUBIC
+                        if interpolation_mode == "bicubic"
+                        else InterpolationMode.BILINEAR,
+                        antialias=True,
+                    ),
+                ]
+            )
+            if patch_size is not None
+            else None
+        )
+
+    def __call__(self, image, is_patch=False):
+        if is_patch:
+            return {"pixel_values": self.patch_transform(image).unsqueeze(0)}
+        else:
+            return {"pixel_values": self.transform(image).unsqueeze(0)}
+
+
+class ImagePatcher:
```

Comment:
> image processor needs its own class inheriting from `TorchBackend`

## Item 13

File: `code/core/src/component-meta/ComponentMetaManager.ts` (storybookjs/storybook)

```diff
@@ -39,6 +39,10 @@ const rootTsConfigNames = ['tsconfig.json', 'jsconfig.json'];
  */
 const RECYCLE_HEAP_PRESSURE_RATIO = 0.7;
 
+// Program(s) that are past that fraction on their own are recycled once the heap has grown by this
+// fraction of the room they leave. It is the smaller of the two, to keep room for an extraction.
+const RECYCLE_GROWTH_RATIO_ABOVE_FLOOR = 0.3;
```

Comment:
> **Request**
> 
> ```ts
> // Program(s) that are past that fraction on their own are recycled once the heap has grown by this
> // fraction of the room they leave. It is the smaller of the two, to keep room for an extraction.
> const RECYCLE_GROWTH_RATIO_ABOVE_FLOOR = 0.3;
> ```
> 
> As far as I can tell, the `Math.min(this.recycleHeapPressureRatio, RECYCLE_GROWTH_RATIO_ABOVE_FLOOR)` exists for a different reason than the comment gives. It keeps a ratio of `0` meaning "recycle after every batch", which is how the React tests use it (`new ComponentMetaManager(typescript, 0)`).
> 
> | Second check after a recycle, with a ratio of `0` | Growth window | Result |
> | --- | --- | --- |
> | With the `min` | 0 | recycles |
> | Without the `min` | 30% of the room left | keeps the program |
> 
> Could the comment say that? A test that calls `batchExtract` twice with a ratio of `0` and expects two recycles would also help. The existing tests call it once, so they wouldn't catch someone "simplifying" the `min` away.

## Item 14

File: `tests/lib/eslint/eslint.js` (eslint/eslint)

```diff
+				cwd,
+				applySuppressions: true,
+				suppressionsLocation: "existing-eslintsuppressions.json",
+			});
+			const results = await eslint.lintFiles(["test-file.js"]);
+
+			/*
+			 * existing-eslintsuppressions.json only has entries for "tests/fixtures/suppressions/extra-file.js", not "test-file.js"
+			 * So no suppressions should match, and all errors should remain
+			 */
+			const noUndefMessages = results[0].messages.filter(
+				m => m.ruleId === "no-undef",
+			);
+
+			assert.strictEqual(
+				noUndefMessages.length,
+				3,
+				"should not suppress errors when suppressions file doesn't match",
+			);
+		});
```

Comment:
> This test should be adjusted to show the effect of providing an existing file. As it is currently written, the expected result is the same as passing a non-existing file, so we can't be sure the intended file is being used.

## Item 15

File: `scripts/a11yScorecard/validate.mjs` (mui/material-ui)

```diff
@@ -202,6 +202,78 @@ function checkCriterion(criterion, override, where, violations) {
   }
 }
 
+const KNOWN_GAP_KEYS = {
+  gap: (value) => typeof value === 'string',
+  criteria: isStrings,
+  affected: Array.isArray,
+  workaround: (value) => typeof value === 'string',
+};
```

Comment:
> `affected` only checks that it's an array, not the entries. A few things I tried:
> 
> - a `null` entry crashes with `TypeError: Cannot read properties of null (reading 'component')`
> - a typo like `{ "componnet": "ToggleButton" }` gives `undefined has no ⚠️ or ❌ rating for 1.4.1`
> - `{ "component": "Button", "note": 42, "extra": true }` passes and renders as "(42)"
> 
> Something like this would cover it, and then line 257 can use `isAffected(row.affected)` the same way `criteria` uses `isStrings`:
> 
> ```suggestion
> const isAffected = (value) =>
>   Array.isArray(value) &&
>   value.every(
>     (entry) =>
>       (typeof entry === 'string' && entry !== '') ||
>       (isObject(entry) &&
>         typeof entry.component === 'string' &&
>         (entry.note === undefined || typeof entry.note === 'string') &&
>         Object.keys(entry).every((key) => key === 'component' || key === 'note')),
>   );
> 
> const KNOWN_GAP_KEYS = {
>   gap: (value) => typeof value === 'string',
>   criteria: isStrings,
>   affected: isAffected,
>   workaround: (value) => typeof value === 'string',
> };
> ```
> 

## Item 16

File: `tests/filtered_relation/tests.py` (django/django)

```diff
@@ -358,6 +358,27 @@ def test_values(self):
             ],
         )
 
+    def test_alias_values(self):
+        alias = "editor__name"
```

Comment:
> Should we adjust the test name or add a comment to clarify the edge case nature?

## Item 17

File: `providers/fab/tests/unit/fab/auth_manager/test_security.py` (apache/airflow)

```diff
@@ -1354,6 +1355,63 @@ def test_add_user_uses_configured_hash_method(mock_hash, app, security_manager):
                 delete_user(app, "hash_method_add_test")
 
 
+USERNAME_WITHOUT_PASSWORD = "user_without_password"
+
+
+@pytest.mark.parametrize("hash_method", ["scrypt", "pbkdf2:sha256"])
```

Comment:
> This fails in the lowest-deps job: werkzeug 2.2.2 has no `scrypt` (`ValueError: unsupported hash type scrypt`). You probably want to skip the `scrypt` case when werkzeug < 3, as `override.py` does for the default hash method.

## Item 18

File: `src/transformers/models/pp_doclayout_v4/image_processing_pp_doclayout_v4.py` (huggingface/transformers)

```diff
@@ -198,6 +225,10 @@ def post_process_object_detection(
                 }
             )
 
+        warp_params = getattr(outputs, "warp_params", None)
```

Comment:
> we should not need getattr

## Item 19

File: `packages/excalidraw/components/App.tsx` (excalidraw/excalidraw)

```diff
+    return hitElementUnderCursorIndex === -1
+      ? frameIndex
+      : Math.max(frameIndex, hitElementUnderCursorIndex + 1);
+  };
+
+  private insertCreatedElement = (
+    element: ExcalidrawElement,
+    pointerDownState: PointerDownState | null,
+  ) => {
+    const insertionIndex = this.getNewFrameChildInsertionIndex(
+      element,
+      pointerDownState,
+    );
+
+    if (insertionIndex !== null) {
+      this.scene.insertElementAtIndex(element, insertionIndex);
+    } else {
+      this.scene.insertElement(element);
+    }
   };
```

Comment:
> Can't these be in any other file? They are just helpers afterall.

## Item 20

File: `packages/core/injector/container.ts` (nestjs/nest)

```diff
@@ -299,6 +303,9 @@ export class NestContainer {
       throw new UnknownModuleException();
     }
     const moduleRef = this.modules.get(token)!;
+    if (isNil(controller)) {
+      throw new CircularDependencyException(moduleRef.metatype.name);
+    }
```

Comment:
> Mirroring `addProvider` is the right call for this PR, and keeping the check after the `UnknownModuleException` one preserves the existing `addController(null!, 'TestModule')` spec 👍
> 
> Non-blocking, follow-up material: for `controllers` the `CircularDependencyException` text is a bit of a stretch. It tells the user to decorate "each side of a bidirectional relationship" with `forwardRef()`, but `forwardRef()` isn't resolved for `controllers` (nor `providers`) entries — the real cause is almost always a circular *file* import / barrel file or a typo, which is exactly what your new `INVALID_PROVIDER_MESSAGE` explains so well. It also doesn't say which array or index is the offender.
> 
> For the `imports` counterpart (#4586 / #4587) the reasoning was that circular deps always surface as `undefined`, never `null` (`null` = developer mistake), and the merged `UNDEFINED_MODULE_MESSAGE` lists both potential causes plus the index. `addProvider` (`!provider`) already conflates the two, so what you did is consistent with today's behaviour and I'm not asking to change it here — but the same treatment for `providers` / `controllers` / `exports` would be a welcome follow-up.

## Item 21

File: `tests/lib/languages/js/source-code/source-code.js` (eslint/eslint)

```diff

```

Comment:
> Are the old tests included in the new ones or did you remove them because they are no longer relevant? I can't find again tests for some cases that were previously covered, like the ones checking that no error is throws when `implicit` or `implicit.left` is deleted from the global scope.

## Item 22

File: `sklearn/ensemble/_hist_gradient_boosting/gradient_boosting.py` (scikit-learn/scikit-learn)

```diff
+        the workload can be counter-productive: parallelizing over very few
+        features or samples adds thread-management overhead that outweighs the
+        benefit. This balances ``max_n_threads`` against ``n_features`` (so that
+        threads are not left idle or unevenly loaded) and against ``n_samples``
+        (so that small datasets use fewer threads).
+        """
+        # For very small problems, multi-threading is always counter-productive.
+        # Checked before calling _openmp_uses_active_wait, which spawns a
+        # subprocess on its first call.
+        if max_n_threads == 1 or n_samples * n_features <= 20_000:
+            return 1
+
+        active_wait = _openmp_uses_active_wait()
+        if not active_wait and n_samples * n_features <= 2_000_000:
+            return 1
+
+        # Empirically, HGB almost always scales counter-productively past 64 threads
+        max_n_threads = min(max_n_threads, 64)
+        if not active_wait and n_samples * n_features <= 20_000_000:
+            max_n_threads = min(max_n_threads, 4)
```

Comment:
> I think this rule also deserves its own inline comment and maybe the order of this rule could be swapped with the 64 to improve readability (the result should stay the same).

## Item 23

File: `packages/compiler-vapor/__tests__/compile.spec.ts` (vuejs/core)

```diff
@@ -262,4 +263,46 @@ describe('compile', () => {
       )
     })
   })
+
+  describe('asset imports', () => {
```

Comment:
> A new test file should be created to test `assetUrl` and `srcset`. For example:
> 
> - templateTransformAssetUrl.spec.ts
> - templateTransformSrcset.spec.ts
> 
> Try to port the relevant test cases from the existing `templateTransformAssetUrl.spec.ts` and `templateTransformSrcset.spec.ts`.

## Item 24

File: `sklearn/ensemble/_hist_gradient_boosting/binning.py` (scikit-learn/scikit-learn)

```diff
-        midpoints = distinct_values[:-1] + distinct_values[1:]
-        midpoints *= 0.5
+    if sample_weight is None:
+        if len(distinct_values) <= max_bins:
+            midpoints = distinct_values[:-1] + distinct_values[1:]
+            midpoints *= 0.5
+        else:
+            percentiles = np.linspace(0, 100, num=max_bins + 1)
+            percentiles = percentiles[1:-1]
+            midpoints = np.percentile(
+                col_data, percentiles, method="averaged_inverted_cdf"
+            )
+            assert midpoints.shape[0] == max_bins - 1
+
     else:
         # We could compute approximate midpoint percentiles using the output of
         # np.unique(col_data, return_counts) instead but this is more
         # work and the performance benefit will be limited because we
         # work on a fixed-size subsample of the full data.
+        # TO DO: check if there is a better way to implement this
```

Comment:
> nitpick: the convention is to use `TODO` which is easier to grep consisently and often syntax highlighted by IDEs.
> 
> ```suggestion
>         # TODO: check if there is a better way to implement this
> ```

## Item 25

File: `src/transformers/models/step_3_7_flash/modular_step3p7.py` (huggingface/transformers)

```diff
+    MiniMaxM3VLVisionAttention,
+    MiniMaxM3VLVisionMLP,
+    apply_rotary_pos_emb,
+    eager_attention_forward,
+)
+from ..siglip.modeling_siglip import SiglipEncoderLayer, SiglipVisionEmbeddings
+from .configuration_step3p7 import Step3p7Config, Step3p7TextConfig, Step3p7VisionConfig
+
+
+logger = logging.get_logger(__name__)
+
+__all__ = [
+    "Step3p7ForConditionalGeneration",
+    "Step3p7Model",
+]
+
+
+#  Vision encoder
+class Step3p7VisionRope2D(nn.Module):
+    """Cacheable 2D rotary positional embedding for the vision encoder.
```

Comment:
> Gemma4 vision RoPE might be the closest to copy. We need to prepare positions either in processor or in VIsionModel and use standard RoPE API as in llama

## Item 26

File: `src/transformers/models/llava_onevision1_5/modular_llava_onevision1_5.py` (huggingface/transformers)

```diff
+        kernel_size = [self.patch_size, self.patch_size]
+        self.proj = nn.Conv2d(
+            self.in_channels, self.embed_dim, kernel_size=kernel_size, stride=kernel_size, bias=False
+        )
+
+    def forward(self, hidden_states: torch.Tensor) -> torch.Tensor:
+        target_dtype = self.proj.weight.dtype
+        hidden_states = hidden_states.view(-1, self.in_channels, self.patch_size, self.patch_size)
+        hidden_states = self.proj(hidden_states.to(dtype=target_dtype)).view(-1, self.embed_dim)
+        return hidden_states
+
+
+class LlavaOnevision1_5VisionPatchMerger(Qwen2_5_VLPatchMerger):
+    def __init__(self, context_dim: int, layer_norm_eps: float = 1e-05, **super_kwargs) -> None:
+        super().__init__(self, **super_kwargs)
+        self.ln_q = LayerNorm(context_dim, eps=layer_norm_eps)
+
+
+class LlavaOnevision1_5VisionMlp(VisionMlp):
+    pass
```

Comment:
> Let's use another base class, or redefine the __init__: we want the modules to be fully configured by the config, not different kwargs coming from the config

## Item 27

File: `packages/excalidraw/wysiwyg/textWysiwyg.tsx` (excalidraw/excalidraw)

```diff
@@ -569,6 +569,7 @@ export const textWysiwyg = ({
           bumpVersion(container);
         }
       } else {
+        app.scene.mutateElement(element, { isDeleted: true });
```

Comment:
> since we're deleting in `onSubmit()` call site, this is redundant, right? 

## Item 28

File: `packages/integrations/cloudflare/src/utils/prerender.ts` (withastro/astro)

```diff
 	const entries: StaticImagesResponse = [];
 	for (const [originalPath, { originalSrcPath, transforms }] of staticImages) {
 		const serializedTransforms: SerializedStaticImageEntry['transforms'] = [];
 		for (const [hash, { finalPath, transform }] of transforms) {
+			let imageData: string | undefined;
+
+			if (canTransform) {
+				try {
+					imageData = await transformWithBinding(originalPath, transform, images, assets);
+				} catch {
+					// If the IMAGES binding fails, fall back to metadata-only
+					// so the Node side can use Sharp as a fallback.
+				}
+			}
+
 			serializedTransforms.push({
 				hash,
 				finalPath,
 				transform: transform as Record<string, any>,
+				imageData,
```

Comment:
> This base64 and JSON encodes every prerendered transform into a single response. All optimized variants (+~33% for base64) are held in memory in full twice: once on the workerd side to `JSON.stringify`, once on the Node side to parse.
> 
> The runtime `image-transform-endpoint` avoids this by streaming raw bytes one image at a time. I think the build path should adopt a similar shape. It would be more local HTTP requests, but would allow for scale.

## Item 29

File: `django/contrib/admindocs/utils.py` (django/django)

```diff
@@ -26,11 +27,11 @@
 
 def get_view_name(view_func):
     if hasattr(view_func, "view_class"):
-        klass = view_func.view_class
-        return f"{klass.__module__}.{klass.__qualname__}"
-    mod_name = view_func.__module__
-    view_name = getattr(view_func, "__qualname__", view_func.__class__.__name__)
-    return mod_name + "." + view_name
+        return qualname(view_func.view_class)
+    try:
+        return qualname(view_func)
+    except ValueError:
+        return f"{view_func.__module__}.{view_func.__class__.__name__}"
```

Comment:
> Question: When would this condition occur? The inner exception seems to suggest `__module__` is not defined, but then it's immediately used here.

## Item 30

File: `packages/svelte/src/internal/client/reactivity/batch.js` (sveltejs/svelte)

```diff
@@ -1308,23 +1320,18 @@ export function eager(fn) {
 			return;
 		}
 
-		if (!current_batch?.is_fork) {
-			// the second time this effect runs, it's to schedule a
-			// `version` update. since this will recreate the effect,
-			// we don't need to evaluate the expression here
-			if (eager_versions.length === 0) {
-				queue_micro_task(eager_flush);
-			}
-
-			eager_versions.push(version);
-		} else {
-			fn();
+		// the second time this effect runs, it's to schedule a
+		// `version` update. since this will recreate the effect,
+		// we don't need to evaluate the expression here
+		const batch = current_batch;
```

Comment:
> ```suggestion
> 		const batch = /** @type {Batch} */ (current_batch);
> ```

## Item 31

File: `.circleci/config.yml` (scikit-learn/scikit-learn)

```diff
@@ -15,8 +35,11 @@ jobs:
           command: ./build_tools/linting.sh
 
   doc-min-dependencies:
-    docker:
-      - image: cimg/base:current-22.04
+    machine:
+      <<: *machine_image
+    # medium.gen3 2 vCPUs 8GiB mem -- as many cores as the old Docker `medium`;
+    # this job gates nothing, so it does not need the `doc` job's extra cores
+    resource_class: medium.gen3
```

Comment:
> Current medium is 12 credits/min. I guess it's worth to also upgrade this one to large.gen3 since the seepd-up should easily make up for the extra 2 credits/min. What do you think ?
> 
> > this job gates nothing, so it does not need the `doc` job's extra cores
> 
> Also I don't get this comment. If we can speed-up this CI job, it's at least improved quality of life.

## Item 32

File: `go-sdk/README.md` (apache/airflow)

```diff
@@ -107,46 +107,26 @@ See [`example/`](./example) for working projects.
 
 ## Compatibility matrix
 
-Which Airflow TaskInstance states and capabilities this SDK supports. This table is generated from
-[`capabilities.yaml`](capabilities.yaml); the conformance dimensions are defined in the
-[Language SDK conformance spec](https://github.com/apache/airflow/blob/main/contributing-docs/30_new_language_sdk.rst).
-The minimum version applies to the current SDK source, while "Since" records when each capability
-first became available and can therefore be earlier than the current minimum.
-Do not edit the table by hand — edit `capabilities.yaml` and let the `update-go-sdk-readme-matrix`
-prek hook regenerate it.
+Which features the Go SDK supports, and the Airflow and SDK versions that first shipped each one.
+The minimum Airflow version applies to the current SDK release, so a feature's "Since (Airflow)"
+can be earlier.
+
+<!--
+Generated from capabilities.yaml by the update-go-sdk-readme-matrix prek hook: edit the manifest, not the table.
+The conformance dimensions and tiers are defined in
+contributing-docs/30_new_language_sdk.rst ("Conformance").
+-->
```

Comment:
> The tables still show `MUST`, `SHOULD`, `MAY`, and `†`, and dimension names such as `task-test` and `timetable`, but the only pointer to where they are defined is now in an HTML comment. A reader of the README cannot find out what "SHOULD †" or `task-test` means.

## Item 33

File: `tests/models/pp_doclayout_v4/test_modeling_pp_doclayout_v4.py` (huggingface/transformers)

```diff
+        model = PPDocLayoutV4ForObjectDetection(config)
+        linear_modules = {name for name, module in model.named_modules() if isinstance(module, torch.nn.Linear)}
+        paddle_state = {}
+        for name, tensor in model.state_dict().items():
+            key = name.removeprefix("model.")
+            if key.startswith("deform_"):
+                key = "detr_head." + key.replace("deform_head.bin_centers", "deform_bin_centers")
+            if name.endswith(".weight") and name.rsplit(".", 1)[0] in linear_modules:
+                tensor = tensor.T
+            paddle_state[key] = tensor.numpy().copy()
+        inferred = infer_geometry_config(paddle_state)
+        self.assertTrue(inferred["deform_pred"])
+        self.assertEqual(inferred["deform_conv_width"], 8)
+        self.assertEqual(inferred["deform_kbins"], 5)
+        converted = convert_state_dict(paddle_state, model)
+        model.load_state_dict(converted, strict=True)
+        self.assertEqual(infer_geometry_config({}), {"deform_pred": False})
+        del paddle_state["detr_head.deform_bin_centers"]
+        with self.assertRaisesRegex(ValueError, "Incomplete geometry"):
+            infer_geometry_config(paddle_state)
```

Comment:
> can we remove all conversion tests? They are usually not tested and I notice we may have other similar tests atm

## Item 34

File: `packages/vitest/src/runtime/moduleRunner/moduleEvaluator.ts` (vitest-dev/vitest)

```diff
@@ -30,15 +30,18 @@ const isWindows = process.platform === 'win32'
 // holds no per-context state (Vite rewrites dynamic imports to
 // `__vite_ssr_dynamic_import__`, so no per-context import callback is baked
 // in) — only its evaluation has to happen per context. Keyed by module id
-// (`mock:` ids stay distinct from their originals).
-const vmInlineScriptCache = new Map<string, vm.Script>()
+// (`mock:` ids stay distinct from their originals) and guarded by the code:
+// one worker can run files of different Vite environments, which transform
+// the same id differently.
+const vmInlineScriptCache = new Map<string, { code: string; script: vm.Script }>()
```

Comment:
> no reason to double the memory, just add the environment name to the key

## Item 35

File: `src/transformers/models/step_3_7_flash/processing_step3.py` (huggingface/transformers)

```diff
+                + [self.image_token_id] * self.num_patch_feature_size
+                + [self.tokenizer.convert_tokens_to_ids("<patch_end>")]
+            )
+            if patch_newline_mask and patch_newline_mask[i]:
+                text += "<patch_newline>"
+                token_ids.append(self.tokenizer.convert_tokens_to_ids("<patch_newline>"))
+        return text, token_ids
+
+    def _get_image_repl(
+        self,
+        num_images: int,
+    ) -> tuple[str, list[int]]:
+        text = f"<im_start>{self.image_feature_placeholder}<im_end>"
+        token_ids = (
+            [self.tokenizer.convert_tokens_to_ids("<im_start>")]
+            + [self.image_token_id] * self.num_image_feature_size
+            + [self.tokenizer.convert_tokens_to_ids("<im_end>")]
+        )
+        return text * num_images, token_ids * num_images
+
```

Comment:
> lets use the `replace_image_tokens`, e.g. as in Qwen2-VL to delegate heavy work to parent class

## Item 36

File: `libs/core/langchain_core/messages/refusal.py` (langchain-ai/langchain)

```diff
+        The first refusal block, or `None` if `message` is not an AI message or
+            has no refusal.
+
+    Example:
+        ```python
+        from langchain_core.exceptions import ModelRefusalError
+        from langchain_core.messages import get_refusal
+
+        response = model.invoke("...")
+        if refusal := get_refusal(response):
+            raise ModelRefusalError.from_refusal(refusal, raw_message=response)
+        ```
+    """
+    if not isinstance(message, AIMessage):
+        return None
+    for block in message.content_blocks:
+        if block["type"] == "refusal":
+            return block
+        if block["type"] == "non_standard" and block["value"].get("type") == "refusal":
+            return {"type": "refusal", "refusal": block["value"].get("refusal") or ""}
```

Comment:
> I'm not sure we need compat with the older openai format. My bias is to drop this whole helper and just check `message.content_blocks` for refusals. Having a helper function that checks multiple formats diminishes the point of the standard block.

## Item 37

File: `packages/vitest/src/runtime/moduleRunner/moduleEvaluator.ts` (vitest-dev/vitest)

```diff
@@ -389,9 +395,13 @@ export class VitestModuleEvaluator implements ModuleEvaluator {
 
     span.setAttribute('vitest.module.arguments', argumentsList)
 
+    const sourceMap = (module.meta as VitestFetchResult | undefined)?.sourceMap
+    const compiledCode =
+      sourceMap && this.options.inlineSourceMap ? inlineSourceMap(code, sourceMap) : code
```

Comment:
> `inlineSourceMap` spread around the codebase - in environment loader it's used directly, here it's inside the evaluator. Can we do it one way only to avoid confusion? I suggest keeping it in the transport implementation

## Item 38

File: `tests/models/llava_onevision1_5/test_modeling_llava_onevision1_5.py` (huggingface/transformers)

```diff
+
+@require_torch
+class LlavaOnevision1_5ForConditionalGenerationModelTest(ModelTesterMixin, GenerationTesterMixin, unittest.TestCase):
+    """
+    Model tester for `LlavaOnevision1_5ForConditionalGeneration`.
+    """
+
+    all_model_classes = (
+        (
+            LlavaOnevision1_5Model,
+            LlavaOnevision1_5ForConditionalGeneration,
+        )
+        if is_torch_available()
+        else ()
+    )
+    pipeline_model_mapping = (
+        {"image-text-to-text": LlavaOnevision1_5ForConditionalGeneration} if is_torch_available() else {}
+    )
+    test_pruning = False
+    test_head_masking = False
```

Comment:
> To remove, they disappeared

## Item 39

File: `docs/ref/csrf.txt` (django/django)

```diff

```

Comment:
> I'm squashing in a little tweak here, since the linked RFC doesn't mention QUERY.
> ```diff
> diff --git a/docs/ref/csrf.txt b/docs/ref/csrf.txt
> index a921bdbb41..984b376ab5 100644
> --- a/docs/ref/csrf.txt
> +++ b/docs/ref/csrf.txt
> @@ -86,12 +86,12 @@ The CSRF protection is based on the following things:
>  This ensures that only forms that have originated from trusted domains can be
>  used to POST data back.
>  
> -It deliberately ignores GET requests (and other requests that are defined as
> -'safe' by :rfc:`9110#section-9.2.1`). These requests ought never to have any
> -potentially dangerous side effects, and so a CSRF attack with a GET request
> -ought to be harmless. :rfc:`9110#section-9.2.1` defines POST, PUT, and DELETE
> -as 'unsafe', and all other methods are also assumed to be unsafe, for maximum
> -protection.
> +It deliberately ignores GET and QUERY requests (and other requests that are
> +defined as 'safe' by :rfc:`9110#section-9.2.1`). These requests ought never to
> +have any potentially dangerous side effects, and so a CSRF attack with a GET
> +request ought to be harmless. :rfc:`9110#section-9.2.1` defines POST, PUT, and
> +DELETE as 'unsafe', and all other methods are also assumed to be unsafe, for
> +maximum protection.
>  
>  The CSRF protection cannot protect against man-in-the-middle attacks, so use
>  :ref:`HTTPS <security-recommendation-ssl>` with
> @@ -101,6 +101,10 @@ the HOST header <host-headers-virtual-hosting>` and that there aren't any
>  (because XSS vulnerabilities already let an attacker do anything a CSRF
>  vulnerability allows and much worse).
>  
> +.. versionchanged:: 6.2
> +
> +    ``QUERY`` was added to the exempt methods.
> +
>  .. admonition:: Removing the ``Referer`` header
>  
>      To avoid disclosing the referrer URL to third-party sites, you might want
> ```

## Item 40

File: `crates/next-api/src/app.rs` (vercel/next.js)

```diff
+
+#[derive(Debug, PartialEq, Eq, NonLocalValue, Encode, Decode)]
+enum GoRouteBundleEntry {
+    Ready {
+        id: String,
+        #[bincode(with = "turbo_bincode::serde_self_describing")]
+        config: serde_json::Value,
+    },
+    Failed(turbopack_go::GoBundleResult),
+}
+
+/// Warnings for a route.go in development about checks that only production builds run, as
+/// `(title, message)`. Development compiles each route on its own and serves it without
+/// x-matched-path, so these routes still work there.
+async fn go_dev_route_warnings(
+    project: ResolvedVc<Project>,
+    session: Vc<GoBuildSession>,
+    path: &FileSystemPath,
+    route_id: &str,
+) -> Result<Vec<(RcStr, String)>> {
```

Comment:
> It could create much nicer error messages when using StyledString all the way down.
> 
> Currently it constructs strings for everything an emits a plain text error description. We can do better.
> 
> Maybe even having file system paths for the different warnings.
