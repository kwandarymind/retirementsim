"""Drag-and-drop column reordering for the year-by-year table.

The year-by-year table is rendered with ITables, which is a thin wrapper
around DataTables 2. ITables' bundled DataTables build INCLUDES the
ColReorder 2.1.2 extension, so drag-and-drop reordering is available by
passing `colReorder={"enable": True}` to `interactive_table()`.

The hard part is getting the new order BACK to Python, because the ITables
component and the bridge component are two different Streamlit components
with two different JS scopes. They do, however, share the same `window`,
and Streamlit's v2 components expose `setStateValue` to do exactly that.

How it works
------------
1. `colReorder={"enable": True}` makes DataTables attach mousedown/move/up
   drag handlers to the header cells and fire `columns-reordered` when the
   user drops a column in a new position.
2. The BRIDGE_JS component below locates the rendered DataTable and
   subscribes to `columns-reordered`.
3. On reorder it calls `setStateValue('column_order_drag', titles)`, where
   `titles` is the list of column TITLES in their new display order. Titles
   are used rather than column indexes because indexes shift whenever the
   visible-column set changes, while titles do not.
4. Python compares the reported order with the canonical order. If they
   differ, it stashes the report and reruns; on the next run the new order
   is merged into `st.session_state['column_order']`, which is the single
   source of truth for the column order.

There is no "Column Order" widget any more - the order is set by dragging
the table headers - so `st.session_state['column_order']` is the only
place the order lives, and the "Save Scenario" button reads it directly.

Three details that are easy to get wrong (all verified in the browser):

* The drag listeners are attached to the header cells of the SCROLL-HEAD
  clone (`scrollX`/`scrollY` make DataTables render the visible header in a
  separate table), not to the body table's own header cells. The bridge
  therefore has to look inside `.dt-scroll-head`.
* The bridge component may mount BEFORE the DataTable exists, and the
  DataTable is re-created on every Streamlit rerun. The bridge must poll
  for the table rather than give up on the first miss, and it must not use
  a single global "already bound" flag - the new table needs a new binding.
* `setStateValue` (not `setTriggerValue`) is used because a trigger did not
  reach Python in practice, while a state value does. A state value
  persists, so Python detects "this is the report I already applied" by
  comparing the reported order with the canonical one, rather than by
  relying on the value being consumed.

`apply_drag_order` is the pure Python side: it turns the reported titles
into a validated column order, so a stale or partial report can never
corrupt the table.
"""

from __future__ import annotations

