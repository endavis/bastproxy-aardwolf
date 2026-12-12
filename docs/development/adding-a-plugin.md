---
title: Adding a Plugin
description: Where a new or migrated Aardwolf plugin's code, tests and documentation go
audience:
  - contributors
tags:
  - plugin
  - development
---

# Adding a Plugin

Each Aardwolf plugin is a package under `src/aardwolf/<name>/`, discovered by bastproxy through
this project's `bastproxy.plugins` entry point and loaded as `plugins.aardwolf.<name>`. Follow the
existing plugins, `connect` and `a102`, for layout.

## Checklist

- **Code:** `src/aardwolf/<name>/` with its `plugin/` package. A plugin reaches another plugin
  only through bastproxy's API, never by importing it. Shared helpers that are not plugins go in
  `src/aardwolf/_libs/`. A plugin's own event names are built from `self.plugin_id`, with
  `own_event` and `own_events` from `aardwolf._libs.eventu` or, for the event of one of its own
  settings, the decorator template `"ev_{plugin_id}_var_<setting>_modified"`. Its `libs` hold the
  suffixes, descriptions and argument descriptions only, never the plugin's own id; the events of
  other plugins stay literal names. `tests/test_libs_own_plugin_id.py` enforces it.
- **Tests:** add tests under `tests/`. A test file that imports `aardwolf` must be listed in
  `pytest_add_cli_args_test_selection` under `[tool.mutmut]` in `pyproject.toml`, or the mutmut
  configuration test fails. `tests/test_plugin_load.py` loads every plugin package through the
  real bastproxy loader with no further work; see [The load test](#the-load-test).
- **Docs:**
  - add a page `docs/plugins/<name>.md`, laid out like the existing ones: loading, behaviour,
    APIs, events and, for a migrated plugin, a "From the old plugin" table mapping the old APIs and
    events to the new ones;
  - add a row for it to the table in [Plugins](../plugins/index.md);
  - add it to the Plugins section of the `mkdocs.yml` nav.
- **First active:** a plugin that must act once the character is logged in uses bastproxy's
  `@RegisterPluginHook("character_active")` hook rather than its own event handling. See
  [connect](../plugins/connect.md). The hook needs a bastproxy that includes endavis/bastproxy#589,
  so the first plugin that uses it also upgrades the locked bastproxy
  (`uv lock --upgrade-package bastproxy`) in its own PR.

## The load test

`tests/test_plugin_load.py` finds every plugin package under `src/aardwolf/` and, in a child
process, starts the real bastproxy core with a temporary `BASTPROXY_HOME`, default settings, no
listeners, no event loop and no MUD. It loads each plugin through bastproxy's `plugin.load` API,
then unloads it. The test fails when the loader reports a bad plugin, a plugin is not loaded
afterwards, an unload fails, an ERROR is logged, or the loader's plugin list differs from the
packages on disk. The failure message names the plugin and the error text.

A new plugin is covered without any change to the test.

It guards against the fakes in the other tests accepting what the core refuses, as `hunt` did when
it registered a `functools.partial` the real API rejects (#392).

It does not cover behaviour with a live MUD: triggers, GMCP data and commands run against real
output still need a live check.
