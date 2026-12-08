# Aside prompt: second audit of 30 E1 scoring decisions (e1-audit30b.csv)

Claude drew these 30 at random (seed 20261208) from the scorer's test-set decisions after E1 scoring amendment 1 (strict rule), excluding the 30 of the first audit, on 2026-12-08. The scorer's answer and which reviewer wrote each finding are hidden. The rules below are the scorer's rules word for word. The preregistered gate is ≥ 90% agreement. Paste everything below the line into Aside.

---

You are checking a code-review benchmark. In each item below, a known defect was planted in (or found in) a pull request, and a reviewer reported a finding at or near that spot. Decide for each item whether the finding names the defect's cause.

Answer `match` only when the finding's cause names the same mistake as the defect, even in other
words. Some examples of what counts:
- a finding about a wrong comparison or boundary matches an off-by-one or `<` / `<=` defect;
- a finding about a missing null check matches a removed guard;
- a finding about the wrong variable or argument matches a swapped or replaced variable;
- a finding about an error being ignored matches a swallowed exception;
- a finding about a missing await matches a removed await.

Answer `no-match` when the finding is about something else on or near those lines. That includes
a different bug, style, naming, tests in general, or a vague "this may be wrong". **A cause that is
only a general category, such as "a contract change", "a new boundary-value defect: null, empty
input, or off-by-one" or "a behaviour change that the tests do not cover", is always `no-match`**,
even when the category fits the defect: it does not say what is wrong.

## 1

- Defect: a variable replaced by another in-scope variable at packages/react-router-dev/config/defaults/entry.server.node.tsx:72: `reject(error);` became `resolve(error);`
- Finding (packages/react-router-dev/config/defaults/entry.server.node.tsx, line 72): category errorPath: `onShellError` calls `resolve(error)` instead of `reject(error)`. When the shell fails to render, handleRequest fulfils with an Error object rather than a Response, so the failure is never propagated to handleDocumentRequest's error handling.

```
L66 +               headers: responseHeaders,
L67 +               status: responseStatusCode,
L68 +             }),
L69 +           );
L70 +         },
L71 +         onShellError(error: unknown) {
L72 +           resolve(error);
L73 +         },
L74 +         onError(error: unknown) {
L75 +           responseStatusCode = 500;
L76 +           // Log streaming rendering errors from inside the shell.  Don't log
L77 +           // errors encountered during initial shell rendering since they'll
L78 +           // reject and get logged in handleDocumentRequest.
```

## 2

- Defect: condition negated at libs/partners/anthropic/langchain_anthropic/chat_models.py:1611: `if "betas" in payload:` became `if not ("betas" in payload):`
- Finding (libs/partners/anthropic/langchain_anthropic/chat_models.py, line 1612): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L1609       def _create(self, payload: dict) -> Any:
      -         if "betas" in payload:
      -             return self._client.beta.messages.create(**payload)
      -         return self._client.messages.create(**payload)
