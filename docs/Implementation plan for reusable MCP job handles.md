Implementation plan for the Tapir Archicad MCP handle architecture. P0 delivers reusable stored results, automatic batch outcome propagation, SQL queries over stored results, semantic and size-based output selection, and actionable error summaries. Alignment and presentation are maintained together as Python command metadata. The next stage stores results on disk, saves and loads tables, splits large reads, and adds text patterns and polygon functions.

Status: P0 (Steps 1 to 12) is implemented; its steps describe what was built and serve as reference. Steps 13 to 15 are built too. Steps 16 and 17 are accepted and not built yet.

# Revisions after the first implementation review

The first implementation was reviewed against this plan. These decisions replace the original text where they conflict; the affected sections below are updated.

- Slots stay inside handles. Inline results and output schemas keep each command's own upstream shape. A call that uses a reference always returns a result handle, because its result can contain positions that were never sent. In stored data and in `result_read` such a position reads as `{"skipped": "upstream_failed"}`; a reference that selects one is rejected.
- Size limits are UTF-8 bytes of compact JSON, not tokenizer counts: 32 KiB for auto (about 8,000 tokens) and 128 KiB for explicit inline.
- References are explained in the execution tool description and in the handle response, not added to every input schema. A reference can replace any value inside `params`.
- The handwritten property grid tools (`properties_read_grid`, `properties_write_grid`) are removed. Property values are read and written with the generated commands.
- Results are transformed by one separate tool, `result_transform`, which runs read-only SQL in SQLite and returns a new handle (Step 7). It replaces the two-dimensional handle design, and moves the planned P1 `result_transform` into P0. Commands never transform data while resolving a reference: a reference is only `$handle` and `path`, and inserts the stored items unchanged.
- Descriptions of results follow from their shape, not from metadata. A handle response lists every returned list with its rows and columns under `summary.tables`, and shows everything else (status, counts, warnings) under `notices`. The metadata has no field for either.
- Incomplete rows are never dropped silently. A command whose results do not follow the list counts them under `summary.notSent`. A command that matches two lists by position refuses them; the metadata names such lists as `paired_inputs`.
- Column names come from the schema of the command, not from the data. A returned field with the name of a sent one is always `result.<name>`, and an empty list keeps its columns.
- An empty answer to a write is a failed item. A result that may not line up with its input is always delivered as a handle, because only that shows the warning.
- Every command schema lists the columns of the returned lists under `returns`. An output schema over 20 KB is replaced by a short note.
- `result_read` takes only a path and a continuation. Listing errors, filtering and ranges are queries. The filtered state is gone, because a query returns a new, shorter list.

# Agreed scope and baseline

P0 exposes two distinct public handle types. A `job:…` handle identifies an execution for `archicad_get_job`. A `result:…` handle identifies a completed output for `result_read` and for use as a parameter in a later command. Both point into the same process-local job record and share its storage, retention, and invalidation.

Retain the existing 45-second execution/poll threshold, request-independent execution and completion capture, application-owned resources across transports, 32 unfinished executions, 24-hour terminal-job lifetime, and capacity of 128 completed/failed jobs. Running jobs are not evicted by terminal retention. No automatic command retries.

The current repository already provides these jobs, job-owned pagination snapshots, command discovery and input-schema retrieval, generated raw API wrappers, and handwritten element queries. It does not yet provide reusable references, per-command batch contracts, output-schema retrieval, size-based delivery policy, or result inspection.

The long-term result tool areas are read, transform, and save. P0 implements bounded result_read and result_transform plus the existing command schema getter extended with optional output schemas.

Querying results with SQL is included in P0 because most real workflows need it: copying property values, matching elements by a shared value, numbering, checking and totalling. Spatial relations between elements and arbitrary code execution are excluded; Archicad commands answer the first, and agents that can run code already have their own tools.

# P0 implementation checkpoints

The following checkpoints belong to the planned implementation. Complete and verify their concrete representations in the relevant steps; they are not a request for another approval round. Keep the agreed scope fixed and revisit only a demonstrated incompatibility.

1. Use explicit references with `$handle` containing a result handle and an optional `path`. They select stored result values and nothing else. Step 1 defines the typed representation and Step 5 implements the shared lookup and preparation. Originating inputs are available as table columns in `result_transform`.

2. Define and test one internal batch representation in Step 1, including original positions. It stays inside the handle: agent-facing data and schemas keep the command's own shape, with skipped markers only where a position was never sent.

3. Replace command pagination with semantic preferences, size limits, and bounded reads through `result_read`. Remove the 100-item promotion rule, `page_token` input, and `next_page_token` output. Document the replacement workflow before release.

