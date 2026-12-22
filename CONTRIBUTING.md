# Contributing

Thanks for helping! The most useful things are real cases from the bench.

## Add a panic to the database
The easiest way: open the log in the app and press **Suggest for the database**. The app removes the serial number, IMEI, UDID, email and paths, shows exactly what will be sent and opens a GitHub issue.

You can also [open an issue by hand](https://github.com/mr1garik/ios-panic-reader/issues/new/choose). Most helpful: the panic text, the model and iOS, and **what part actually turned out to be faulty** after the repair.

## Report a bug
In the app: **About → Report a problem**. It attaches the version, system and error log without personal data.

## Translations
The app is in Russian, English and Ukrainian. Strings live in `app/translations.json`, keyed by the Russian text. Fixes to wording are welcome as a pull request or an issue.

## Code
Running from source, building, tests and the database format: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) (in Russian). Run `python -m pytest -q tests` before sending a pull request.

By contributing you agree that your contribution is released under the [MIT License](LICENSE).
