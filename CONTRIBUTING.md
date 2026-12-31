### Contributing

Contributions are welcome. Whether you're fixing a bug, adding a feature or improving documentation, feel free to open a pull request.

### Getting started

* Fork the repository.

* Clone your fork and create a new branch.

* Install the requirements and set up your environment.

* Make your changes and test them.

* Open a pull request describing what changed and why.

Keep changes focused and follow the existing project structure. Put commands in `cogs`, reusable logic in `services` and database operations in `models`.

### Commit messages

Use the following format for commit messages:

```text
v1.0.1 docs: update installation guide
```

The format is:

```text
vMAJOR.MINOR.PATCH type: description
```

Use one of these types:

| Type     | When to use                                  |
| -------- | -------------------------------------------- |
| feat     | Adding a new feature or command              |
| fix      | Fixing a bug or incorrect behavior           |
| docs     | Documentation changes                        |
| refactor | Restructuring code without changing behavior |
| perf     | Performance improvements                     |
| test     | Adding or updating tests                     |
| chore    | Dependencies, configuration and maintenance  |
| style    | Formatting changes without affecting logic   |

### Versioning

Follow semantic versioning (`MAJOR.MINOR.PATCH`):

* PATCH (`1.0.0` → `1.0.1`): Bug fixes, documentation updates and small maintenance changes.

* MINOR (`1.0.0` → `1.1.0`): New features and commands that maintain backward compatibility.

* MAJOR (`1.0.0` → `2.0.0`): Breaking changes, major rewrites or incompatible configuration changes.

Reset the lower version numbers when increasing a higher one. For example, `1.2.3` becomes `2.0.0` for a major update or `1.3.0` for a minor update.

Use the appropriate version for the change you're committing. Don't increase the version for every small commit; group related changes into a release when appropriate.

### Tags

When releasing a version or tagging a release:
* Create an annotated git tag matching the version format:
  ```bash
  git tag -a v1.2.9 -m "Release v1.2.9"
  ```
* Ensure the tag matches the corresponding version prefix used in commit messages.

### Pull requests

* Explain what your changes do and why they're needed.

* Mention related issues if applicable.

* Test your changes before submitting.

* Keep pull requests focused and avoid unrelated modifications.

* Update documentation when changing commands, configuration or behavior.

Run the test suite before submitting:

```bash
pytest
```

### Code structure

Keep the existing project structure intact:

* `bot/cogs/` — Commands and event handlers.

* `bot/services/` — Reusable application logic.

* `bot/models/` — Database operations and data access.

* `bot/config/` — Configuration and constants.

* `tests/` — Automated tests.

* `docs/` — Guides and documentation.

See [STRUCTURE.md](https://github.com/22-Delux/SuperAlpha-Do/blob/main/STRUCTURE.md) for more information.
