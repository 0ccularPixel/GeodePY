# 6.3 Compatibility and optional dependencies

Optional dependencies allow a mod to run without an integration package. Use is_mod_loaded before calling optional functionality, then check the concrete UI node, event or capability that your code needs.

For compatibility across game versions, use versioned NodeIDs and SDK bindings. A class or method name is not enough to establish a callable signature; verify its exact declaration in the target SDK.

Keep dependency versions explicit when relying on APIs that may change. Document fallback behavior when an optional integration is absent.