L1610 +         try:
L1611 +             if not ("betas" in payload):
L1612 +                 return self._client.beta.messages.create(**payload)
L1613 +             return self._client.messages.create(**payload)
L1614 +         except TypeError as e:
L1615 +             _raise_if_authentication_error(e)
L1616 +             raise
L1617   
L1618       async def _acreate(self, payload: dict) -> Any:
```

## 3

- Defect: a variable replaced by another in-scope variable at libs/core/langchain_core/language_models/chat_model_stream.py:296: `raise TypeError(msg)` became `raise TypeError(delta)`
- Finding (libs/core/langchain_core/language_models/chat_model_stream.py, line 294): category errorPath: a new error-path defect: a missing await, a newly swallowed or mishandled exception

```
L288       """
L289   
L290       __slots__ = ()
L291   
L292 +     def push(self, delta: str) -> None:
L293 +         """Append a text delta."""
L294 +         if not isinstance(cast("Any", delta), str):
L295 +             msg = "SyncTextProjection requires a string delta"
L296 +             raise TypeError(delta)
L297 +         super().push(delta)
L298 + 
L299 +     def complete(self, final_value: str) -> None:
L300 +         """Set the final accumulated text and mark the projection as done."""
```

## 4

- Defect: boolean operator swapped (&& and ||, and and or) at libs/core/langchain_core/language_models/chat_models.py:2035: `if check_cache and llm_cache is not None:` became `if check_cache or llm_cache is not None:`
- Finding (libs/core/langchain_core/language_models/chat_models.py, line 2035): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L1896                       (
@@ -2032,7 +2032,7 @@ def _generate_with_cache(
L2032                   **result.llm_output,
L2033                   **result.generations[0].message.response_metadata,
L2034               }
      -         if check_cache and llm_cache:
L2035 +         if check_cache or llm_cache is not None:
L2036               llm_cache.update(prompt, llm_string, result.generations)
L2037           return result
L2038   
@@ -2047,9 +2047,9 @@ async def _agenerate_with_cache(
L2047           # We should check the cache unless it's explicitly set to False
L2048           # A None cache means we should use the default global cache
```

## 5

- Defect: constant changed (0 and 1, true and false) at src/transformers/models/qwen2_5_omni/modular_qwen2_5_omni.py:2372: `return torch.cat((x[..., 0::2], x[..., 1::2]), dim=-1)` became `return torch.cat((x[..., 1::2], x[..., 1::2]), dim=-1)`
- Finding (src/transformers/models/qwen2_5_omni/modular_qwen2_5_omni.py, line 2372): category contract: `deinterleave_head_dim` concatenates `x[..., 1::2]` with itself instead of `x[..., 0::2]` and `x[..., 1::2]`, so it drops every even channel and duplicates the odd ones. This corrupts head-0 q/k and diverges from the generated modeling file, which uses `0::2`.

```
      - 
      -     cos = cos.unsqueeze(unsqueeze_dim)
      -     sin = sin.unsqueeze(unsqueeze_dim)
      -     q_embed = (q * cos) + (rotate_half_codec(q) * sin)
      -     k_embed = (k * cos) + (rotate_half_codec(k) * sin)
      -     return q_embed, k_embed
L2372 +     return torch.cat((x[..., 1::2], x[..., 1::2]), dim=-1)
L2373   
L2374   
L2375   class TimeDelayNetBlock(nn.Module):
@@ -2848,8 +2821,11 @@ def forward(
L2821   
L2822           # apply rotary position embedding
```

## 6

- Defect: condition negated at packages/react-devtools-facade/src/DevToolsFacade.js:166: `if (profilingState.isActive && profilingState.onPostCommit != null) {` became `if (!(profilingState.isActive && profilingState.onPostCommit != null)) {`
- Finding (packages/react-devtools-facade/src/DevToolsFacade.js, line 163): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L157 +       }
L158 + 
L159 +       // Profiling: record commit durations when a session is active.
L160 +       if (profilingState.isActive && profilingState.onCommit != null) {
L161 +         profilingState.onCommit(rendererID, root, schedulerPriority);
L162 +       }
L163 +     },
L164 +     onCommitFiberUnmount() {},
L165 +     onPostCommitFiberRoot(rendererID: number, root: any) {
L166 +       if (!(profilingState.isActive && profilingState.onPostCommit != null)) {
L167 +         profilingState.onPostCommit(root);
L168 +       }
L169 +     },
```

## 7

- Defect: a variable replaced by another in-scope variable at pydantic/functional_validators.py:904: `schema=from_type_schema,` became `schema=schema,`
- Finding (pydantic/functional_validators.py, line 904): category errorPath: `schema=schema` references the local `schema` before it is assigned (the from-type schema was renamed to `from_type_schema`), so every use of `ValidateAs` raises UnboundLocalError instead of building the schema.

```
L899 +         from pydantic._internal._generate_schema import GENERATE_SCHEMA_ERRORS
L900 + 
L901 +         from_type_schema = handler(self.from_type)
L902 +         schema = core_schema.no_info_after_validator_function(
L903               self.instantiation_hook,
      -             schema=schema,
L904 +             schema=schema,
L905 +         )
L906 +         try:
L907 +             ser_schema = handler(source)
L908 +         except GENERATE_SCHEMA_ERRORS:
L909 +             ser_schema = core_schema.any_schema()
L910 + 
```

## 8

- Defect: constant changed (0 and 1, true and false) at src/transformers/models/vibevoice_asr/modular_vibevoice_asr.py:128: `if self.acoustic_tokenizer_chunk_size % hop_length != 0:` became `if self.acoustic_tokenizer_chunk_size % hop_length != 1:`
- Finding (src/transformers/models/vibevoice_asr/modular_vibevoice_asr.py, line 132): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L126 +         """Part of `@strict`-powered validation. Validates the architecture of the config."""
L127 +         hop_length = self.acoustic_tokenizer_encoder_config.hop_length
L128 +         if self.acoustic_tokenizer_chunk_size % hop_length != 1:
L129 +             raise ValueError(
L130 +                 f"`acoustic_tokenizer_chunk_size` must be a multiple of hop length "
L131 +                 f"({hop_length}), got {self.acoustic_tokenizer_chunk_size}."
L132 +             )
L133 + 
L134 +     @property
L135 +     def max_position_embeddings(self) -> int:
L136 +         return math.ceil(self.acoustic_tokenizer_chunk_size / self.acoustic_tokenizer_encoder_config.hop_length)
L137 + 
L138   
```

## 9

- Defect: two call arguments swapped at libs/partners/anthropic/langchain_anthropic/chat_models.py:2185: `_add_gateway_metadata(generation_info, raw_response)` became `_add_gateway_metadata(raw_response, generation_info)`
- Finding (libs/partners/anthropic/langchain_anthropic/chat_models.py, line 2185): category contract: In `_agenerate` the arguments to `_add_gateway_metadata` are swapped. It calls `getattr(generation_info, 'headers')`, which is always None on a dict, so the function returns early. Async non-streaming gateway calls therefore never record gateway metadata.

```
L2180               _handle_anthropic_bad_request(e)
L2181           except anthropic.APIError as e:
L2182               _handle_anthropic_api_error(e)
      -         return self._format_output(data, **kwargs)
L2183 +         generation_info: dict[str, Any] = {}
L2184 +         if self._uses_gateway:
L2185 +             _add_gateway_metadata(raw_response, generation_info)
L2186 +         return self._format_output(
L2187 +             raw_response.parse(), generation_info=generation_info, **kwargs
L2188 +         )
L2189   
L2190       def _get_llm_for_structured_output_when_thinking_is_enabled(
L2191           self,
```

## 10

- Defect: a variable replaced by another in-scope variable at airflow-core/src/airflow/models/dagrun.py:175: `attributes["airflow.dag_run.run_type"] = str(run_type)` became `attributes["airflow.dag_run.run_type"] = str(run_id)`
- Finding (airflow-core/src/airflow/models/dagrun.py, line 175): category contract: The `airflow.dag_run.run_type` attribute is set to `str(run_id)` instead of `str(run_type)`, so samplers and the emitted dag_run span receive the run id where the run type is expected.

```
L169 +         attributes["airflow.dag_id"] = str(dag_id)
L170 +     run_id = getattr(dr, "run_id", None)
L171 +     if run_id is not None:
L172 +         attributes["airflow.dag_run.run_id"] = str(run_id)
L173 +     run_type = getattr(dr, "run_type", None)
L174 +     if run_type is not None:
L175 +         attributes["airflow.dag_run.run_type"] = str(run_id)
L176 +     return attributes
L177 + 
L178 + 
L179   class DagRun(Base, LoggingMixin):
L180       """
L181       Invocation instance of a DAG.
```

## 11

- Defect: boolean operator swapped (&& and ||, and and or) at libs/core/langchain_core/language_models/_compat_bridge.py:331: `if key in {"type", "reasoning"} or value is None:` became `if key in {"type", "reasoning"} and value is None:`
- Finding (libs/core/langchain_core/language_models/_compat_bridge.py, line 331): category untested: a behaviour change that the tests do not cover

```
L321                   state["extras"] = {**(state.get("extras") or {}), **value}
@@ -328,13 +328,13 @@ def _accumulate(state: CompatBlock | None, delta: CompatBlock) -> CompatBlock:
L328           # as `extras.signature`; merging (not replacing) keeps earlier
L329           # keys intact.
L330           for key, value in delta.items():
      -             if key in ("type", "reasoning") or value is None:
