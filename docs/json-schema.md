# JSON output schema — `scripts/inspect_apk.py --json`

Machine-readable Phase 1 inspection, so another agent (or a CI step)
can parse the report instead of scraping text.

```bash
python3 scripts/inspect_apk.py app.apk --json > inspection.json
```

## Fields

| Field | Type | Meaning |
|---|---|---|
| `file` | string | APK file name |
| `size_bytes` | int | APK size |
| `sha256` | string | SHA-256 of the APK file |
| `entry_count` | int | Zip entries in the APK |
| `package` | string\|null | `package` from the manifest |
| `version_code` / `version_name` | int\|string\|null | Manifest version |
| `min_sdk` / `target_sdk` / `max_sdk` | int\|null | `uses-sdk` values |
| `permissions` | string[] | Sorted unique `uses-permission` names |
| `features` | object[] | `{name, required}` from `uses-feature` |
| `components` | object | `activity` / `activity-alias` / `service` / `receiver` / `provider` → list of `{name, exported, has_intent_filter, exported_source}` |
| `exported_components` | object[] | Flat `{type, name}` list of exported components |
| `native_libs` | object | ABI → list of `{name, size_bytes}` |
| `dex_files` | object[] | `{name, size_bytes}` per `.dex` |
| `resources_arsc` | object\|null | `{size_bytes, stored_uncompressed}` — `stored_uncompressed` must be `true` for a valid install |
| `signing.v1_jar_entries` | string[] | `META-INF/*.RSA/.SF/...` (v1 JAR signing) |
| `signing.v2_v3_block_note` | string | Reminder: the v2/v3 APK Signing Block is not in the zip listing; verify with `apksigner` |

`exported_source` is `"explicit"` when the manifest sets
`android:exported`, or `"inferred-from-intent-filter"` for the
pre-Android-12 default. Treat inferred exports as audit findings.

## Stability

Fields are additive-only within a major version: new fields may appear,
existing fields keep their meaning. Consumers should ignore unknown
fields. Exit code `2` means the file was not a readable APK — no JSON
is printed in that case.
