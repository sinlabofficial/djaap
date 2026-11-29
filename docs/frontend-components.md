# Shared dashboard components

The partials in [`frontend/layouts/_components.html`](../frontend/layouts/_components.html)
accept presentation data only. Keep queries, permission checks, and writes in
the Django view, selector, or service that owns them. Use Tailwind's semantic
tokens for styling, HTMX for server requests, and Alpine.js for local state.

| Use | Partials |
| --- | --- |
| Actions and form fields | `button`, `icon_button`, `input`, `textarea`, `select`, `checkbox`, `form_field` |
| Content and status | `card`, `badge`, `alert`, `toast` |
| Overlays | `modal`, `confirm_dialog`, `drawer`, `responsive_modal`, `mobile_sheet` |
| Collections and loading | `table`, `responsive_table`, `data_list`, `pagination`, `empty_state`, `loading_state`, `skeleton` |
| Mobile form controls | `sticky_form_actions` |

Use the partial parameters for labels, variants, errors, and disabled states.
Follow WCAG 2.2 AA, and use 44px touch targets for mobile controls. Verify that
keyboard focus is visible, inputs have labels and associated errors, and
dialogs trap focus and return it to the trigger when they close. Check both
full-page and HTMX fragment responses when a control updates server state.

See [ADR 0006](adr/0006-dashboard-shells-and-reusable-ui-components.md) for
shell ownership and fallback behavior.
