# JSON output schema — `scripts/inspect_apk.py --json`

Machine-readable Phase 1 inspection, so another agent (or a CI step)
can parse the report instead of scraping text.

```bash
python3 scripts/inspect_apk.py app.apk --json > inspection.json
```

## Fields

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | int | Version of this JSON schema (currently `2`). Check it before parsing; a different version may change field meanings |
| `file` | string | APK file name |
| `size_bytes` | int | APK size |
| `sha256` | string | SHA-256 of the APK file |
| `entry_count` | int | Zip entries in the APK |
| `package` | string\|null | `package` from the manifest |
| `version_code` / `version_code_major` / `version_code_full` | int\|null | Manifest version code (major/full for long version codes) |
| `version_name` | string\|null | Manifest version name |
| `compile_sdk` / `compile_sdk_codename` | int\|string\|null | `compileSdkVersion` values |
| `min_sdk` / `target_sdk` / `max_sdk` | int\|null | `uses-sdk` values |
| `permissions` | string[] | Sorted unique `uses-permission` names |
| `permission_details` | object[] | `{name, max_sdk_version, sdk23_only}` per permission declaration |
| `features` | object[] | `{name, required}` from `uses-feature` |
| `components` | object | `activity` / `activity-alias` / `service` / `receiver` / `provider` → list of `{name, exported, permission, has_intent_filter, exported_source, exported_warning}` (providers also `authorities`/`read_permission`/`write_permission`; aliases also `target_activity`) |
| `exported_components` | object[] | Flat `{type, name}` list of components whose resolved `exported` is `true` |
| `native_libs` | object | ABI → list of `{name, size_bytes}` |
| `dex_files` | object[] | `{name, size_bytes}` per root `classes*.dex` |
| `other_dex_files` | object[] | `{name, size_bytes}` per `.dex` outside the root `classes*.dex` layout |
| `total_uncompressed_bytes` | int | Sum of uncompressed zip entry sizes |
| `resources_arsc` | object\|null | `{size_bytes, stored_uncompressed}` — `stored_uncompressed` must be `true` for a valid install |
| `duplicate_entries` | string[] | Zip entry names that appear more than once (empty when none) |
| `warnings` | string[] | Audit warnings — unspecified `exported`, duplicate entries, truncated/capped listings. Empty does not mean "safe", it means no warning fired |
| `signing.verified` | bool | `false` unless `apksigner verify` was actually run and succeeded (see below) |
| `signing.verified_by` | string\|null | `"apksigner"` when verified, else `null` |
| `signing.signing_block_present` / `signing.schemes_present` / `signing.signing_block_ids` | bool / string[] / string[] | APK Signing Block presence and scheme IDs parsed from the file — presence is not verification |
| `signing.debug_cert_suspected` | bool | Signing cert looks like the Android debug certificate |
| `signing.apksigner` | object | Present only when apksigner was run: its result (verified, schemes, cert info/error) |
| `signing.v1_jar_entries` | string[] | `META-INF/*.RSA/.SF/...` (v1 JAR signing) |
| `signing.v2_v3_block_note` | string | Reminder: the v2/v3 APK Signing Block is not in the zip listing; verify with `apksigner` |

## `exported` can be `null` — unknown is reported, not guessed

`exported_source` says how `exported` was resolved:

- `"explicit"` — the manifest sets `android:exported`; that value wins.
- `"missing-required-exported"` — intent-filter present, no
  `android:exported`, `target_sdk >= 31`: Android 12+ refuses to
  install this. `exported` is `null` **plus** a `warnings` entry —
  the state is unknown, not inferred.
- `"unknown-target-sdk"` — provider with no `android:exported` and no
  known target SDK (provider default depends on it): `exported` is
  `null` plus a warning.
- `"provider-default-by-target-sdk"` — provider default applied
  (`true` only when target SDK < 17).
- `"inferred-from-intent-filter"` — pre-Android-12 default applied
  (intent-filter ⇒ exported); a warning is added when target SDK is
  unknown.
- `"inferred-no-intent-filter"` — no intent-filter ⇒ not exported.

Treat every `null` (and every `exported_warning`) as an audit finding.
Absence from `exported_components` is not proof a component is
unexported when its `exported` is `null`.

## Duplicate entries

`duplicate_entries` lists zip entry names present more than once, with
a matching `warnings` entry. Which copy a given parser/installer reads
is ambiguous, so treat the whole inspection as suspect until the
duplicates are explained — do not silently trust the first copy.

## Signing: presence is not verification

`signing.verified` starts `false` and is only ever `true` when
`apksigner verify` was actually run and succeeded (`verified_by:
"apksigner"`; disable with `--no-apksigner` or
`INSPECT_APK_NO_APKSIGNER=1`). The APK Signing Block is parsed for
presence/schemes (`signing_block_present`, `schemes_present`), but
presence of v1 JAR entries or a signing block says nothing about
signature validity or signer identity. Never make a signer claim from
presence alone.

## Bounded processing

The APK is untrusted input, so processing is capped (defaults;
override by flag or env var):

| Cap | Default | Flag / env |
|---|---|---|
| APK size | 1 GiB | `--max-apk-size` / `INSPECT_APK_MAX_SIZE` |
| Zip entries | 100,000 | `--max-entries` / `INSPECT_APK_MAX_ENTRIES` |
| Decompressed manifest | 64 MiB | `--max-manifest-size` / `INSPECT_APK_MAX_MANIFEST_SIZE` |

String-pool, element, and attribute counts are capped internally too.
An APK over a cap is rejected with exit code `2` and **no JSON is
printed** — there is no partial-output mode. Raise a cap only for an
APK you trust, and say so in the report.

## Stability

Fields are additive-only within a `schema_version`: new fields may
appear, existing fields keep their meaning. Consumers should ignore
unknown fields and check `schema_version` before parsing. Exit code
`2` means the file was not a readable APK (or exceeded a processing
cap) — no JSON is printed in that case.
