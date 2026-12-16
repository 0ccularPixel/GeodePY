# 7.1 Command-line reference

Common commands:

~~~powershell
geodepy doctor
geodepy new
geodepy compile .
geodepy resolve .
geodepy build .
geodepy test .
geodepy run .
geodepy apis
geodepy deps
geodepy node-ids --search checkpoint
geodepy scan-sdk C:/GeodeSDK --clang
~~~

Use geodepy geode ... to pass an operation directly to the official Geode CLI. Use --file to select a Python entrypoint. The build and test commands accept Ninja selection options.

---

| [Prev Page](index.md) | 7.1 - CLI | [Next Page](02-build-control-center.md) |
|:---|:---:|---:|
