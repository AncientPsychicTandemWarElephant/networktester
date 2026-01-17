# WinTestLab Plan DSL 1.0

A compact JSON format for remote test plans executed by WinTestLab v2.

## Structure

{
  "name": "Optional plan name",
  "timeout_ms": 60000,
  "steps": [ { "action": "..." }, ... ]
}

Variables can be defined and referenced as `{{var_name}}` inside strings.

## Actions

- navigate: { url, wait_until?="networkidle", timeout_ms? }
- wait_for_selector: { selector, state?="visible", timeout_ms? }
- wait_for_function: { script, timeout_ms? }
- wait_network_idle: { timeout_ms? }
- wait_timeout: { ms }
- click: { selector, timeout_ms? }
- click_text: { text, exact?=false, timeout_ms? }
- click_role: { role, name?, timeout_ms? }
- type: { selector, text, timeout_ms? }
- press: { selector, key, timeout_ms? }
- hover: { selector, timeout_ms? }
- drag_and_drop: { from, to, timeout_ms? }
- drag_by_offset: { selector, dx, dy, timeout_ms? }
- select_option: { selector, value|label|index, timeout_ms? }
- check: { selector, timeout_ms? }
- uncheck: { selector, timeout_ms? }
- focus: { selector }
- blur: { selector }
- evaluate_js: { script, store? }  // store result into a variable name
- eval_to_var: { name, script }
- set_var: { name, value }
- screenshot: { label?="shot" }

## Assertions

- assert_text: { selector, text, timeout_ms? }
- assert_text_equals: { selector, text, timeout_ms? }
- assert_visible: { selector }
- assert_hidden: { selector }
- assert_enabled: { selector }
- assert_disabled: { selector }
- assert_count: { selector, count }
- assert_eval_true: { script }

## Retry

Steps may include an optional retry policy:

{ "action": "click", "selector": "#save", "retry": { "max_retries": 2, "backoff_ms": 500 } }

## Example

{
  "name": "Card CRUD",
  "timeout_ms": 90000,
  "steps": [
    { "action": "navigate", "url": "http://10.0.0.26:4004/tech-tree-from-working-latest.html" },
    { "action": "wait_for_selector", "selector": "svg" },
    { "action": "click_text", "text": "Add Card" },
    { "action": "type", "selector": "input[name=name]", "text": "{{card_name}}" },
    { "action": "click_role", "role": "button", "name": "Save" },
    { "action": "assert_text", "selector": "body", "text": "{{card_name}}" }
  ]
}

