# Review lanes: bugs, security and performance

Review each file three times over, once per lane, so that one kind of problem does not crowd out the others. Each lane has its own question, its own list of things to look for and its own list of things to leave to another lane. A finding goes in the lane of its harm: a missing permission check is security even though it is also a logic slip.

## Bugs

**Question:** given real inputs, does the changed code do what its callers and users expect?

Look for:
- wrong conditions, branches and control flow, including a refactored `if`/`else if` chain that lost a fallback the old expression had;
- dereferences of values that can be null, such as the result of a lookup that finds nothing;
- races and check-then-act windows between a validation and the write that relies on it;
- errors swallowed in `catch` or `finally`, and cleanup that stops halfway when one step throws, leaving orphaned records;
- errors raised after a streamed response has started, which the framework then fails to report;
- resources opened and not closed on every path;
- invariants broken and state moved through a transition the model does not allow;
- async timing: stale captured values, missing awaits, work that runs after the caller moved on;
- the wrong function, identifier or argument; an option the caller passes and the callee ignores;
- type mismatches, including a type change that makes optional fields required at existing call sites;
- migrations that cannot be reversed, or that lock or fail on existing data;
- identifiers split on a separator they can themselves contain, so `owner/repo` is read as `owner`;
- a sibling test that lost the assertion guarding a security check.

Leave to other lanes: style, performance and security. Leave out: speculation without evidence.

## Security

**Question:** can input that someone else controls reach a sensitive operation in a way the code does not intend?

Look for:
- injection: SQL, shell, template, script, regular expression and server-side requests;
- file paths and archive entry names built from input, including values only an admin sets, when the file is written or extracted elsewhere;
- broken authentication and sessions;
- missing access control: an object fetched by id without checking that the caller may see it, or a route with no permission check;
- secrets in code or logs, and sensitive data sent where it should not go;
- weak cryptography, hashing or randomness for security purposes;
- unsafe configuration: CORS, cookies, headers, permissive defaults;
- missing validation or bounds on input that reaches one of the above.

For each, trace the path: is the input controlled by someone else, does it reach the sink without validation, and is the check enforced where the request enters (controller, resolver, handler), not only in the UI? Leave out attacks with no exploit path in the code you read.

## Performance

**Question:** will this change become slow or exhaust a resource at the sizes it will actually see?

Look for:
- a query or network call inside a loop (N+1);
- loading a whole table or list with no limit or page;
- large or growing allocations on a hot path, and memory that is never released;
- blocking calls on an event loop or request thread;
- quadratic or worse work over data with no upper bound;
- caching that is missing where the same costly result is recomputed, or caching that never expires;
- schema changes that hold a long lock on a large table during a deploy.

For each, ask how large the loop or collection can get, whether this code itself runs inside another loop, and whether an ORM property hides a query. Leave out micro-optimizations and scaling worries that the data sizes in the code do not support.

Adapted from the category prompts of Kodus (kodustech/kodus-ai, AGPL-3.0); principles restated in this skill's words.