4. Use UTF-8 byte limits of compact JSON: 32 KiB for auto inline delivery and `result_read` pages, 128 KiB for explicit inline. Limits are CLI/environment configurable.

5. Snapshot reading works while retained, even after the original instance disappears. Resolved arguments follow the destination command's usual validation. Project identity tracking, project-based binding checks, and identifier translation are outside P0.

6. Include `result_transform` in P0 (Step 7). It needs nothing in the command contracts: tables follow from the shape of the results.

The initial metadata pass reviews alignment, extraction, and automatic presentation together for every exposed command. Later codegen updates review only added or affected entries. Steps 13 to 17 come after it.

# P0 target behavior

The execution tool keeps its discovery/schema/call workflow for Archicad commands. Result tools remain directly exposed, with compact definitions, independently of the large API command catalog.

A call is prepared explicitly before normal model validation. Preparation resolves references into concrete command arguments and execution-owned bindings that preserve source slots and positions. Serialization performs no reference lookup or stateful preparation.

Execution timing and result delivery are independent. A call still running after the initial wait returns a job handle. On completion, delivery returns either inline command data or a result handle with a summary. A caller that intends to chain or inspect the result can request `resultMode="handle"` from the outset. Polling a slow execution applies the same delivery policy as a fast completion.

For recognized positional batches, only successful values are sent to Archicad. Returned outcomes are projected into the original positions. Previous errors become upstream_failed. Literal inputs participate through the same batch contract with initially successful slots.

A query result takes part in the same way. A row with a null value counts as not successful, so it is not sent and appears as upstream_failed in the next command's result.

A source batch with 100 successful and 10 failed slots, followed by 85 successful and 15 failed command outcomes, produces 110 aligned slots: 85 success, 15 failed, and 10 upstream_failed.

A property read of 100 elements where 10 have no value for the property, queried into 100 write items and passed to SetPropertyValuesOfElements with 85 successful and 5 failed writes, produces a write handle with 100 positions: 85 success, 5 failed, and 10 upstream_failed.

# Step 1 Define result contracts and representations

Deliver a small typed internal model for stored command results, references, preparation bindings, command contracts, and serialized summaries. Reuse multiconn BatchResult, BatchSlot, BatchError, and SlotState instead of duplicating their outcome system.

Separate execution status from item outcomes. A completed job may contain failed items. A transport or whole-command exception is a failed job and must not be fabricated into one error per item.

Represent ordinary outputs and positional batches. Keep the command's own items and field names in the stored data; slots are an internal index over them. For positional results, retain the originating inputs, so queries can join each result with its input.

Store one authoritative result graph in the job record. Represent job handles and result handles as distinct public types that resolve to that record through their respective lookup paths. Avoid independent full JSON copies and a second raw-result cache. Serialized projections may be cached only where they provide a demonstrated benefit.

Retain the coordinates and error information already present on the returned multiconn result. A downstream `upstream_failed` slot keeps its state and position. If multiconn supplies a cause, expose it through the existing result representation. An earlier error remains inspectable on its source result while that result is retained.

Acceptance: agent-facing JSON and schemas of ordinary and positional results equal the command's own shape; skipped markers appear only in handles.

# Step 2 Establish explicit contracts for every command

Add one maintained Python mapping keyed by stable upstream source and command identity. Each entry is a typed CommandMetadata object containing batch alignment, input lists that are matched with each other by position, and the automatic presentation preference. Every exposed generated or handwritten command has an explicit entry, including no automatic alignment. Use no YAML format and no separate alignment/presentation maps.

A positional contract declares the controlling input list, corresponding output list, ordered one-outcome-per-submitted-item guarantee. Other lists are shared parameters or separate axes, not automatically zipped.

Input order is the general rule for Tapir commands, so alignment is the default. Commands that return subsets, reorder outputs or answer several lists at once are exceptions: they have no positional projection and state the reason.

If a command returns the wrong number of results, its answer is kept with a warning and is not matched to the inputs.

Schema shapes help identify candidate mappings and presentation preferences but do not prove them. In one review of the input/output models, use exact-release descriptions and narrowly scoped implementation evidence to decide extraction paths, alignment guarantees, and informational value. Record concise reasons for non-obvious decisions. This is development-time LLM/human review, never runtime semantic inference.

Validate combined metadata coverage, duplicate identities, parameter/result paths, list types, and presentation values deterministically. Declared positional contracts rely on Archicad's one-outcome-per-submitted-item guarantee.

Acceptance: all registered commands have explicit combined metadata; GetDetailsOfElements with supplied elements is distinguishable from subset-returning FilterElements; independent element/property axes cannot be mistaken for parallel lists; acknowledgements and bare identifier collections receive reviewed presentation preferences.

# Step 3 Integrate contract maintenance into codegen

