# Web and SQL checks informed by W3Schools

Use the applicable checks for websites, staff dashboards, embedded web views
and their data access layers. W3Schools provides educational references.
Use the project's contracts and applicable specifications for formal requirements.
The examples below are review scenarios. Adapt them to the supported platforms.

During read-only review, inspect code and existing evidence. Run interaction
checks only in an authorized test environment with synthetic data. Record
untested scenarios as gaps. Keep client records and source out of online editors.

## HTML, semantics and forms

- Check the rendered document's title, language, direction, headings and main
  landmarks. In Next.js inspect the layout and generated metadata. In JSX
  account for framework conventions such as `htmlFor` and component casing.
- Verify that navigation links have destinations and actions have operable
  buttons. Check that icon-only actions have useful accessible names.
- Open the same form twice on a page. Activate each visible label and confirm
  focus reaches its own input. Check unique IDs, input types, intended submit
  behavior, required fields and accessible error associations. In a native
  form check submitted field names. For controlled inputs trace the payload.
- Check that informative images convey their purpose through text alternatives,
  decorative images stay quiet and image dimensions reserve stable space.

[HTML style guide](https://www.w3schools.com/html/html5_syntax.asp) ·
[Semantic elements](https://www.w3schools.com/html/html5_semantic_elements.asp) ·
[Forms](https://www.w3schools.com/html/html_forms.asp) ·
[Image alternatives](https://www.w3schools.com/accessibility/accessibility_meaningful_images.php)

## Keyboard, focus and readability

- Navigate a representative task with Tab and Shift+Tab. Open a modal with the
  keyboard, check visible focus, navigate its controls, dismiss it and verify
  focus returns to a sensible element. Repeat after a validation error.
- Confirm labels and errors are announced in context. Supply a keyboard path
  for drag actions. Verify the status of pending, completed and rejected tasks
  can be understood without color.
- Measure text and control contrast against the actual background in light
  and dark themes, including focus and error states. Record the measured ratio,
  element and applicable criterion before reporting a contrast failure.

[Keyboard access](https://www.w3schools.com/accessibility/accessibility_keyboard_assistive_technology.php) ·
[Visible focus](https://www.w3schools.com/accessibility/accessibility_visual_focus.php) ·
[Contrast](https://www.w3schools.com/accessibility/accessibility_color_contrast.php) ·
[Form errors](https://www.w3schools.com/accessibility/accessibility_errors.php)

## CSS, responsive layout and Arabic

- Inspect viewport configuration, computed styles, flexible sizing and media
  queries. Test around actual breakpoints and sample widths such as 320, 390
  and 768 CSS pixels. Repeat with zoom and an open software keyboard.
- Switch between Arabic RTL and English LTR. Try a long company name, date,
  mixed-script invoice reference and phone number. Check reading order,
  label wrapping, field alignment and reachability of the last action.
- Check for unintended page scrolling, clipped text and overlays covering
  controls. A wide table can have its own scroll area. Verify access to both
  ends and avoid hiding overflow to mask lost content.

[Viewport](https://www.w3schools.com/css/css_rwd_viewport.asp) ·
[Media queries](https://www.w3schools.com/css/css_rwd_mediaqueries.asp) ·
[Text direction](https://www.w3schools.com/tags/att_global_dir.asp) ·
[Page zoom](https://www.w3schools.com/accessibility/accessibility_page_zoom.php)

## JavaScript, DOM and performance

- Trace conversions of dates, numbers, missing values and identifiers. Exercise
  zero, blank and absent inputs. Confirm comparisons respect the domain types.
- Check unnecessary global state, duplicated event listeners, repeated layout
  reads and work inside frequent handlers. In React inspect effect cleanup,
  stable list identity and state updates after a route or account change.
- Repeat the same search or navigation with delayed responses. Count requests,
  renders and visible updates in a comparable trace. Verify the latest result
  wins. Recommend reducing work or deferring scripts only with supporting
  evidence. Distinguish browser timing from API and database timing.

[JavaScript practices](https://www.w3schools.com/js/js_best_practices.asp) ·
[DOM](https://www.w3schools.com/js/js_htmldom.asp) ·
[JavaScript performance](https://www.w3schools.com/js/js_performance.asp)

## SQL parameters

- Follow filter values through the ORM or database driver. Verify parameter
  binding for values and an explicit map of allowed dynamic column names or
  sort directions. Inspect actual command construction before drawing conclusions.
- On an isolated fixture use an ordinary name containing an apostrophe. Confirm
  the value is bound separately, the expected row is returned and branch and
  company boundaries hold. Keep parameter values out of shared traces.

[Parameterized queries](https://www.w3schools.com/sql/sql_parameterized_queries.asp) ·
[Prepared statements](https://www.w3schools.com/sql/sql_prepared_statements.asp)

## Reporting

Attach affected route, locale, test conditions, evidence and acceptance check
to the existing finding ID when the cause matches. Separate style suggestions
from confirmed defects. Formatting preferences alone add no bugs to the count.
Report only measured improvements and identify which checks still need execution.
