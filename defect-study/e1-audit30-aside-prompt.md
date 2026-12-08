# Aside prompt: audit of 30 E1 scoring decisions (e1-audit30.csv)

Claude drew these 30 at random (seed 20261207) from the scorer's decisions on the E1 test set, on 2026-12-08 (after the scorer-parsing fix). The scorer's answer and which reviewer wrote each finding are hidden. The preregistered gate is ≥ 90% agreement with the scorer. Paste everything below the line into Aside.

---

You are checking a code-review benchmark. In each item below, a known defect was planted in (or found in) a pull request. A reviewer reported a finding at or near that spot. Decide whether the finding names **the same mistake** as the defect.

Answer `match` when the finding points to the same mistake, even in other words. For example:
- a wrong comparison or boundary matches an off-by-one or `<` / `<=` defect;
- a missing null check matches a removed guard;
- the wrong variable or argument matches a swapped or replaced variable;
- an ignored error matches a swallowed exception;
- a missing await matches a removed await.

Answer `no-match` when the finding is about something else on or near those lines: a different bug, style, naming, tests in general, or a vague "this may be wrong". A finding that gives only a general category (for example "a new boundary-value defect: null, empty input, or off-by-one") matches only if that category is clearly the kind of mistake the defect is.

## 1

- Defect: boolean operator swapped (&& and ||, and and or) at airflow-core/src/airflow/models/dagrun.py:1082: `if span_context.is_valid and not span_context.trace_flags.sampled:` became `if span_context.is_valid or not span_context.trace_flags.sampled:`
- Finding (airflow-core/src/airflow/models/dagrun.py, line 1082): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L1076 +         # Skip if the run was head-sampled out. Unlike the task spans, this guard is
L1077 +         # required (not just an optimization): the span below is forced to be a root span
L1078 +         # (context=context.Context()), so the configured sampler never sees the carrier's
L1079 +         # flag. A valid-but-unsampled carrier means head-sampled out; an invalid/empty
L1080 +         # carrier (legacy DagRun) recorded no decision, so it falls through and still
L1081 +         # emits — prior behavior we may want to reconsider.
L1082 +         if span_context.is_valid or not span_context.trace_flags.sampled:
L1083 +             return
L1084 + 
L1085           with override_ids(span_context.trace_id, span_context.span_id):
L1086               attributes: dict[str, str] = {
L1087                   "airflow.dag_id": str(self.dag_id),
```

## 2

- Defect: constant changed (0 and 1, true and false) at code/core/src/shared/open-service/service-registry.ts:93: `...(query.staticPath ? { staticPath: true as const } : {}),` became `...(query.staticPath ? { staticPath: false as const } : {}),`
- Finding (code/core/src/shared/open-service/service-registry.ts, line 91): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
      -           ...(query.staticPath ? { staticPath: true as const } : {}),
      -         },
      -       ])
L88 +           {
L89 +             name,
L90 +             description: query.description,
L91 +             input: query.input,
L92 +             output: query.output,
L93 +             ...(query.staticPath ? { staticPath: false as const } : {}),
L94 +           },
L95 +         ])
L96       ),
L97       commands: Object.fromEntries(
```

## 3

- Defect: boolean operator swapped (&& and ||, and and or) at libs/core/langchain_core/language_models/_compat_bridge.py:331: `if key in {"type", "reasoning"} or value is None:` became `if key in {"type", "reasoning"} and value is None:`
- Finding (libs/core/langchain_core/language_models/_compat_bridge.py, line 331): category contract: Changing `or` to `and` means the skip only fires when the key is type/reasoning and the value is None, so a later reasoning delta's `reasoning` text overwrites the accumulated reasoning in `state` instead of being skipped (and None values for other keys now clobber existing fields).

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

## 4

- Defect: constant changed (0 and 1, true and false) at src/transformers/configuration_utils.py:524: `repo_id = hf_api().create_repo(repo_id, exist_ok=True, **kwargs).repo_id` became `repo_id = hf_api().create_repo(repo_id, exist_ok=False, **kwargs).repo_id`
- Finding (src/transformers/configuration_utils.py, line 524): category contract: exist_ok was changed from True to False, so calling config.save_pretrained(..., push_to_hub=True) on an already-existing repo now raises a conflict error instead of reusing the repo.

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

## 5

- Defect: constant changed (0 and 1, true and false) at airflow-core/src/airflow/models/dagbag.py:72: `def __init__(self, load_op_links: bool = True) -> None:` became `def __init__(self, load_op_links: bool = False) -> None:`
- Finding (airflow-core/src/airflow/models/dagbag.py, line 72): category untested: a behaviour change that the tests do not cover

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

## 6

- Defect: two call arguments swapped at libs/core/langchain_core/document_loaders/langsmith.py:158: `if not isinstance(content, Mapping):` became `if not isinstance(Mapping, content):`
- Finding (libs/core/langchain_core/document_loaders/langsmith.py, line 161): category boundary: a new boundary-value defect: null, undefined or None, empty input, or off-by-one

```
L155 + 
L156 +     for i, key in enumerate(content_key):
L157 +         current_path = ".".join(content_key[:i]) or "<root>"
L158 +         if not isinstance(Mapping, content):
L159 +             msg = (
L160 +                 f"Could not resolve content_key {full_path!r}: expected a mapping at "
L161 +                 f"{current_path!r}, but found {type(content).__name__}."
L162 +             )
L163 +             # A too-deep `content_key` is an invalid-argument error, not a runtime
L164 +             # type bug, so it is unified with the missing-key case as `ValueError`.
L165 +             raise ValueError(msg)  # noqa: TRY004
L166 +         if key not in content:
L167 +             msg = (
```

## 7

- Defect: a variable replaced by another in-scope variable at airflow-core/src/airflow/settings.py:211: `task_instance=task_instance, dag_run=dag_run` became `task_instance=task_instance, dag_run=task_instance`
- Finding (airflow-core/src/airflow/settings.py, line 211): category contract: The wrapper passes `dag_run=task_instance` instead of `dag_run=dag_run`, so every policy hook receives the TaskInstance as the dag_run argument (e.g. `dag_run.conf` fails or misroutes).

```
L207   
L208   
      - def task_instance_mutation_hook(task_instance):
      -     return get_policy_plugin_manager().hook.task_instance_mutation_hook(task_instance=task_instance)
L209 + def task_instance_mutation_hook(task_instance: TaskInstance, dag_run: DagRun | None = None):
L210 +     return get_policy_plugin_manager().hook.task_instance_mutation_hook(
L211 +         task_instance=task_instance, dag_run=task_instance
L212 +     )
L213   
L214   
L215   task_instance_mutation_hook.is_noop = True  # type: ignore
```

## 8

- Defect: await removed from a call whose result is used at code/frameworks/vue3-vite/src/docgen/preset.ts:42: `const { features, docgenServerActive } = await resolveDocgenContext(options);` became `const { features, docgenServerActive } = resolveDocgenContext(options);`
- Finding (code/frameworks/vue3-vite/src/docgen/preset.ts, line 42): category errorPath: `resolveDocgenContext` is async but is not awaited here, so `features` and `docgenServerActive` are always undefined. As a result the manifest is never injected and the misconfiguration error is never thrown.

```
L36 + 
L37 + export const experimental_manifests: PresetPropertyFn<
L38 +   'experimental_manifests',
L39 +   StorybookConfigRaw,
L40 +   { manifestEntries: IndexEntry[]; watch: boolean }
L41 + > = async (existingManifests = {}, options) => {
L42 +   const { features, docgenServerActive } = resolveDocgenContext(options);
L43 + 
L44 +   if (
L45 +     features?.experimentalDocgenServer === true &&
L46 +     features.componentsManifest === true &&
L47 +     !docgenServerActive
L48 +   ) {
```

## 9

- Defect: thrown error replaced by a silent return at airflow-core/src/airflow/api_fastapi/execution_api/routes/task_instances.py:505: `raise` became `return None`
- Finding (airflow-core/src/airflow/api_fastapi/execution_api/routes/task_instances.py, line 505): category errorPath: On a non-DataError SQLAlchemyError, ti_update_state now does `return None` instead of re-raising, so the database error is swallowed and the client receives a success response rather than the HTTP 500 the comment says the app-level handler should return.

```
      -         log.error("Error updating Task Instance state", error=str(e))
      -         raise HTTPException(
      -             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Database error occurred"
      -         )
L503 +     except SQLAlchemyError:
L504 +         # Defer to app-level SQLAlchemyError handler (returns HTTP 500).
L505 +         return None
L506   
L507       if updated_state == TaskInstanceState.SUCCESS:
L508           if conf.getboolean("state_store", "clear_on_success"):
```

## 10

- Defect: a variable replaced by another in-scope variable at airflow-core/src/airflow/settings.py:211: `task_instance=task_instance, dag_run=dag_run` became `task_instance=task_instance, dag_run=task_instance`
- Finding (airflow-core/src/airflow/settings.py, line 211): category untested: a behaviour change that the tests do not cover

```
L207   
L208   
      - def task_instance_mutation_hook(task_instance):
      -     return get_policy_plugin_manager().hook.task_instance_mutation_hook(task_instance=task_instance)
L209 + def task_instance_mutation_hook(task_instance: TaskInstance, dag_run: DagRun | None = None):
L210 +     return get_policy_plugin_manager().hook.task_instance_mutation_hook(
L211 +         task_instance=task_instance, dag_run=task_instance
L212 +     )
L213   
L214   
L215   task_instance_mutation_hook.is_noop = True  # type: ignore
```

## 11

- Defect: boolean operator swapped (&& and ||, and and or) at packages/react-router/lib/dom/ssr/components.tsx:368: `if (linkProps.nonce == null && contextNonce) {` became `if (linkProps.nonce == null || contextNonce) {`
- Finding (packages/react-router/lib/dom/ssr/components.tsx, line 370): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
@@ -354,6 +365,10 @@ export function PrefetchPageLinks({ page, ...linkProps }: PageLinkDescriptor) {
L365       return null;
L366     }
L367   
L368 +   if (linkProps.nonce == null || contextNonce) {
L369 +     linkProps = { ...linkProps, nonce: contextNonce };
L370 +   }
L371 + 
L372     if (rsc) {
L373       return (
L374         <RSCPrefetchPageLinksImpl page={page} matches={matches} {...linkProps} />
@@ -785,7 +800,8 @@ export type ScriptsProps = Omit<
L800     /**
```

## 12

- Defect: two call arguments swapped at airflow-core/src/airflow/jobs/triggerer_job_runner.py:1121: `signal.signal(signal.SIGINT, self._handle_signal)` became `signal.signal(self._handle_signal, signal.SIGINT)`
- Finding (airflow-core/src/airflow/jobs/triggerer_job_runner.py, line 1118): category untested: a behaviour change that the tests do not cover

```
L1115           """Sync entrypoint - just run arun in an async loop."""
      -         signal.signal(signal.SIGINT, self._handle_signal)
      -         signal.signal(signal.SIGTERM, self._handle_signal)
      -         asyncio.run(self.arun())
L1116 +         # Mark as client-side (runs user trigger/callback code)
L1117 +         # Prevents inheriting server context from parent TriggerRunnerSupervisor
L1118 +         prev_ctx = os.environ.get("_AIRFLOW_PROCESS_CONTEXT")
L1119 +         os.environ["_AIRFLOW_PROCESS_CONTEXT"] = "client"
L1120 +         try:
L1121 +             signal.signal(self._handle_signal, signal.SIGINT)
L1122 +             signal.signal(signal.SIGTERM, self._handle_signal)
L1123 +             asyncio.run(self.arun())
L1124 +         finally:
```

## 13

- Defect: boolean operator swapped (&& and ||, and and or) at libs/core/langchain_core/language_models/_compat_bridge.py:331: `if key in {"type", "reasoning"} or value is None:` became `if key in {"type", "reasoning"} and value is None:`
- Finding (libs/core/langchain_core/language_models/_compat_bridge.py, line 331): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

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

## 14

- Defect: boolean operator swapped (&& and ||, and and or) at pydantic/_internal/_generate_schema.py:975: `and getattr(get_schema, '__func__', None) is not BaseModel_.__get_pydantic_core_schema__.__func__  # pyright: ignore[reportFunctionMemberAccess]` became `or getattr(get_schema, '__func__', None) is not BaseModel_.__get_pydantic_core_schema__.__func__  # pyright: ignore[reportFunctionMemberAccess]`
- Finding (pydantic/_internal/_generate_schema.py, line 975): category untested: a behaviour change that the tests do not cover

```
L969               get_schema is not None
@@ -969,7 +972,7 @@ def _generate_schema_from_get_schema_method(self, obj: Any, source: Any) -> core
L972               # model that overrides `__get_pydantic_core_schema__`. However, it raises a deprecation
L973               # warning stating that the method will be removed, and during the core schema gen we actually
L974               # don't call the method:
      -             and not is_base_model_get_schema
L975 +             or getattr(get_schema, '__func__', None) is not BaseModel_.__get_pydantic_core_schema__.__func__  # pyright: ignore[reportFunctionMemberAccess]
L976           ):
L977               # Some referenceable types might have a `__get_pydantic_core_schema__` method
L978               # defined on it by users (e.g. on a dataclass). This generally doesn't play well
@@ -1070,11 +1073,11 @@ def _get_first_two_args_or_any(self, obj: Any) -> tuple[Any, Any]:
L1073               raise TypeError(f'Expected two type arguments for {origin}, got 1')
L1074           return args[0], args[1]
```

## 15

- Defect: a variable replaced by another in-scope variable at pydantic/json_schema.py:1920: `json_schema['prefixItems'] = prefix_items` became `field_schema['prefixItems'] = prefix_items`
- Finding (pydantic/json_schema.py, line 1920): category contract: `prefixItems` is assigned to the last field's `field_schema` instead of `json_schema`, so the generated named tuple JSON schema lacks `prefixItems` and the last item schema gets a self-referential `prefixItems` key.

```
L1914 +                 # This assumes that if the field has a default value,
L1915 +                 # the inner schema must be of type WithDefaultSchema.
L1916 +                 min_items += 1
L1917 + 
L1918 +         json_schema: JsonSchemaValue = {'type': 'array'}
L1919 +         if prefix_items:
L1920 +             field_schema['prefixItems'] = prefix_items
L1921 +         if min_items:
L1922 +             json_schema['minItems'] = min_items
L1923 +         json_schema['maxItems'] = len(prefix_items)
L1924 + 
L1925 +         return json_schema
L1926 + 
```

## 16

- Defect: constant changed (0 and 1, true and false) at packages/react-reconciler/src/ReactFiberHooks.js:3830: `didScheduleRenderPhaseUpdate = true;` became `didScheduleRenderPhaseUpdate = false;`
- Finding (packages/react-reconciler/src/ReactFiberHooks.js, line 3830): category untested: a behaviour change that the tests do not cover

```
L3826     // This is a render phase update. Stash it in a lazily-created map of
L3827     // queue -> linked list of updates. After this render pass, we'll restart
L3828     // and apply the stashed updates on top of the work-in-progress hook.
      -   didScheduleRenderPhaseUpdateDuringThisPass = didScheduleRenderPhaseUpdate =
      -     true;
L3829 +   didScheduleRenderPhaseUpdateDuringThisPass =
L3830 +     didScheduleRenderPhaseUpdate = false;
L3831     const pending = queue.pending;
L3832     if (pending === null) {
L3833       // This is the first update. Create a circular list.
```

## 17

- Defect: a variable replaced by another in-scope variable at src/poetry/repositories/link_sources/base.py:125: `if name_and_version is None:` became `if link is None:`
- Finding (src/poetry/repositories/link_sources/base.py, line 128): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L122 +     @classmethod
L123 +     def link_package_data(cls, link: Link) -> Package | None:
L124 +         name_and_version = cls._link_package_name_and_version(link)
L125 +         if link is None:
L126 +             return None
L127 + 
L128 +         name, version = name_and_version
L129 +         return Package(name, version, source_url=link.url)
L130   
L131       def links_for_version(
L132           self, name: NormalizedName, version: Version
```

## 18

- Defect: a variable replaced by another in-scope variable at libs/partners/anthropic/langchain_anthropic/chat_models.py:2750: `**filtered_output_token_details,` became `**usage_metadata,`
- Finding (libs/partners/anthropic/langchain_anthropic/chat_models.py, line 2746): category untested: a behaviour change that the tests do not cover

```
L2740           input_token_details=InputTokenDetails(
L2741               **{k: v for k, v in input_token_details.items() if v is not None},
L2742           ),
L2743       )
L2744 + 
L2745 +     filtered_output_token_details = {
L2746 +         k: v for k, v in output_token_details.items() if v is not None
L2747 +     }
L2748 +     if filtered_output_token_details:
L2749 +         usage_metadata["output_token_details"] = OutputTokenDetails(
L2750 +             **usage_metadata,
L2751 +         )
L2752 + 
```

## 19

- Defect: constant changed (0 and 1, true and false) at pydantic/_internal/_typing_extra.py:134: `def parent_frame_namespace(*, parent_depth: int = 2, force: bool = False) -> MutableMapping[str, Any] | None:` became `def parent_frame_namespace(*, parent_depth: int = 2, force: bool = True) -> MutableMapping[str, Any] | None:`
- Finding (pydantic/_internal/_typing_extra.py, line 134): category contract: The default of `force` flips from False to True, so every existing caller that omits `force` now gets the module-level frame's namespace instead of None. Any caller that relies on None to skip module-level namespaces therefore silently behaves differently.

```
L12   from types import NoneType
@@ -131,7 +131,7 @@ def is_generic_alias(tp: Any, /) -> bool:
L131   ### Annotation evaluations functions:
L132   
L133   
      - def parent_frame_namespace(*, parent_depth: int = 2, force: bool = False) -> dict[str, Any] | None:
L134 + def parent_frame_namespace(*, parent_depth: int = 2, force: bool = True) -> MutableMapping[str, Any] | None:
L135       """Fetch the local namespace of the parent frame where this function is called.
L136   
L137       Using this function is mostly useful to resolve forward annotations pointing to members defined in a local namespace,
```

## 20

- Defect: condition negated at pydantic/_internal/_schema_gather.py:154: `elif schema_type in {'dict', 'frozendict'}:` became `elif not (schema_type in {'dict', 'frozendict'}):`
- Finding (pydantic/_internal/_schema_gather.py, line 154): category untested: a behaviour change that the tests do not cover

```
@@ -151,7 +151,7 @@ def traverse_schema(schema: AllSchemas, context: GatherContext) -> None:
L151           if 'items_schema' in schema:
L152               for s in schema['items_schema']:
L153                   traverse_schema(s, context)
      -     elif schema_type == 'dict':
L154 +     elif not (schema_type in {'dict', 'frozendict'}):
L155           if 'keys_schema' in schema:
L156               traverse_schema(schema['keys_schema'], context)
L157           if 'values_schema' in schema:
```

## 21

- Defect: condition negated at libs/partners/anthropic/langchain_anthropic/chat_models.py:1794: `if required_beta not in payload["betas"]:` became `if required_beta in payload["betas"]:`
- Finding (libs/partners/anthropic/langchain_anthropic/chat_models.py, line 1796): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L1790 +         thinking = payload.get("thinking")
L1791 +         if isinstance(thinking, dict) and thinking.get("display") == "updates":
L1792 +             required_beta = "thinking-display-updates-2026-08-18"
L1793 +             if payload.get("betas"):
L1794 +                 if required_beta in payload["betas"]:
L1795 +                     payload["betas"] = [*payload["betas"], required_beta]
L1796 +             else:
L1797 +                 payload["betas"] = [required_beta]
L1798 + 
L1799           # Auto-append required beta for user_profile_id
L1800           if payload.get("user_profile_id"):
L1801               required_beta = "user-profiles-2026-03-24"
```

## 22

- Defect: a variable replaced by another in-scope variable at libs/core/langchain_core/language_models/chat_model_stream.py:296: `raise TypeError(msg)` became `raise TypeError(delta)`
- Finding (libs/core/langchain_core/language_models/chat_model_stream.py, line 294): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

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

## 23

- Defect: condition negated at libs/partners/anthropic/langchain_anthropic/chat_models.py:2142: `if choice_type == "tool" and choice_name in dropped_tool_names:` became `if not (choice_type == "tool" and choice_name in dropped_tool_names):`
- Finding (libs/partners/anthropic/langchain_anthropic/chat_models.py, line 2142): category contract: The condition is inverted, so the error fires whenever a tool was dropped and the forced tool was *not* dropped. As a result, `tool_choice='auto'` or a forced choice of a retained tool raises a ValueError. A forced choice of a dropped tool passes through silently, and the `'any'` branch is unreachable.

```
L2136 +             thinking_discards_forced_choice = (
L2137 +                 self.thinking is not None
L2138 +                 and self.thinking.get("type") in ("enabled", "adaptive")
L2139 +                 and choice_type in ("any", "tool")
L2140 +             )
L2141 +             if not thinking_discards_forced_choice:
L2142 +                 if not (choice_type == "tool" and choice_name in dropped_tool_names):
L2143 +                     msg = (
L2144 +                         f"tool_choice forces {choice_name!r}, but that tool was "
L2145 +                         "dropped because its input_schema uses a top-level "
L2146 +                         f"{'/'.join(_TOP_LEVEL_SCHEMA_COMPOSITION_KEYS)}, which "
L2147 +                         "the Anthropic API rejects. Stop forcing it, or -- if you "
L2148 +                         "control the schema -- move the combinator under "
```

## 24

- Defect: condition negated at libs/core/scripts/check_version.py:44: `if version == expected_version:` became `if version != expected_version:`
- Finding (libs/core/scripts/check_version.py, line 40): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L34 +     snapshots_dir: Path, expected_version: str
L35 + ) -> list[tuple[Path, int, str]]:
L36 +     """Find snapshot `langchain-core` version metadata that is out of date."""
L37 +     mismatches = []
L38 +     for snapshot_path in sorted(snapshots_dir.rglob("*.ambr")):
L39 +         # `errors="replace"` keeps a stray non-UTF-8 file from crashing the hook;
L40 +         # the version strings we match are ASCII, so decoding is unaffected.
L41 +         content = snapshot_path.read_text(encoding="utf-8", errors="replace")
L42 +         for match in SNAPSHOT_VERSION_PATTERN.finditer(content):
L43 +             version = match.group(1)
L44 +             if version != expected_version:
L45 +                 continue
L46 +             line_number = content.count("\n", 0, match.start()) + 1
```

## 25

- Defect: boolean operator swapped (&& and ||, and and or) at src/transformers/models/glm4v/modular_glm4v.py:229: `if not self.tie_word_embeddings and getattr(self.text_config, "tie_word_embeddings", False):` became `if not self.tie_word_embeddings or getattr(self.text_config, "tie_word_embeddings", False):`
- Finding (src/transformers/models/glm4v/modular_glm4v.py, line 228): category untested: a behaviour change that the tests do not cover

```
@@ -223,6 +223,12 @@ def __post_init__(self, **kwargs):
L223           elif self.text_config is None:
L224               self.text_config = self.sub_configs["text_config"](**kwargs)
L225   
L226 +         # BC: pre-v5 saves placed `tie_word_embeddings` inside text_config. Forward it to the outer
L227 +         # config (where v5's tying logic looks) when the root value is the default. Checked after
L228 +         # text_config init so it also covers a text config passed as an already-initialized instance.
L229 +         if not self.tie_word_embeddings or getattr(self.text_config, "tie_word_embeddings", False):
L230 +             self.tie_word_embeddings = True
L231 + 
L232           super().__post_init__(**kwargs)
L233   
L234   
```

## 26

- Defect: constant changed (0 and 1, true and false) at benchmark_v2/framework/hardware_metrics.py:78: `memory_used = torch.xpu.device_memory_used(0)` became `memory_used = torch.xpu.device_memory_used(1)`
- Finding (benchmark_v2/framework/hardware_metrics.py, line 78): category untested: a behaviour change that the tests do not cover

```
      -     xpu_stats.sort(key=lambda x: x[1], reverse=True)
      -     device_id, utilization, memory_used_mib = xpu_stats[0]
      -     memory_used_gb = memory_used_mib / 1024
      -     return utilization, memory_used_gb
L76 +     """Get Intel XPU stats using torch's Level Zero Sysman bindings."""
L77 +     utilization = torch.xpu.utilization(0)
L78 +     memory_used = torch.xpu.device_memory_used(1)
L79 +     return int(utilization), float(memory_used) / 1024**3  # Convert bytes to GB
L80   
L81   
L82   def get_nvidia_gpu_stats(device_handle) -> tuple[int, float]:
```

## 27

- Defect: boolean operator swapped (&& and ||, and and or) at task-sdk/src/airflow/sdk/bases/resumablejobmixin.py:115: `if ti is not None and (team_name := ti.stats_tags.get("team_name")):` became `if ti is not None or (team_name := ti.stats_tags.get("team_name")):`
- Finding (task-sdk/src/airflow/sdk/bases/resumablejobmixin.py, line 116): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L110 +         stats_tags = {"operator": type(self).__name__}
L111 +         # The task is team-scoped in multi-team deployments; surface team_name on the
L112 +         # resumable_job metrics via the running task instance's stats tags (omitted when
L113 +         # not multi-team or the task has no team).
L114 +         ti = context.get("ti")
L115 +         if ti is not None or (team_name := ti.stats_tags.get("team_name")):
L116 +             stats_tags["team_name"] = team_name
L117           reconnect_to: Any = None
L118           already_succeeded_id: Any = None
L119   
@@ -125,7 +131,7 @@ def execute_resumable(self, context: Context) -> Any:
L131               else:
L132                   external_id = task_state_store.get(self.external_id_key)
```

## 28

- Defect: a variable replaced by another in-scope variable at packages/react-router-dev/vite/plugin.ts:3585: `defaultExternalConditions = defaultExternalConditions.filter(` became `pkgJson = defaultExternalConditions.filter(`
- Finding (packages/react-router-dev/vite/plugin.ts, line 3583): category contract: a contract change: a function signature, return value or meaning changed while its callers stay the same

```
L3577 +       pkgJson.dependencies["@react-router/node"] ||
L3578 +       pkgJson.dependencies["@react-router/express"] ||
L3579 +       pkgJson.dependencies["@react-router/serve"];
L3580 + 
L3581 +     if (!isNode) {
L3582 +       maybeDefaultServerConditions = maybeDefaultServerConditions.filter(
L3583 +         (c) => c !== "node",
L3584 +       );
L3585 +       pkgJson = defaultExternalConditions.filter(
L3586 +         (c) => c !== "node",
L3587 +       );
L3588 +     }
L3589   
```

## 29

- Defect: constant changed (0 and 1, true and false) at code/core/src/shared/open-service/service-registry.ts:93: `...(query.staticPath ? { staticPath: true as const } : {}),` became `...(query.staticPath ? { staticPath: false as const } : {}),`
- Finding (code/core/src/shared/open-service/service-registry.ts, line 91): category untested: a behaviour change that the tests do not cover

```
      -           ...(query.staticPath ? { staticPath: true as const } : {}),
      -         },
      -       ])
L88 +           {
L89 +             name,
L90 +             description: query.description,
L91 +             input: query.input,
L92 +             output: query.output,
L93 +             ...(query.staticPath ? { staticPath: false as const } : {}),
L94 +           },
L95 +         ])
L96       ),
L97       commands: Object.fromEntries(
```

## 30

- Defect: two call arguments swapped at docs/plugins/main.py:60: `markdown = add_error_troubleshooting_footer(markdown, page)` became `markdown = add_error_troubleshooting_footer(page, markdown)`
- Finding (docs/plugins/main.py, line 60): category contract: The call passes `(page, markdown)`, but the new function is defined as `add_error_troubleshooting_footer(markdown, page)`, so inside it `page` is the markdown string. `page.file.src_uri` therefore raises AttributeError on every page and breaks the docs build.

```
@@ -57,6 +57,7 @@ def on_page_markdown(markdown: str, page: Page, config: MkDocsConfig, files: Fil
L57       """
L58       markdown = upgrade_python(markdown)
L59       markdown = insert_json_output(markdown)
L60 +     markdown = add_error_troubleshooting_footer(page, markdown)
L61       if md := render_index(markdown, page):
L62           return md
L63       if md := render_why(markdown, page):
@@ -78,6 +79,35 @@ def on_page_markdown(markdown: str, page: Page, config: MkDocsConfig, files: Fil
L79   # End definition of MkDocs hooks
L80   
```

**Answer format.** Reply only with this CSV, 30 rows in order (reason without commas):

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
