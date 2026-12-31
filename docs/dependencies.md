# Dependencies

Every dependency, with what it's for and its licence. A PR that adds, removes or replaces a dependency updates this file. CI's licence check is the final word on licences. This list says why each dependency is here.

## Apple

| Package | Used in | For | Licence |
|---|---|---|---|
| (none yet) | | | |

## Android

| Library | Used in | For | Licence |
|---|---|---|---|
| kotlinx-serialization-json | `:core` tests | reading test case JSON | Apache-2.0 |
| JUnit | tests | test runner | EPL-2.0 (test only, not shipped) |

## Tools (Python, development only)

| Package | For | Licence |
|---|---|---|
| typer | the `mb` command line | MIT |
| ruamel.yaml | reading and writing `spec/` YAML without losing comments | MIT |
| ruff, pyright, pytest | lint, types, tests | MIT, MIT, MIT |
| hypothesis | random inputs in tests | MPL-2.0 |

Test-only and tooling dependencies never ship in the apps. EPL-2.0 (JUnit) is allowed for test-only use. The licence check only applies its permissive-only rule to shipped dependencies.
