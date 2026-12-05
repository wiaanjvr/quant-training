# The fact-sheet extractor

## Briefing

Camille needs a fact-sheet extractor that returns validated fields, proves held-out accuracy with uncertainty and stays under Eleanor’s cost and latency budget.

## Part 1: extraction

Use a schema that defines field names, types and constraints. Pydantic validation turns a malformed document into an explicit failure. A successful extraction is machine-readable and does not silently invent missing values.

## Part 2: evaluation

Build predictions and references into a paired held-out set. Report exact counts, accuracy and an uncertainty interval. A fixed seed makes the comparison reproducible, but the sample size still governs uncertainty.

## Part 3: economics

Multiply document count by per-document cost and compare it with the approval ceiling. Compare measured latency with the service budget. Routing must choose the cheapest model that passes the measured thresholds.

This boss uses only deterministic functions and controlled library code. It does not make network calls or rely on an external model.