Create a repository skill dedicated to extracting, reviewing, and maintaining the combined command metadata. Invoke it from the existing tapir-mcp-codegen skill. The initial pass crawls each command's models once and decides alignment/extraction and presentation together; later relevant updates maintain those same entries.

Use exact pinned multiconn metadata and the existing preflight's added, removed, structural-change, and description-change results. Review consumers of changed referenced models. Do not require a full historical re-audit for every update.

The skill updates the single Python metadata mapping, recording supported mappings, explicit unsupported cases, and presentation decisions together. Runtime behavior is deterministic and does not ask a model to infer alignment or informational value.

Update generator/config sources and regenerate wrappers; do not hand-edit generated modules. Place the maintained mapping in the runtime package, `src/tapir_archicad_mcp/command_metadata.py`, with lightweight typed metadata definitions. Keep it free of development-time version checks, network access, and eager command-model imports that could disrupt model configuration. Do not import scripts/generator_config.py from the running server.

At registration, attach the matching shared CommandMetadata object to ToolRegistryEntry.metadata in TOOL_CALLABLE_REGISTRY. Generated wrappers reference the maintained entry rather than duplicating its contents. Register output model/schema information alongside it. TOOL_DISCOVERY_CATALOG remains a lightweight name/title/description view; schema retrieval and execution access the authoritative registry entry. Do not store the complete metadata in every discovery response.

Structural or relevant semantic description changes trigger review of both alignment and presentation. Missing/stale metadata must fail codegen checks rather than silently acquiring guessed behavior. A wrapper's generic dict return annotation is not evidence for its actual output schema.

Acceptance: tests cover an added command, removed command, changed referenced result type, semantic description change, missing metadata, stale path, and regeneration preserving reviewed alignment and presentation. Prove one maintained object reaches runtime registration without importing the development-time generator config.

# Step 4 Extend schema discovery and reference documentation

Extend archicad_get_command_schema with an optional output-schema request, defaulting to input-only retrieval. Preserve existing callers and the input_schema field.

When requested, return the command's output schema. Because inline data keeps the command's own shape, this is the upstream result schema, corrected only where the upstream schema is wrong for real responses. A schema over 20 KB is replaced by a short note, because `returns` already lists the columns. Distinguish the result-data schema from job delivery envelopes and the ordinary running/completed/failed job states.

Do not add reference alternatives to incoming argument schemas; they would enlarge every schema and suggest references are allowed only at marked spots. Explain references once in the execution tool description and in the handle response. Keep the existing ForbidExtrasMixin configuration. Reference resolution is explicit, so a stateful validator/serializer mixin is not required.

Use one reference definition throughout P0, for example `{"$handle":"result:abc","path":["elements"]}`. Paths are arrays of field names and nonnegative integer indices. An omitted path selects the stored result root. Job handles are for polling and are rejected in result references.

The always-visible execution description explains the reference syntax and automatic batch behavior concisely. Advertise only implemented result tools. Do not attach suggested field paths to every handle response.

Acceptance: ordinary calls retain usable schemas; input schemas carry no reference decoration; optional output schemas preserve unions/recursion and match real inline results.

# Step 5 Implement explicit call preparation

Introduce a preparation function used by archicad_call_tool before normal parameter validation. It accepts the command contract, raw arguments, and the job store, and returns prepared arguments plus reference bindings.

Resolve only explicit reference objects. Ordinary strings, dictionaries, and GUIDs remain literal data. Do not search arbitrary strings for handles or interpret user data as executable accessor expressions.

Lookup requires a result handle that resolves to a retained completed result. Unknown or expired result handles, job handles, missing paths, out-of-range indices, and type-incompatible values receive actionable ToolErrors before Archicad dispatch. For a command whose output will be reused, request `resultMode="handle"` on the original call. If it is still running after the initial wait, poll its job handle until the result handle is available.

For positional batches, preserve the selected source batch in the binding, compute submitted positions, construct successful concrete inputs, and validate them against the destination model. Preserve bindings for nested destinations and the paths by which they were supplied.

A write acknowledgement must never be mistaken for the element ID the next command needs. A reference selects returned values only; to reuse the inputs of successful outcomes, query them (Step 7).

Use per-call objects, not globals, thread-local state, or metadata secretly attached to generated models. Once admitted, the worker holds the resolved objects needed to finish even if their source entries are evicted.

Acceptance: successful-output reuse; nested references; literal arguments unchanged; errors before dispatch; concurrent preparations isolated; downstream execution survives source eviction; metadata never leaks into the Archicad payload.

# Step 6 Add positional execution and projection

Integrate preparation bindings with the existing worker-owned execution path. Keep blocking preparation/execution and expensive result work off the event loop, and keep execution and response rendering outside long-held store locks.