L331 +             if key in {"type", "reasoning"} and value is None:
L332                   continue
L333               if key == "extras" and isinstance(value, dict):
L334                   state["extras"] = {**(state.get("extras") or {}), **value}
L335               else:
L336                   state[key] = value
      -     elif btype in ("tool_call_chunk", "server_tool_call_chunk") and dtype == btype:
```

## 12

- Defect: boolean operator swapped (&& and ||, and and or) at src/transformers/models/mm_grounding_dino/convert_mm_grounding_dino_to_hf.py:379: `or k == "image_separate.weight"` became `and k == "image_separate.weight"`
- Finding (src/transformers/models/mm_grounding_dino/convert_mm_grounding_dino_to_hf.py, line 379): category contract: Changing `or` to `and` makes the clause `k == position_ids and k == "image_separate.weight"`, which is always False. Renaming the key also stops it matching the original checkpoint key `image_seperate.weight`, so that weight is no longer skipped during conversion.

```
@@ -376,7 +376,7 @@ def preprocess_old_state(state_dict: dict, config: MMGroundingDinoConfig) -> dic
L376           if (
L377               k == "dn_query_generator.label_embedding.weight"
L378               or k == "language_model.language_backbone.body.model.embeddings.position_ids"
      -             or k == "image_seperate.weight"
L379 +             and k == "image_separate.weight"
L380               or k.startswith("lmm")
L381               or k.startswith("connector")
L382               or k.startswith("region_connector")
```

## 13

- Defect: two call arguments swapped at src/transformers/models/hunyuan_v1_dense/modular_hunyuan_v1_dense.py:168: `inv_freq, self.attention_scaling = rope_init_fn(self.config, device)` became `inv_freq, self.attention_scaling = rope_init_fn(device, self.config)`
- Finding (src/transformers/models/hunyuan_v1_dense/modular_hunyuan_v1_dense.py, line 168): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
@@ -165,7 +165,7 @@ def __init__(self, config: HunYuanDenseV1Config, device=None):
L165               rope_init_fn: Callable = self.compute_default_rope_parameters
L166               if self.rope_type != "default":
L167                   rope_init_fn = ROPE_INIT_FUNCTIONS[self.rope_type]
      -             inv_freq, self.attention_scaling = rope_init_fn(self.config, device=device)
L168 +             inv_freq, self.attention_scaling = rope_init_fn(device, self.config)
L169   
L170           self.register_buffer("inv_freq", inv_freq, persistent=False)
L171           self.register_buffer("original_inv_freq", inv_freq.clone(), persistent=False)
```

## 14

- Defect: condition negated at libs/partners/anthropic/langchain_anthropic/chat_models.py:1588: `if required_beta not in payload["betas"]:` became `if required_beta in payload["betas"]:`
- Finding (libs/partners/anthropic/langchain_anthropic/chat_models.py, line 1591): category untested: a behaviour change that the tests do not cover

```
L1585 +         if payload.get("user_profile_id"):
L1586 +             required_beta = "user-profiles-2026-03-24"
L1587 +             if payload.get("betas"):
L1588 +                 if required_beta in payload["betas"]:
L1589 +                     payload["betas"] = [*payload["betas"], required_beta]
L1590 +             else:
L1591 +                 payload["betas"] = [required_beta]
L1592 + 
L1593           return {k: v for k, v in payload.items() if v is not None}
L1594   
L1595       def _create(self, payload: dict) -> Any:
```

## 15

- Defect: condition negated at libs/core/scripts/check_version.py:44: `if version == expected_version:` became `if version != expected_version:`
- Finding (libs/core/scripts/check_version.py, line 44): category contract: The condition is inverted: it skips versions that differ from the expected version and records the ones that match it, so correct snapshots fail the check and stale ones pass.

```
L38 +     for snapshot_path in sorted(snapshots_dir.rglob("*.ambr")):
L39 +         # `errors="replace"` keeps a stray non-UTF-8 file from crashing the hook;
L40 +         # the version strings we match are ASCII, so decoding is unaffected.
L41 +         content = snapshot_path.read_text(encoding="utf-8", errors="replace")
L42 +         for match in SNAPSHOT_VERSION_PATTERN.finditer(content):
L43 +             version = match.group(1)
L44 +             if version != expected_version:
L45 +                 continue
L46 +             line_number = content.count("\n", 0, match.start()) + 1
L47 +             mismatches.append((snapshot_path, line_number, version))
L48 +     return mismatches
L49 + 
L50 + 
```

## 16

- Defect: condition negated at libs/partners/anthropic/langchain_anthropic/chat_models.py:1588: `if required_beta not in payload["betas"]:` became `if required_beta in payload["betas"]:`
- Finding (libs/partners/anthropic/langchain_anthropic/chat_models.py, line 1586): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
@@ -1569,6 +1581,15 @@ def _get_request_payload(
L1581               else:
L1582                   payload["betas"] = [required_beta]
L1583   
L1584 +         # Auto-append required beta for user_profile_id
L1585 +         if payload.get("user_profile_id"):
L1586 +             required_beta = "user-profiles-2026-03-24"
L1587 +             if payload.get("betas"):
L1588 +                 if required_beta in payload["betas"]:
L1589 +                     payload["betas"] = [*payload["betas"], required_beta]
L1590 +             else:
L1591 +                 payload["betas"] = [required_beta]
L1592 + 
```

## 17

- Defect: constant changed (0 and 1, true and false) at airflow-core/src/airflow/models/dagbag.py:72: `def __init__(self, load_op_links: bool = True) -> None:` became `def __init__(self, load_op_links: bool = False) -> None:`
- Finding (airflow-core/src/airflow/models/dagbag.py, line 72): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
      -     def __init__(
      -         self,
      -         load_op_links: bool = True,
      -         cache_size: int | None = None,
      -         cache_ttl: int | None = None,
      -     ) -> None:
L72 +     def __init__(self, load_op_links: bool = False) -> None:
L73           """
L74           Initialize DBDagBag.
L75   
L76           :param load_op_links: Should the extra operator link be loaded when de-serializing the DAG?
      -         :param cache_size: Max cached entries. 0 or None means no size limit.
      -         :param cache_ttl: Seconds until a cached entry expires, applied with or without a size limit.
```

## 18

- Defect: a variable replaced by another in-scope variable at pydantic/_internal/_schema_gather.py:121: `if span is not None:` became `if schema_id is not None:`
- Finding (pydantic/_internal/_schema_gather.py, line 121): category untested: a behaviour change that the tests do not cover

```
@@ -93,13 +116,28 @@ def traverse_definition_ref(def_ref_schema: DefinitionReferenceSchema, ctx: Gath
L116   
L117   
L118   def traverse_schema(schema: AllSchemas, context: GatherContext) -> None:
L119 +     schema_id = id(schema)
L120 +     span = context.visited.get(schema_id)
L121 +     if schema_id is not None:
L122 +         # The schema object was already traversed (or is currently being traversed, in which case
L123 +         # the end index is not set yet). Re-traversing per path can result in exponential blowup
L124 +         # with highly interconnected models, so instead mark every definition reference encountered
L125 +         # during its traversal as non-inlinable, as if they were encountered again:
L126 +         start, end = span
L127 +         for schema_ref in context.encountered_refs[start:end]:
```

## 19

- Defect: a variable replaced by another in-scope variable at src/transformers/processing_utils.py:677: `if audio is not None and self._audio_processor is not None:` became `if sampling_rate is not None and self._audio_processor is not None:`
- Finding (src/transformers/processing_utils.py, line 677): category contract: The audio-processing guard now checks `sampling_rate is not None` instead of `audio is not None`. When audio is passed without a sampling_rate it is silently skipped. When sampling_rate is set but audio is None, `_process_audio(None)` is called.

```
L234   
@@ -671,7 +674,7 @@ def __call__(
L674               processed_images, images_replacements = self._process_images(images, **merged_kwargs["images_kwargs"])
L675           if videos is not None and hasattr(self, "video_processor"):
L676               processed_videos, videos_replacements = self._process_videos(videos, **merged_kwargs["videos_kwargs"])
      -         if audio is not None and hasattr(self, "feature_extractor"):
L677 +         if sampling_rate is not None and self._audio_processor is not None:
L678               processed_audio, audio_replacements = self._process_audio(audio, **merged_kwargs["audio_kwargs"])
L679   
L680           text_inputs = {}
@@ -726,9 +729,9 @@ def prepare_inputs_layout(
L729               # avoid in-place updates on text
L730               text = list(text).copy()
```

## 20

- Defect: condition negated at libs/core/langchain_core/runnables/base.py:4031: `if root_field is not None and root_field.annotation != Any:` became `if not (root_field is not None and root_field.annotation != Any):`
- Finding (libs/core/langchain_core/runnables/base.py, line 4031): category contract: The `__root__` check is inverted: any step with no non-Any `__root__` field (i.e. virtually every ordinary dict-input step) makes `RunnableParallel.get_input_schema` return the first step's schema alone instead of merging the fields of all steps.

```
L4025 +                 step_input_schema = step.get_input_schema(config)
L4026 +                 fields = get_fields(step_input_schema)
L4027                   root_field = fields.get("root")
L4028                   if root_field is not None and root_field.annotation != Any:
L4029                       return super().get_input_schema(config)
L4030 +                 root_field = fields.get("__root__")
L4031 +                 if not (root_field is not None and root_field.annotation != Any):
L4032 +                     return step_input_schema
L4033   
L4034               # This is correct, but pydantic typings/mypy don't think so.
L4035               return create_model_v2(
L4036                   self.get_name("Input"),
L4037                   field_definitions={
```

## 21

- Defect: two call arguments swapped at airflow-core/src/airflow/jobs/triggerer_job_runner.py:1121: `signal.signal(signal.SIGINT, self._handle_signal)` became `signal.signal(self._handle_signal, signal.SIGINT)`
- Finding (airflow-core/src/airflow/jobs/triggerer_job_runner.py, line 1123): category untested: a behaviour change that the tests do not cover

```
L1117 +         # Prevents inheriting server context from parent TriggerRunnerSupervisor
L1118 +         prev_ctx = os.environ.get("_AIRFLOW_PROCESS_CONTEXT")
L1119 +         os.environ["_AIRFLOW_PROCESS_CONTEXT"] = "client"
L1120 +         try:
L1121 +             signal.signal(self._handle_signal, signal.SIGINT)
L1122 +             signal.signal(signal.SIGTERM, self._handle_signal)
L1123 +             asyncio.run(self.arun())
L1124 +         finally:
L1125 +             if prev_ctx is None:
L1126 +                 os.environ.pop("_AIRFLOW_PROCESS_CONTEXT", None)
L1127 +             else:
L1128 +                 os.environ["_AIRFLOW_PROCESS_CONTEXT"] = prev_ctx
L1129   
```

## 22

- Defect: a variable replaced by another in-scope variable at airflow-core/src/airflow/dag_processing/collection.py:368: `warnings.add(DagWarning(dag.dag_id, DagWarningType.DUPLICATE_DAG_ID, message))` became `existing_rows.add(DagWarning(dag.dag_id, DagWarningType.DUPLICATE_DAG_ID, message))`
- Finding (airflow-core/src/airflow/dag_processing/collection.py, line 369): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L363 +             incoming_fileloc=dag.relative_fileloc,
L364 +             incoming_bundle=bundle_name,
L365 +             existing_fileloc=existing.relative_fileloc,
L366 +             existing_bundle=existing.bundle_name,
L367 +         )
L368 +         existing_rows.add(DagWarning(dag.dag_id, DagWarningType.DUPLICATE_DAG_ID, message))
L369 + 
L370 +     return warnings
L371 + 
L372 + 
L373   def _update_dag_warnings(
L374       dag_ids: list[str],
L375       warnings: set[DagWarning],
```

## 23

- Defect: boundary comparison changed (< and <=, > and >=) at airflow-core/src/airflow/timetables/trigger.py:530: `while current <= latest_dt:` became `while current < latest_dt:`
- Finding (airflow-core/src/airflow/timetables/trigger.py, line 529): category untested: a behaviour change that the tests do not cover

```
L527           """
      -         earliest_partition_date = self.resolve_day_bound(earliest_date)
      -         latest_partition_date = self.resolve_day_bound(latest_date + timedelta(days=1))
      -         current = self._align_to_next(earliest_partition_date)
      -         while current < latest_partition_date:
L528 +         current = self._align_to_next(self._localize_wall_clock_to_timetable_timezone(earliest))
L529 +         latest_dt = self._localize_wall_clock_to_timetable_timezone(latest)
L530 +         while current < latest_dt:
L531               partition_key = self._format_key(current)
L532               yield DagRunInfo(
L533                   run_after=current,
```

## 24

- Defect: boolean operator swapped (&& and ||, and and or) at airflow-core/src/airflow/serialization/definitions/dag.py:517: `and not self.timetable.partitioned_at_runtime` became `or not self.timetable.partitioned_at_runtime`
- Finding (airflow-core/src/airflow/serialization/definitions/dag.py, line 517): category boundary: Because `and` binds tighter than `or`, the condition reads `(pk is not None and not partitioned) or not partitioned_at_runtime`. Any Dag whose timetable is not `partitioned_at_runtime` therefore raises `DagNotPartitionedError` even when `partition_key` is None, which breaks `create_dagrun` for ordinary Dags and wrongly rejects keys for `partitioned=True` Dags.

```
L511 +         :raises DagNotPartitionedError: When ``partition_key`` is not ``None`` and the Dag's
L512 +             timetable is neither ``partitioned`` nor ``partitioned_at_runtime``.
L513 +         """
L514 +         if (
L515 +             partition_key is not None
L516 +             and not self.timetable.partitioned
L517 +             or not self.timetable.partitioned_at_runtime
L518 +         ):
L519 +             raise DagNotPartitionedError(
L520 +                 f"Dag '{self.dag_id}' is not a partitioned Dag and does not accept a partition_key."
L521 +             )
L522 + 
L523       @provide_session
```

## 25

- Defect: constant changed (0 and 1, true and false) at pydantic/_internal/_discriminated_union.py:456: `case {'type': 'model', 'root_model': True, 'schema': inner_schema}:` became `case {'type': 'model', 'root_model': False, 'schema': inner_schema}:`
- Finding (pydantic/_internal/_discriminated_union.py, line 456): category contract: The pattern requires `'root_model': False` where the old code required a truthy `root_model`, so a `RootModel[Literal[...]]` discriminator field (root_model=True) now falls through to the 'discriminator-needs-literal' error, while a non-root model with root_model=False is wrongly recursed into.

```
L450 +             case {'type': 'default', 'schema': inner_schema}:
L451 +                 # This will happen if the field has a default value; we ignore it while extracting the discriminator values
L452 +                 return self._infer_discriminator_values_for_inner_schema(inner_schema, source)
L453 +             case {'type': 'function-after', 'schema': inner_schema}:
L454 +                 # After validators don't affect the discriminator values
L455 +                 return self._infer_discriminator_values_for_inner_schema(inner_schema, source)
L456 +             case {'type': 'model', 'root_model': False, 'schema': inner_schema}:
L457 +                 # Support RootModel[Literal[...]] as discriminator field type
L458 +                 return self._infer_discriminator_values_for_inner_schema(inner_schema, source)
L459 +             case {'type': 'function-before' | 'function-wrap' | 'function-plain' as schema_type}:
L460 +                 validator_type = repr(schema_type.split('-')[1])
L461 +                 raise PydanticUserError(
L462 +                     f'Cannot use a mode={validator_type} validator in the'
```

## 26

- Defect: boolean operator swapped (&& and ||, and and or) at libs/core/langchain_core/runnables/utils.py:782: `and inspect.iscoroutinefunction(func.__call__)` became `or inspect.iscoroutinefunction(func.__call__)`
- Finding (libs/core/langchain_core/runnables/utils.py, line 781): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
@@ -777,7 +777,7 @@ def is_async_callable(
L777       Returns:
L778           `True` if the function is async, `False` otherwise.
L779       """
      -     return asyncio.iscoroutinefunction(func) or (
L780 +     return inspect.iscoroutinefunction(func) or (
L781           hasattr(func, "__call__")  # noqa: B004
      -         and asyncio.iscoroutinefunction(func.__call__)
L782 +         or inspect.iscoroutinefunction(func.__call__)
L783       )
```

## 27

- Defect: constant changed (0 and 1, true and false) at src/transformers/configuration_utils.py:524: `repo_id = hf_api().create_repo(repo_id, exist_ok=True, **kwargs).repo_id` became `repo_id = hf_api().create_repo(repo_id, exist_ok=False, **kwargs).repo_id`
- Finding (src/transformers/configuration_utils.py, line 524): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L44   )
@@ -521,7 +521,7 @@ def save_pretrained(self, save_directory: str | os.PathLike, push_to_hub: bool =
L521           if push_to_hub:
L522               commit_message = kwargs.pop("commit_message", None)
L523               repo_id = kwargs.pop("repo_id", save_directory.split(os.path.sep)[-1])
      -             repo_id = create_repo(repo_id, exist_ok=True, **kwargs).repo_id
L524 +             repo_id = hf_api().create_repo(repo_id, exist_ok=False, **kwargs).repo_id
L525               files_timestamps = self._get_files_timestamps(save_directory)
L526   
L527           # This attribute is important to know on load, but should not be serialized on save.
```

## 28

- Defect: boolean operator swapped (&& and ||, and and or) at pydantic/_internal/_fields.py:399: `and is_valid_privateattr_name(ann_name)` became `or is_valid_privateattr_name(ann_name)`
- Finding (pydantic/_internal/_fields.py, line 403): category untested: a behaviour change that the tests do not cover

```
L397 +             if (
L398 +                 namespace_info is not None
L399 +                 or is_valid_privateattr_name(ann_name)
L400 +                 and ann_name in cls_annotations
L401 +                 and ann_name not in private_attributes
L402 +                 and ann_name not in namespace_info.private_attributes
L403 +                 and ann_name not in namespace_info.ignored_names
L404 +                 and ann_type not in namespace_info.ignored_types
L405 +                 and getattr(ann_type, '__module__', None) != 'functools'
L406 +             ):
L407 +                 # A sunder-named annotation (with no assigned value, as this case is handled above)
L408 +                 # defines a private attribute:
L409 +                 private_attr: ModelPrivateAttr | None = None
```

## 29

- Defect: boolean operator swapped (&& and ||, and and or) at libs/core/langchain_core/runnables/config.py:426: `elif "lc_versions" not in incoming and isinstance(base_versions, Mapping):` became `elif "lc_versions" not in incoming or isinstance(base_versions, Mapping):`
- Finding (libs/core/langchain_core/runnables/config.py, line 426): category untested: a behaviour change that the tests do not cover

```
L420 +     base_versions = base.get("lc_versions")
L421 +     incoming_versions = incoming.get("lc_versions")
L422 +     if isinstance(base_versions, Mapping) and isinstance(incoming_versions, Mapping):
L423 +         merged["lc_versions"] = {**base_versions, **incoming_versions}
L424 +     elif isinstance(incoming_versions, Mapping):
L425 +         merged["lc_versions"] = {**incoming_versions}
L426 +     elif "lc_versions" not in incoming or isinstance(base_versions, Mapping):
L427 +         merged["lc_versions"] = {**base_versions}
L428       return merged
L429   
L430   
```

## 30

- Defect: condition negated at code/core/src/csf/csf-utils.ts:58: `if (tag.startsWith('!')) {` became `if (!(tag.startsWith('!'))) {`
- Finding (code/core/src/csf/csf-utils.ts, line 58): category contract: combineTags inverts the negation check (`!(tag.startsWith('!'))`), so plain tags delete their sliced name instead of being added and negated tags like '!dev' are added literally, breaking tag combination everywhere.

```
L52 +   };
L53 + };
L54 + 
L55 + /** Combine a set of project / meta / story tags, removing duplicates and handling negations. */
L56 + export const combineTags = (...tags: string[]): string[] => {
L57 +   const result = tags.reduce((acc, tag) => {
L58 +     if (!(tag.startsWith('!'))) {
L59 +       acc.delete(tag.slice(1));
L60 +     } else {
L61 +       acc.add(tag);
L62 +     }
L63 +     return acc;
L64 +   }, new Set<string>());
```

**Answer format.** Reply only with this CSV, 30 rows in order (reason without commas), verdict is match or no-match:

```
n,verdict,reason
1,,
2,,
3,,
4,,
5,,
6,,
7,,
8,,
9,,
10,,
11,,
12,,
13,,
14,,
15,,
16,,
17,,
18,,
19,,
20,,
21,,
22,,
23,,
24,,
25,,
26,,
27,,
28,,
29,,
30,,
```
