# Check C, development diagnosis (K 10, API 1, function+block)

| PR | comment path:line | outcome | candidate |
|---|---|---|---|
| IgniteUI/igniteui-angular#16550@5a27975615dd | projects/igniteui-angular/migrations/update-21_0_0_import-migration/index.ts:736 | no unit covers the line |  |
| PrefectHQ/prefect#20029@4e45c0208aa6 | ui-v2/src/components/automations/automations-wizard/actions-step/send-notification-fields.tsx:67 | flagged | buildListFilterBlockTypesQuery |
| PrefectHQ/prefect#20215@3a773ea839d6 | ui-v2/src/components/schemas/hooks/useSchemaForm.ts:59 | partly only | validateForm, validateSchemaValues |
| Ripple-TS/ripple#660@68780e380766 | packages/ripple/src/runtime/internal/server/index.js:25 | flagged | hash |
| WordPress/wordpress-playground#2819@d0f882f34ff5 | packages/playground/website/src/components/site-manager/site-file-browser/file-explorer-sidebar.tsx:48 | yes, call not the candidate | #serveStaticFile |
| airlift/airlift#1851@86082a381fdb | http-client-generator/src/main/java/io/airlift/http/client/generator/AirliftHttpClientCodegen.java:309 | all 23 pairs no |  |
| astronomer/astronomer-cosmos#2467@17c5aa1680a8 | cosmos/operators/watcher.py:212 | partly only | store_freshness_json |
| bndtools/bnd#7151@666dc8aa3e2e | bndtools.core/src/bndtools/model/repo/RepositoryTreeContentProvider.java:544 | partly only | _glob, isMatch, matches |
| camunda/camunda#43786@71f1131420da | testing/camunda-process-test-java/src/main/java/io/camunda/process/test/impl/extension/CamundaProcessTestContextImpl.java:356 | no unit covers the line |  |
| camunda/camunda#47152@cc481f1b1531 | zeebe/engine/src/main/java/io/camunda/zeebe/engine/processing/deployment/transform/DefaultResourceTransformer.java:141 | all 22 pairs no |  |
| camunda/camunda#47524@ee976554342c | zeebe/exporters/camunda-exporter/src/test/java/io/camunda/exporter/tasks/archiver/OpenSearchArchiverRepositoryIT.java:1416 | no unit covers the line |  |
| cloudamqp/amqp-client.js#154@1e7b3cbfbc93 | src/amqp-channel.ts:762 | partly only | close |
| fern-api/fern#10326@814fa077c657 | generators/typescript/sdk/generator/src/test-generator/TestGenerator.ts:672 | partly only | getOptionNameForVariable |
| microsoft/FluidFramework#25261@3de422f72993 | packages/service-clients/odsp-client/src/odspClient.ts:252 | partly only | getEntryPoint |
| microsoft/agent-framework#4741@7483a8db31f4 | python/packages/core/agent_framework/_types.py:80 | partly only | from_function_call_content, parse_arguments, safe_json_parse |
| microsoft/vscode-pull-request-github#7859@26cc215ab68d | src/github/copilotRemoteAgent.ts:882 | flagged | getNotificationsCount |
| mlflow/mlflow#17914@d806d995d1cf | .github/workflows/sync.js:51 | no unit covers the line |  |

all pairs no: 2, flagged: 3, no unit covers the line: 4, partly only: 7, yes, call not the candidate: 1

## Flagged negatives

| PR | flagged unit | candidate |
|---|---|---|
| IgniteUI/igniteui-angular#17140 | projects/igniteui-angular-elements/src/lib/grids/grid.component.ts:161-164 | autogenerateColumns |
| camunda/camunda#49470 | qa/util/src/main/java/io/camunda/qa/util/cluster/TestCamundaApplication.java:353-357 | withProcessingConfig |
| camunda/camunda#49470 | qa/util/src/main/java/io/camunda/qa/util/cluster/TestCamundaApplication.java:353-357 | withUnifiedConfig |
| camunda/camunda#49470 | zeebe/qa/util/src/main/java/io/camunda/zeebe/qa/util/cluster/TestStandaloneBroker.java:450-454 | withProcessingConfig |
| camunda/camunda#49470 | zeebe/qa/util/src/main/java/io/camunda/zeebe/qa/util/cluster/TestStandaloneBroker.java:450-454 | withUnifiedConfig |
| camunda/camunda#41705 | zeebe/engine/src/main/java/io/camunda/zeebe/engine/processing/metrics/job/JobMetricsCheckScheduler.java:44-57 | schedule |
| camunda/camunda#41705 | zeebe/engine/src/main/java/io/camunda/zeebe/engine/processing/metrics/usage/UsageMetricsCheckScheduler.java:56-68 | execute |
| davidjbradshaw/iframe-resizer#1636 | js-dist/iframe-resizer.jquery.js:1539-1923 | newId |
| neondatabase/appdotbuild-agent#298 | agent/llm/utils.py:175-177 | get_llm_client |
| neondatabase/appdotbuild-agent#298 | agent/llm/utils.py:180-182 | get_llm_client |
| neondatabase/appdotbuild-agent#298 | agent/trpc_agent/agent_session.py:60-84 | convert_agent_messages_to_llm_messages |
| neondatabase/appdotbuild-agent#298 | agent/trpc_agent/agent_session.py:92-98 | prepare_snapshot_from_request |
| neondatabase/appdotbuild-agent#298 | agent/trpc_agent/agent_session.py:300-355 | send_event |

## Exploration: accept partly as well (not a preregistered rule)

- yes or partly, call fits: location recall 3/17 = 18%, negative flag rate 5/38 = 13%
- yes or partly, any call: location recall 11/17 = 65%, negative flag rate 21/38 = 55%