Apply the success mask of the forwarded batch to the declared controlling list only. Do not infer identity from equal list lengths, especially where duplicates or different orderings are possible.

A command whose Archicad name starts with `Get` leaves out fields of inserted data that it does not take and lists them under `summary.ignoredColumns`. All other commands refuse them: without a misspelled `classificationItemId`, for example, a classification would be removed. The command's own validation decides which these are, so there is no list to maintain. If an item can have one of several forms, a field is only left out if no form takes it. The call is refused as before if anything else is wrong, if an item would be left empty, or if the field was written in the call itself.

Rows left out of any other list cannot appear in the results, so they are counted by argument under `summary.notSent`. If no row of such a list is complete, the command is not called. Lists that the command matches with each other by position accept complete rows only.

Dispatch exactly once using concrete validated parameters. Recognize item errors by their shape: an item with nothing but an `error` and flags failed, and an item with data next to its error is kept and reported as `partial`. Use multiconn's result machinery and project with BatchResult.project_successes. The number of results is checked first: if it is wrong, the command has already run, so its answer is kept with a warning and not matched to the inputs.

When no item is eligible, do not call Archicad. Produce the corresponding skipped result with full alignment. Handle empty literal inputs according to the declared command semantics; never turn an empty selection into an omitted argument that means all elements.

Whole-command and response-processing failures preserve the distinction between failed execution and mixed item outcomes. Communication failures retain the existing warning that Archicad's actual outcome may be unknown.

Acceptance: literal batches; 100-success/10-error to 85-success/15-error propagation; repeated chaining; duplicate inputs; all-skipped inputs; exactly one dispatch; cancellation-safe completion.

# Step 7 Add SQL queries over results

Status: built.

Add one directly exposed tool, `result_transform`. It takes result handles as named tables and one read-only SQL query, and returns a new result handle. It never contacts Archicad. The detailed design, test results and open questions are in [Step 7 in detail](Step%207%20-%20querying%20results%20with%20SQL.md).

Engine. Use SQLite from Python's standard library. Each query gets its own temporary database, locked to reading before the agent's SQL runs, with limits on time, total size and value size. Do not add a transformation language of our own.

Tables. One row per item, with its position in `row`, the input that was sent, the fields of its result, and an `error` column. Nested fields use dotted names such as `elementId.guid`; lists are JSON in columns ending in `[]`. The same names in the `select` build the output. A property read becomes one row per element with one column per property, named by the caller. Batch slots are never shown.

Null means no value. Failed, undefined, unavailable, never sent and unmatched values are all null. When query rows are passed to a command, a row containing a null is skipped, keeps its position and is reported as upstream_failed. This uses the existing reference and projection code unchanged.

Functions. Add a small set that SQLite lacks: `num`, `median`, `stddev`, and `lower`, `upper` and `collate nocase` for accented letters. Generate their list in the tool description from the code that registers them.

Response. Always return a handle, with row counts, null counts and a short preview, so totals and other small answers need no second call. Command responses with a handle list the rows and columns of each table once; query responses give only the row counts. A completed job in the job list shows its `resultHandle`, so an inline result can be queried too.

References. Remove the inputs view from command references; inputs are table columns. A reference is only `$handle` and `path`.

Acceptance: copy a property between properties of the same elements and between elements matched by a shared value; pair lists by position; group and total; incomplete rows skipped and reported at their positions; no write when no row is complete; a query over a query result; changing data, reading files, endless queries and oversized results refused; clear errors that name the available columns; literal SetPropertyValuesOfElements calls unchanged.

# Step 8 Implement semantic presentation and size limits

Add `resultMode` with `auto`, `inline`, and `handle` to the execution envelope, outside the Archicad command parameters. The same 45-second initial wait applies to every mode. A still-running execution returns a `jobHandle`, regardless of its eventual result mode.

Measure the UTF-8 size of the compact JSON being considered for inline delivery. Compact JSON averages about four bytes per token, so bytes are a sufficient estimate without a tokenizer dependency.

Defaults: auto inline limit 32,768 bytes; explicit inline limit 131,072 bytes. CLI options override environment values. Validate positive limits and auto limit no greater than inline limit.

Configuration options: --result-auto-max-bytes / TAPIR_MCP_RESULT_AUTO_MAX_BYTES; --result-inline-max-bytes / TAPIR_MCP_RESULT_INLINE_MAX_BYTES.

Apply delivery rules in this order. Explicit `handle` selects a result handle. Explicit `inline` bypasses the semantic preference and remains subject to the inline size limit. A call that used a reference always selects a result handle. `auto` uses the reviewed metadata preference, then the size rules. HANDLE_PREFERRED selects a result handle plus a useful summary even for a tiny result. SIZE_BASED selects inline data for small informative results and is the default classification when the semantic preference is uncertain.

