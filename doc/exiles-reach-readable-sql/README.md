# Readable SQL text literals

Six existing Exile's Reach PR migrations replace UTF-8 text hex expressions with readable literals. The source text, client tokens, comparison guards, rates and data bindings are retained. Backslashes and control bytes use CHAR/CONCAT; apostrophes are doubled. Actual binary values are outside this conversion.

verification.json maps old and readable source hashes and records the native MySQL literal metadata and migration-state equivalence checks. The source database was read only; all 24 temporary schemas were removed. Full literal matrices remain local because the compact public record is sufficient for the per-file source mapping.
