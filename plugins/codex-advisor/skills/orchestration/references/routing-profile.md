# Routing profile

The native-entry dials are anchored to `gpt-6-luna`.

Notation: `model[a*, b]`. Every listed effort is allowed and `*` marks the
default. The caller passes the effort on every spawn.

- `ca_explorer` gpt-6-luna[xhigh*, max]
- `ca_advisor` pins no model and no effort. It runs the primary's model and
  effort; a spawn may raise the effort but not lower it.

Effort order: low < medium < high < xhigh < max.

Host modes compare at their underlying effort:

| Host effort | Comparison effort |
|---|---|
| `ultra` | `xhigh` |