Completed responses have mutually exclusive delivery forms. Inline delivery contains the command data. Handle delivery contains `resultHandle` and compact summary information. A terminal poll may echo the `jobHandle` used to poll it. Apply the same delivery decision to the initial response and to every later poll.

Classify acknowledgement batches and bare identifier collections as handle-preferred where the reviewed contract supports that choice. Descriptive records, such as names paired with IDs, remain size-based when their contents help the agent choose its next action. Newly created objects are classified by their actual content, not their origin. Add a narrow result-variant override only where genuinely needed; do not build a general policy language.

Preserve meaningful warnings and status information in the compact response when the main payload is represented by a handle. Everything in the result that is not a table is shown under `notices`, shortened when it is long. This follows from the shape of the result, not from field names.

Stop measuring as soon as the limit is crossed; a large result is never fully serialized just to decide its delivery. Above the inline limit, explicit inline falls back to a result handle with a concise reason. Never silently truncate a complete command result.

Count the serialized JSON once even if the MCP transport exposes both text and structured content. Client rendering overhead is outside the server's estimate. Inline delivery uses native MCP image content for supported media. Handle delivery retains media for bounded `result_read` retrieval. A selected image can be returned as native MCP image content, and base64 stays out of the agent-facing JSON.

Keep full results in their jobs regardless of delivery mode. For handle delivery, associate one stable result handle with the job record. Polling respects the selected delivery policy. `result_read` has its own bounded rendering behavior.

Acceptance: tiny acknowledgement/identifier batches become result handles in auto; informative small records stay inline; explicit inline bypasses semantic preference within hard limits; completed responses contain exactly one delivery form; meaningful sibling warnings remain visible; result-variant policies work when declared; threshold boundaries, GUID JSON, Unicode, forced handles, reference calls delivered by handle, repeated polling, CLI/env precedence and native-image behavior pass.

# Step 9 Return useful handle information and grouped errors

Return basic information at the point it is needed. A new running job response includes `jobHandle`, command identity, and short polling guidance. Repeated running polls remain minimal. A completed response delivered by handle includes `resultHandle`, result kind, item count, outcome totals, grouped errors, and the rows and columns of its tables. References and `result_read` are explained once, in the tool descriptions.

Do not include a full return schema, automatically suggested accessor paths, or arbitrary examples in every handle response. Schemas are obtained through the existing schema getter when requested.

Grouped errors are P0 and must not require another call. Group by upstream code with count and one safe representative message. A generic BatchError Python class is not a useful category by itself.

Separate new failures from `upstream_failed` slots and group known causes when the result supplies them. Whole-command failures use the failed-job response.

Bound the number and text size of groups. Report omitted group/error counts explicitly; do not imply the displayed groups cover everything when they do not. Compute counts/grouping while normalizing results so ordinary handle output does not trigger a fresh expensive traversal.

Use semantic summaries for adapters with known result types. For unclassified ordinary results, return the tables and notices without claiming generic success or recursively treating every field named error as a failure.

Acceptance: repeated errors collapse; distinct errors remain meaningful; blocked slots remain visible when the projected result carries no cause; grouping is bounded; unexpected exception details remain hidden.

# Step 10 Expose bounded result reading

Add a directly exposed `result_read` tool with a small schema. It accepts a result handle and reads its retained completed output without contacting Archicad or creating a new execution job.

Support one path, read entry by entry when it is a list, with the original path of every entry. Entries return the command's own items; slots are never shown. Use the same accessor convention as references.

Provide deterministic traversal and continuation. Validate continuation against the result handle and path. Return an explicit truncation/continuation indication when the requested selection exceeds the inspection budget. Avoid serializing an unbounded full result just to return a small page.

Use the same byte limit as auto delivery for context-bound output, with deterministic range/continuation semantics covered by the tool schema. A large single string or nested item needs bounded inspection, not just a row limit. Return only the bounded selection and explicit continuation information; keep the complete result in its existing job.

Return actionable errors for unknown or expired result handles, job handles supplied in place of result handles, and invalid selections. Snapshot reading remains available without the original Archicad connection while the result is retained.

Acceptance: one path and the root; mixed outcomes at original paths; skipped markers; large single item; continuation and mismatch rejection; source expiry; no Archicad call; no accidental full-result output.

# Step 11 Share retention and remove command pagination

Preserve the existing job lifetime and capacity rules. The execution, retained result, original inputs needed for reuse, summaries, and bounded-read state belong to one record. Expiry or capacity eviction invalidates its job handle and any result handle together.

