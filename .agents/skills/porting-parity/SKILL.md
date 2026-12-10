---
name: porting-parity
description: Use when porting a plugin from the original MUSHclient plugin set or changing a port to match the original: read the original plugin file rather than a summary, keep every difference approved in the parity table, test each original branch, and run an independent parity review.
---

Skill: port-plugin

Self-check before writing or changing a port of an original plugin:

1. Is this a port of an original plugin? If not, this rule does not apply.
2. Did I read the original plugin file itself, including the helpers it calls,
   rather than a summary of it? Dynamic SQL, string building and Lua truthiness
   (`0` and `""` are truthy) are where summaries lose behaviour.
3. Is every difference from the original (changed, missing or added) in the
   parity table with the owner's approval? An unflagged "improvement" is a
   difference.
4. Does each original branch have its own test, named after it, with input
   shaped like real MUD output rather than derived from the same summary?
5. Did an independent parity review run, given only the original and the port,
   with its list of differences in the PR body, each item approved or fixed?

Observed failures: endavis/bastproxy-bastaard#13, endavis/bastproxy-bastaard#16
