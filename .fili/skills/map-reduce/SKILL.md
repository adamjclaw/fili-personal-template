---
name: map-reduce
description: Use when the user explicitly requests a bounded local model map-reduce across a collection of independent text items with source-linked synthesis.
---

# Map-reduce

Use this method for collections where each item can answer the same question independently and every synthesized finding needs a traceable source. Decide the scope and sampling approach before preparing the collection. Preserve stable item identifiers. Review the text and approve exactly what each CLI may process, including any remote processing it performs.

## Run

Activate the signed method in the customer harness. Use Python 3.12 on macOS or Linux and customer-configured mapper and reducer adapters. Provide each command as a JSON argument array starting with an absolute executable path. Each call runs with your account's process privileges in a fresh temporary directory with an isolated home and minimal environment. Use trusted adapters with fresh sessions and configure provider access explicitly.

```sh
fili-helper skill-run map-reduce \
  --allow-mapper '["/absolute/path/map-adapter"]' \
  --allow-reducer '["/absolute/path/reduce-adapter"]' < collection.json
```

Input is one UTF-8 object with `question` and `items`. Include two to sixteen objects with unique `id` and `text`. IDs use letters, digits, periods, underscores, or hyphens, start with a letter or digit, and have at most 64 characters. Keep the entire input within 256 KiB, the question within 2,000 characters, and each text within 12,000 characters.

Adapters read the runner's UTF-8 JSON request on stdin and return one JSON object on stdout with the requested fields. Send diagnostic logs outside stdout. A mapper sees the shared question and one item and returns its exact ID and up to four pairs of `claim` and literal `quote`. Use an empty findings array when an item supplies no relevant evidence. The reducer sees the question and validated maps. It returns findings with references to map entries using the item ID and one-based finding number, plus a limitations array. The request contains the exact response shape and limits. The runner rejects invalid output, invented quotes and references, and oversized input or responses. It emits the validated maps and synthesis together only after all stages succeed.

## Interpret

Read the supporting quotes before relying on a synthesized claim. A correct reference shows where to look. Check that the quote actually supports the claim and that the item selection supports any broader conclusion. Preserve disagreement between items and identify gaps caused by the sampling or the limits of the map summaries.

When the input exceeds the bounds, agree on a defensible sample or use separately authorized batches with distinct IDs and explicitly review cross-batch coverage. Use Parallax when several independent reviewers should assess the same brief.