Hold strong references to sources needed by admitted downstream workers. Do not introduce a second TTL, dependency pinning feature, persistent database, or separate public release lifecycle in P0.

Remove command pagination from execution, generated argument schemas and registrations, and tool guidance. Remove the old page-token store lookups and pagination snapshots. Document `resultMode="handle"` and `result_read` as the replacement for requesting and reading large results.

Image extraction and structured/text MCP delivery use the same retained-result representation as result lookup.

Acceptance: terminal expiry or capacity eviction invalidates both handle types; job polling rejects result handles and result lookup rejects job handles; downstream work already holding inputs still finishes; fast executions remain discoverable; command schemas and responses omit page tokens; transport reconnect and cancellation behavior remains intact.

# Step 12 Verify P0 as end to end workflows

Run focused tests during each step, then the affected unit/integration suites and a final complete repository suite. Use behavioral assertions, controllable workers, short wait settings, and a fake clock where appropriate.

Required workflows:

- A fast small informative read in auto returns inline data only. The same read in handle mode returns a result handle with its summary. Use that result handle as a parameter in a later command.

- A large immediate result is delivered by result handle. A slow command initially returns a job handle, then polling returns either inline data or a distinct result handle according to the original delivery policy.

- Read a batch, forward successes, observe aligned new failures and upstream failures, then list the failed items with a query.

- After a write returns acknowledgements, query the elements that were written successfully and use them in a later command.

- Read property values of zones and walls by handle, query the zone value for each wall by a shared property, write the result, and inspect the skipped and failed items.

- Total a quantity per group and read the answer from the preview.

- Receive grouped errors and decide whether to continue without a preliminary description call.

- Cancel an initial request/poll, reconnect over supported transports, and recover the retained result.

- Evict/expire a source while a dependent command is already running.

- Regenerate tools against the pinned release and prove command contracts/output schemas remain registered and valid.

Use mocked Archicad dispatch for automated coverage. Live modifying commands require an appropriate disposable fixture and a separately agreed experiment; do not run arbitrary writes against an open project as a generation check.

Add concise user-facing reference, batch and SQL examples, delivery-mode configuration, error-summary meaning, and migration notes. Keep implementation details in developer documentation rather than the short README.

P0 is ready when these workflows pass, every exposed command has an explicit contract classification, property values can be copied between matched elements with incomplete ones reported, and the agent can reuse or inspect retained data without unnecessary discovery calls.

# Implementation locations

Primary existing integration points:

- src/tapir_archicad_mcp/tools/custom/functions.py: explicit preparation, execution integration, schema retrieval, job response flow.

- src/tapir_archicad_mcp/tools/tool_registry.py and scripts/generate_tools.py: result models, schema metadata, execution contracts, accepted reference schemas.

- src/tapir_archicad_mcp/command_metadata.py and lightweight metadata types: the single maintained Python mapping for alignment and semantic presentation. scripts/generator_config.py remains development-time generator configuration.

- src/tapir_archicad_mcp/jobs.py: one retained-result owner, distinct job and result lookups, delivery policy, result bindings and summaries.

- src/tapir_archicad_mcp/tool_results.py and server.py: bounded rendering and settings. Remove pagination.py and its command pagination wiring.

- tools/custom: result_read and result_transform. The results package holds references, contracts, normalization, storage, delivery, reading, tables and queries.

- .agents/skills/tapir-mcp-codegen and a new combined command-metadata review skill: one initial model crawl, targeted future review, and deterministic validation.

- tests/unit and tests/integration: extend current behavioral coverage.

Multiconn sources to reuse:

- models/config.py and current model configuration: preserve existing import-time configuration; explicit preparation replaces the proposed resolution mixin.

- utilities/results/batch_results.py: BatchResult, states and projection.

- utilities/results/population.py: use only when a P0 behavior actually needs its existing reporting facilities; general population tracking is future work.

Use the exact installed/released multiconn dependency for implementation and regeneration. The sibling checkout supplies design evidence but must not silently replace the pinned distribution.

# Next stage

Steps 13 to 17 are accepted. Steps 13 to 15 are built, the others are not. Their reasoning, test results and the ideas that were dropped are in [Later stages](Later%20stages.md). Steps 14 and 15 build on Step 13. Steps 16 and 17 are independent.

## Step 13 Store results on disk

**Built.** Every retained result has a temporary SQLite database of its own (`results/storage.py`). Each item of a list is a row with its position, whether it succeeded, the input that was sent and the item itself as JSON. The items stay exactly as Archicad returned them, so `result_read`, references and queries work as before.

The plan was one file for all results. One database per result is simpler: SQLite keeps a small one in memory, moves a growing one to the temporary folder, and deletes the file when it is closed, even if the server is killed. So there is nothing to clean up after a crash, and a result that expires during a query is still there until the query ends. A query copies the rows into its own temporary database, so it needs no attached files.

