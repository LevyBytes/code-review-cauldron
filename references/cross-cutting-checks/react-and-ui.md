# React and interface checks

Checks for components in React and similar frameworks, beside the rules in the [JavaScript and TypeScript page](../application-languages/javascript-and-typescript.md).

## List items without stable keys

Elements rendered from a list have no `key`, or use the array index on a list that can reorder, gain or lose items. Inputs lose their state and effects fire twice when items move.
- **Leave it** for stable ids, lists that never change, append-only lists, and children with no state.

## Effects without cleanup

An effect subscribes, starts a timer or opens a socket and returns no cleanup function, so the work outlives the component or stacks up on each rerun.
- **Leave it** for one-time work that cannot outlive the component.

## Requests in effects without abort

An effect starts a fetch and does not abort it on cleanup. A late response sets state on an unmounted component, or overwrites newer data from the next request.
- **Leave it** when a data-fetching library owns the request.

## Incomplete dependency lists

An effect, memo or callback reads a value its dependency list leaves out, so it keeps using an old value.
- **Leave it** for setters, refs and constants, and for a lint suppression with a written reason. A missing list altogether is a separate finding.

## Stale values in callbacks and timers

A handler or timer captures a state value once and reads it later, after the state has changed.
- **Leave it** when the value is read through a ref, the callback is registered again when the value changes, or the value never changes.

## State set during render

A state setter runs in the render body, which loops forever.
- **Leave it** inside effects, event handlers, lazy initializers, and the guarded pattern that derives state from a changed prop.

## Costly initial state

`useState` receives the result of a costly computation, which then runs on every render.
- **Leave it** for the function form `useState(() => compute())`, literals and cheap lookups.

## Icon-only controls with no name

A button, link or clickable element shows only an icon and has no `aria-label`, `aria-labelledby` or visually hidden text. A `title` attribute is not enough. Screen readers announce only "button".
- **Leave it** when the icon carries its own label, a wrapper component adds one, or visible text sits beside the icon.
- Minor by default; major for primary actions such as submit, save or delete.

Adapted from the React and accessibility lenses of OpenQodex (openqodex/openqodex, Apache-2.0); principles restated in this skill's words.
