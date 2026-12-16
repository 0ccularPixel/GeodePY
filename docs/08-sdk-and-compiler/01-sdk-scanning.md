# 8.1 SDK and header scanning

The lightweight SDKScanner provides a quick regex inventory. ClangASTScanner parses selected public headers using Clang's JSON AST mode.

~~~powershell
geodepy scan-sdk C:/GeodeSDK --clang --max-headers 250 --output .geodepy/sdk-clang-index.json
~~~

Set --max-headers 0 to attempt all discovered public headers. Some headers may still require additional compiler arguments. A failed header parse is recorded in the JSON report; the scanner is not a complete semantic model of all platform configurations.

---

| [Prev Page](index.md) | 8.1 - SDK Scanning | [Next Page](02-compiler-pipeline.md) |
|:---|:---:|---:|