The query tables are filled by the existing Python rules, row by row, so there is still one set of rules for names, nulls and errors (`results/records.py`).

Two settings replace the limits on rows and text length:

- `--result-store-max-bytes`, 4 GiB by default: the total size of all retained results. When it is reached, the oldest are removed, as with the limit of 128 jobs. A single result that does not fit is refused, and the error says that the command has already run. While a query runs, its tables and its answer can take up to this much each in addition.
- `--query-max-seconds`, 60 by default: the time the SQL may take. After 45 seconds the agent gets a job handle, like for a slow command.

A single value in a query is still limited to 10 MB, because one value is always held in memory.

Two moments still need memory for the whole list: receiving Archicad's answer, and building the request when a result is passed to a command. Step 15 removes the first for long reads.

Measured with 200,000 elements and five properties, one million values:

| | Before | Now |
|---|---|---|
| Memory kept by the result | 584 MB | about 15 MB, and 63 MB on disk |
| Extra memory of a query | 609 MB | about 5 MB |
| Total per value, including building the table | about 15 s | 4 s |
| Storing the result | – | 6 s |
| Passing the rows to a command | – | 1.4 s, and 260 MB until it is sent |

## Step 14 Save and load tables

**Built** (`results/files.py`, `results/database.py`). The tool `result_save(table, to, overwrite)` writes a table of a retained result to a file. It returns the path, the number of rows and the columns. A table of `result_transform` can be a file instead of a handle. Both name a file in the same way: `{"file": "C:/…/rooms.xlsx", "table": "Rooms"}`, where `table` is a table of a `.db` file or a sheet. The file ending decides the format:

| Format | For | Rules |
|---|---|---|
| `.db` | large or lasting data | Holds several tables, each with a name. Opened read-only and in place when it is queried. |
| `.xlsx` | people | Reads the values that Excel calculated for formulas. Written with `openpyxl`. |
| `.csv` | other programs | UTF-8, readable by Excel. All values arrive as text. |

- The column names are written as they are, such as `elementId.guid`, so a loaded table can be passed to a command.
- All columns except `row` are written, and `error` only if there is one.
- An empty cell is null, so a row with one is not written to Archicad. An Excel error, such as `#N/A` of a lookup without a match, is null too.
- An empty row between others keeps its position. Empty rows at the end are left out.
- Dates in Excel become text such as `2026-12-24`.
- Text stays text: a code like `001` keeps its zeros in Excel, and a text starting with `=` does not become a formula.
- A formula without a calculated value is an error that names the cell. It means that the file was never opened and saved in Excel.
- A text that Excel would cut off or cannot store is an error, instead of a changed value.
- An existing file or table is only replaced with `overwrite: true`. This also holds for a file that another save creates in the meantime. If saving fails, the old one stays as it was.
- `row` counts from 0 in every table. In a `.db` file of another program the rows may have to be counted for this, which takes about 1.5 seconds for 3 million rows.
- A file with column names but no rows is an empty table with these columns.
- The GUID columns of a saved `.db` file ignore upper and lower case. Large joins are fast only with this. A `.db` file of another program works too, but a large `left join` to its GUIDs can run into the time limit.

Files are allowed for local (stdio) servers. Over HTTP they are refused with an error that says why, because a remote client would otherwise read and write files on the server's computer. Everything else keeps working there. An option that allows one folder can be added when someone needs it.

Tested with real Excel and Archicad: walls were saved to Excel, a formula column was added there, and the values were joined and written back. Rows where the formula gave `#N/A` were skipped and reported.

| | Time |
|---|---|
| Totals over a `.db` file with 3 million rows | 1.3 s |
| Join of 100,000 elements with that file | 2 s |
| Save and read 100,000 rows with 5 columns: `.db` | 0.2 s, under 0.1 s |
| The same: `.csv` | 0.4 s, 0.5 s |
| The same: `.xlsx` | 7 s, 9 s |

## Step 15 Split large reads

**Built** (`results/parts.py`, `_send_parts` in `tools/custom/functions.py`, `ArchicadGate` in `request_lifecycle.py`). Archicad answers a call in one piece, so the server sends a long input list in parts and stores each part as it arrives. The agent still makes one call and gets one handle.

Split only commands that read (`Get…`), answer in input order and return nothing but that list, apart from the `cancelled` flag. The existing metadata and the output schema decide this; 188 commands qualify. Never split a write, because every call is one undo step.

**Send all parts at once.** Archicad runs one command at a time, in the order in which they arrive, and lets the others wait. While it works, nobody can edit the project by hand. So if all parts are waiting before the first one is done, only a command that arrives between them can change the model.