# The JS that runs in the bridge component's own scope. It is a plain
# string (not an f-string) so the braces do not need escaping.
BRIDGE_JS = """
export default function(component) {
    const { setStateValue } = component;

    // Find the table whose HEADER CELLS carry the drag listeners, together
    // with the api of the DataTable it belongs to.
    //
    // With scrollX/scrollY on, DataTables renders the visible header in a
    // SEPARATE table inside `.dt-scroll-head`, and that table is NOT the
    // one registered with DataTables (`$.fn.DataTable.tables()` returns the
    // body table). The ColReorder listeners are attached to the scroll-head
    // clone's header cells, so the api must be the one that OWNS that
    // clone.
    //
    // The pairing matters after a Streamlit rerun: the OLD DataTable stays
    // in DataTables' registry, so `$.fn.DataTable.tables()[0]` can be a
    // stale instance while the user is dragging the NEW one. The head
    // clone and its body table live in the same `.dt-scroll` container,
    // so the container identifies the right pair.
    // Build the (head table, api) pairs.
    //
    // The pairing must go body-table -> container -> head table, NEVER
    // head table -> container -> body table. During a Streamlit rerun the
    // container can briefly hold BOTH the old and the new body table, and
    // `container.querySelector(...)` returns the FIRST match - which may be
    // the table that is being torn down. Its title list is the OLD order,
    // and reporting it reverts the user's drag.
    //
    // Iterating the registered DataTables and looking up each one's own
    // head table keeps every pair correct by construction.
    const findPairs = () => {
        const pairs = [];
        try {
            const $ = window.$;
            if (!$ || !$.fn || !$.fn.DataTable || !$.fn.DataTable.tables) { return pairs; }
            const tables = $.fn.DataTable.tables() || [];
            for (const bodyTable of tables) {
                if (!bodyTable.classList || !bodyTable.classList.contains('dataTable')) { continue; }
                let api = null;
                try { api = $(bodyTable).DataTable(); } catch (e) { api = null; }
                if (!api) { continue; }
                const container = bodyTable.closest('.dt-scroll');
                if (!container) { continue; }
                const headTable = container.querySelector('.dt-scroll-headInner table.dataTable');
                if (!headTable || !headTable.querySelector('thead th')) { continue; }
                pairs.push({ headTable: headTable, api: api, bodyTable: bodyTable });
            }
        } catch (e) { /* not ready */ }
        return pairs;
    };

    // Pick the pair the user is actually looking at: a VISIBLE one, and
    // preferably one that is not bound yet.
    const pickPair = () => {
        const pairs = findPairs();
        if (!pairs.length) { return null; }
        const isVisible = (p) => {
            try {
                const r = p.headTable.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
            } catch (e) { return false; }
        };
        const visible = pairs.filter(isVisible);
        const pool = visible.length ? visible : pairs;
        for (const p of pool) {
            if (!p.api.__hermesColReorderBound) { return p; }
        }
        return pool[pool.length - 1];
    };

    // Watch for DataTable instances and bind to each one.
    //
    // The bridge component's JS runs ONCE per page load, but Streamlit
    // recreates the DataTable on every rerun. A one-shot bind would attach
    // to a table that is about to be thrown away, and the drag would then
    // be reported to a dead instance. So this polls continuously and binds
    // to every api instance it has not seen before.
    const watch = () => {
        const pair = pickPair();
        if (!pair) { return false; }
        const headTable = pair.headTable;
        const api = pair.api;
        if (api.__hermesColReorderBound) { return true; }
        api.__hermesColReorderBound = true;
        headTable.__hermesColReorderBound = true;

        api.on('columns-reordered', function () {
            // ColReorder fires 'columns-reordered' on EVERY mouse move
            // during the drag (its internal DOM-move helper triggers it),
            // not just once on drop. Debounce so only the final order is
            // reported.
            //
            // ColReorder also fires the event BEFORE it physically moves
            // the header cells, so the DOM read has to be deferred to the
            // next tick - by then the cells have been moved and the DOM
            // shows the new order.
            clearTimeout(window.__hermesColReorderTimer);
            window.__hermesColReorderTimer = setTimeout(function () {
                let titles = null;
                try {
                    const live = pickPair();
                    const scope = live ? live.headTable : null;
                    if (scope) {
                        titles = [...scope.querySelectorAll('thead th')]
                            .map(th => (th.innerText || '').trim())
                            .filter(t => t.length);
                    }
                } catch (e) { titles = null; }
                if (!titles || !titles.length) {
                    try {
                        const idxs = api.columns().indexes().toArray();
                        titles = idxs.map(function (i) { return api.column(i).title(); });
                    } catch (e) { titles = null; }
                }
                if (titles && titles.length) {
                    // Tag the report with a monotonically increasing sequence
                    // number so Python can tell a fresh report from one it
                    // has already applied.
                    window.__hermesColReorderSeq =
                        (window.__hermesColReorderSeq || 0) + 1;
                    setStateValue('column_order_drag', {
                        seq: window.__hermesColReorderSeq,
                        titles: titles
                    });
                }
            }, 120);
        });
        return true;
    };

    // Poll until the first table appears, then keep watching for new ones.
    // The watch keeps running because Streamlit recreates the DataTable on
    // every rerun; each new api instance needs its own binding.
    const tick = () => {
        watch();
        setTimeout(tick, 250);
    };
    tick();
}
"""


def apply_drag_order(
    reported: object,
    current_order: list[str],
    all_cols: list[str],
) -> list[str]:
    """Merge a drag-reported column order into the canonical column order.

    Parameters
    ----------
    reported:
        The list of column titles the browser reported after a drag, in the
        new VISUAL order. It covers the VISIBLE columns only - hidden
        columns are not rendered, so the browser cannot report them.
    current_order:
        The current canonical order of ALL columns (visible and hidden).
    all_cols:
        Every column name available in the table.

    Returns
    -------
    A new list with the same contents as ``current_order`` but with the
    reported columns placed in the reported order.

    The reported columns keep the SLOTS they already occupied; only the
    columns among them change places. Columns that were not reported (the
    hidden ones) therefore stay exactly where they were, instead of being
    pushed to the end.

    The result is always a permutation of ``current_order`` - a partial or
    stale report can reorder the columns but can never drop or duplicate
    one.
    """
    if not isinstance(reported, list) or not reported:
        return list(current_order)

    # Keep only names we actually know about, and only the first occurrence
    # of each (a duplicated title would otherwise double up a column).
    known = set(current_order)
    picked: list[str] = []
    for name in reported:
        if not isinstance(name, str):
            continue
        if name in known and name not in picked:
            picked.append(name)

    if not picked:
        return list(current_order)

    # The reported list is the FULL visual order of the visible columns.
    # Those visible columns occupy a set of slots in the canonical order
    # (the hidden columns sit in the others). Re-filling those slots with
    # the reported order moves the columns exactly as the user dragged
    # them, and leaves the hidden columns where they were.
    visible = [c for c in current_order if c in set(picked)]
    if visible != picked:
        # The visible set and the reported set disagree (e.g. the visible
        # columns changed since the report was made). Fall back to the
        # reported order as-is for the visible slots.
        picked = picked + [c for c in visible if c not in picked]

    slots = [i for i, c in enumerate(current_order) if c in set(picked)]

    out = list(current_order)
    for slot, name in zip(slots, picked):
        out[slot] = name
    return out
