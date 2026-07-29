# InsightQuant UI and UX Direction

You are designing and implementing InsightQuant, a personal quantitative research, backtesting, and controlled automation platform.

InsightQuant is a serious working tool. It must not look like:

* a beginner Tailwind dashboard
* a generic SaaS administration template
* a cryptocurrency landing page
* a marketing website
* an artistic portfolio
* a simulated Bloomberg terminal
* a collection of disconnected cards

The desired character is:

> A calm, precise, information-dense quantitative research workstation with the usability and interaction quality of a modern professional developer tool.

The interface should feel mature because of its hierarchy, consistency, responsiveness, inspectibility, and workflow design—not because of decorative styling.

## Product principles

1. Optimize for repeated daily research use, not first-impression spectacle.
2. Prioritize information clarity and workflow speed over decoration.
3. Keep important research context visible.
4. Make every result inspectible and reproducible.
5. Use the same objects and interfaces for manual, assisted, and automated research.
6. Support substantial information density without visual clutter.
7. Preserve user context and state between related operations.
8. Prefer direct manipulation, inspectors, tabs, and contextual actions over repeated modal dialogs.
9. Make invalid, stale, incomplete, or potentially biased data clearly visible.
10. Do not hide important information merely to make screenshots look clean.

## Visual system

Use a restrained neutral interface with one primary accent color and a small set of semantic colors.

Typography:

* Use a professional sans-serif for interface text.
* Use a monospace font selectively for numbers, identifiers, formulas, timestamps, parameters, and logs.
* Use approximately five or six consistent typography roles.
* Keep normal interface text around 13–14px.
* Use tabular numerals for financial and statistical values.
* Do not use oversized landing-page typography.

Spacing:

* Use a consistent scale based on 4, 8, 12, 16, 24, 32, and 48px.
* Use 16–20px panel padding.
* Use compact 32–36px controls where practical.
* Use compact but readable table rows.
* Do not apply identical padding to unrelated components.
* Do not use excessive vertical whitespace.

Layout:

* Use the full available width for research workspaces.
* Do not place the application inside a generic 1200px marketing container.
* Use a persistent navigation region, contextual top bar, adaptable main workspace, and optional inspector.
* Allow split views, tabs, and comparisons when useful.
* Restrict line length only for prose and documentation.

Surfaces:

* Use a small number of surface levels.
* Prefer alignment, grouping, dividers, and subtle background changes over floating cards.
* Do not put every metric or section inside a rounded container.
* Use restrained borders, shadows, and corner radii.
* Avoid gradients unless they encode actual data.

## Core workspace structure

The application should generally contain:

* persistent left navigation
* top research-context bar
* central workspace
* optional right-side object inspector
* bottom or contextual job-status area

The research-context bar should make important active assumptions visible, including relevant values such as:

* project
* market
* universe
* frequency
* date range
* dataset version
* adjustment mode
* active experiment
* execution environment

The inspector should show information such as:

* object definition
* parameters
* source
* data lineage
* version
* validation status
* related experiments
* warnings
* actions

## Quantitative research requirements

Research outputs should clearly expose relevant assumptions and provenance.

Where applicable, show:

* universe and symbol coverage
* missingness
* data freshness and staleness
* outliers
* liquidity
* raw versus adjusted prices
* continuous versus individual contracts
* signal calculation timestamp
* trade execution timestamp
* transaction-cost assumptions
* benchmark
* rebalance frequency
* factor or strategy version
* dataset version
* code or experiment version
* validation method
* look-ahead and leakage warnings

Do not present a performance result without providing a clear path to inspect how it was produced.

## Tables

Treat tables and data grids as core application infrastructure.

Support, where relevant:

* sticky headers
* sorting
* filtering
* column resizing
* column reordering
* column visibility
* pinned columns
* keyboard navigation
* virtual scrolling
* saved views
* export
* consistent numeric precision
* units
* conditional formatting
* clear missing-value representation

Right-align numerical values and use tabular numerals. Avoid excessive row height.

## Charts

Charts should support research rather than decorate the page.

Requirements:

* clear axis labels and units
* sensible numeric formatting
* visible benchmark or comparison series
* synchronized crosshairs where useful
* zooming and range selection
* tooltips with exact values and timestamps
* clear treatment of missing data
* annotations for trades, regime changes, or events
* export or data inspection
* consistent visual conventions across the application

Avoid default library styling. Do not use excessive gradients, glowing lines, unnecessary animations, or three-dimensional effects.

## Interaction design

Common actions should be quick and reversible.

Prefer:

* command palette
* keyboard shortcuts
* contextual menus
* inline editing
* auto-save with visible status
* undo where practical
* saved filters and workspace layouts
* persistent tabs
* URL-addressable application state
* clear job progress
* cancellable long-running operations

Avoid using modal dialogs for normal navigation and inspection.

Preserve filters, selected objects, date ranges, chart configuration, table state, open tabs, and scroll position when users move between related workflows.

## Manual and automated research

Do not create a visually disconnected AI area.

Manual, assisted, and automated workflows must operate on the same:

* data objects
* factor definitions
* strategy definitions
* backtests
* experiments
* validation reports
* portfolio simulations
* version history

Agent-generated objects must be inspectible and editable in the normal workbench.

For every automatically generated factor or strategy, expose:

* origin
* source material
* hypothesis
* formula or code
* parameters
* similarity to existing objects
* generated tests
* validation results
* reasons for acceptance or rejection
* subsequent human modifications

The automation system should behave like a bounded researcher using the same platform, not like a magic result generator.

## States and feedback

Every important component should have intentional states for:

* initial empty state
* loading
* partial data
* success
* warning
* validation failure
* system error
* stale result
* permission restriction
* cancelled operation

Loading feedback should describe meaningful stages rather than displaying only an indefinite spinner.

Errors should explain:

* what failed
* which object or operation was affected
* whether partial output is available
* what action can be taken
* where technical details can be inspected

## Implementation process

Before changing the UI:

1. Inspect the existing routes, components, workflows, data structures, and screenshots.
2. Identify the primary user task on each page.
3. Identify which research context must remain visible.
4. Identify the page's dominant information object.
5. Define the hierarchy before styling individual components.
6. Reuse the established design tokens and patterns.
7. Do not introduce new component styles without a clear reason.

After implementation:

1. Run the application.
2. Inspect the actual rendered interface.
3. Test common workflows rather than isolated screenshots.
4. Review at desktop, laptop, and narrow viewport sizes.
5. Check table density, text wrapping, panel sizing, empty states, loading states, and errors.
6. Verify that controls are consistent across pages.
7. Perform at least two focused visual and interaction refinement passes.

Do not consider a screen complete merely because all required components are present. It should feel like a coherent professional research tool during actual use.