- Commands of this server to the same Archicad are held back until the last part is answered, and the parts wait until the commands before them are done. They would have to wait in Archicad's queue anyway, and there a small command can overtake a large one that is still being sent.
- Commands of other programs can only slip in during the moment the parts are being sent. This is documented, not prevented.
- A waiting command cannot be taken back. It runs even if its sender disconnects. So a long read cannot be cancelled, and Archicad is blocked until it ends. The tool description says so. Listing the open Archicads has to wait too, because it asks each of them.

A part has 5,000 items, which `--read-part-items` changes. There are never more than 1,000 parts, because that is the longest queue that was tested; a longer list gets larger parts. Each part is stored as soon as it arrives, in any order. Answers that arrive faster than they are stored wait in temporary files. `archicad_get_job` shows how many items are done. If a part fails, its items are failed items and the other parts are kept, so only the failed rows have to be read again. If all parts fail, the call fails.

Tested on a small demo project, with the same walls repeated:

| Read | Time | Memory |
|---|---|---|
| 20,000 elements × 20 properties, one call | 7.6 s | 343 MB |
| The same in 4 parts | 5.6 s | 166 MB |
| 60,000 × 20 in 12 parts, with a write sent after 2 s | 14.5 s | 323 MB |
| 200,000 × 5 in 40 parts | 20 s | about 540 MB |

- Both ways gave the same values, and the write was visible in none of the parts.
- The answers no longer add up in memory. The request still does: about 2.3 KB per element, or 465 MB for 200,000 elements, until the read ends.
- 24 reads of 31 MB each and a small command behind them were queued at once. All were answered in full, the last after waiting 260 seconds. Longer waits are not tested.

Still open: check the size of the parts once on a large real project. Reads are slower there, above all those of measures.

## Step 16 Text patterns

**Built.** `results/sql_functions.py`, tests in `tests/unit/test_sql_functions.py`.

Add `regexp`, `regexp_extract` and `regexp_replace` to the SQL functions, using the `regex` package with a limit of one second per text. `regexp_extract` returns the first group, or the whole match if there is none. The time limit of a query also counts functions that are slow themselves.

Acceptance: numbers and codes are extracted and replaced; null stays null; no match gives null; an invalid pattern is named in the error; a pattern that would run forever is stopped and the server stays responsive; the tool description lists the functions from the code that registers them.

## Step 17 Polygon functions

**Built.** `results/shapes.py`, tests in `tests/unit/test_sql_functions.py`.

Add shape functions to SQL, built on Shapely and named as in PostGIS: `outline(points, arcs, holes)` makes a shape from the lists Archicad returns, then `st_area`, `st_contains`, `st_distance`, `st_intersection`, `st_difference` and `st_union` work with shapes. `st_union` combines the rows of a group.

- **Tables stay as they are.** A list is converted only when a query passes it to `outline`. Each different shape is converted once.
- **A shape is text in the form Archicad uses:** a list of pieces, each with `polygonOutline`, `polygonArcs` and `holes`. A result can therefore go straight into a command such as `CreateSlabs`, and `json_each` gives one row per piece.
- **Arcs stay arcs.** Shapely knows only straight lines, so every function turns arcs into short lines, at most 0.1 mm from the curve, and turns them back afterwards. An edge becomes part of an arc again if both its ends and its middle lie on a circle that one of the input arcs belongs to. This also works for an arc that was cut. Shapes that were drawn as many short lines are left alone.
- **Null means no shape:** an outline that is missing, has no area or crosses itself, and an empty overlap.
- **`outline` needs all three arguments,** null if there are none, so that arcs cannot be forgotten silently.
- **Clean results:** corners in the middle of a straight edge are removed. Shapely's `grid_size` of 0.0001 mm lets neighbours with a shared edge merge. A ring with fewer than three corners, such as a circle, gets its longest arc halved, because Tapir asks for three. Neighbours can divide the arc they share differently, which leaves thin gaps and overlaps between their short lines. Holes and pieces with an average width of up to 0.1 mm are therefore left out.

Acceptance: areas of straight and curved outlines match the values Archicad reports; a union, difference or intersection that cuts an arc gives a slab with real arcs and few corners when it is written back; points are assigned to the right zone; a list that is not a polygon gives a clear error or null; 2,000 points in 200 zones stay well within the time limit of a query.

## Limits

Keep the directly exposed tool set small. Handles stay temporary; only a file that was saved explicitly outlives the server. The server connects to no other service, such as Google Sheets or Postgres, and converts no model formats, such as IFC. Comparing a table with the model and writing back the differences is a query, not a feature. Add no automatic retries, agent wake-up, native task scheduling, or arbitrary code execution.
