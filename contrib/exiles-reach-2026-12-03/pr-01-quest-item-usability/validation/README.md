# Quest-item codec validation

`fixtures-sanitized.bin` contains 133 captured protocol structures plus 9 synthetic packing cases and 21 malformed/truncated cases. Every observed target and item GUID was replaced by a synthetic unrelated identity. Packed GUID zero-byte masks, array order, counts, usability bits and payload lengths were retained. No authentication packets, raw capture files, player names or original GUIDs are included.

The golden comparison is exact against the sanitized expected payload. It is not described as byte-for-byte reproduction of the original private GUID values. Every captured response has one item; multi-item behavior is exercised only by independent synthetic encodings.

`harness.cpp` compiles the actual production `QueryQuestItemUsability::Read()` and `QuestItemUsabilityResponse::Write()`, `ByteBuffer.cpp`, packet support and the two verbatim production ObjectGuid stream operators. It does not replace the packet implementation with a test implementation.

The validation scripts stage source files from an explicit checkout path. The container runner uses an existing compiler image, `--network none`, no host bind mounts and no game-data/database volume. These scripts are reviewer validation attachments, not a proposed new test-framework dependency for TrinityCore.

During preparation this harness was compiled and passed against the isolated candidate on current master `2ce3ec2216f642850f1aa6c9a7a93c99f07666e9`. See `codec-validation-result.txt` and `source-manifest-public.json`. The source manifest records only repository-relative paths and SHA-256 hashes. The preparation also rebuilt the dependent core/script sources and linked `worldserver` in the existing configured builder; this was separate from the historical local validation.

To rerun against a changed checkout, use `python3 run_validation.py PATH_TO_CHECKOUT --image CONFIGURED_COMPILER_IMAGE`. The image must contain the matching configured `/build` and `/src/TrinityCore`; the runner uses its compiler command and creates only an ephemeral validation container. After a rebase, regenerate `source-manifest.json` and compare source hashes before recording the new results. Keep the original captures private.

For eventual native test-framework integration, move the captured single-item structures and independently encoded boundary cases into the repository's chosen packet-test target. Keep calls to the actual production reader/writer and GUID operators, replace the container-specific compile-command extraction with that target's ordinary linkage, and add gameplay predicate tests separately. A Retail response with multiple items is still needed to independently confirm the inferred multi-item wire ordering.

Expected successful result:

```text
PASS Retail golden pairs=133 synthetic packing cases=9 rejected malformed/truncated=21
```
