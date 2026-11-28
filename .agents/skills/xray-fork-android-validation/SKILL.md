---
name: xray-fork-android-validation
description: Validate an accepted Android-targeted Xray Core artifact, including cross-build, binding symbols, native loading, ABI compatibility, lifecycle, and resource cleanup. Use only after an executable core artifact exists or when the user explicitly requests validation of that core artifact. Do not use for docs-only work, host-only Go changes, or downstream application behavior.
---

# Verify the accepted Android artifact

Use the accepted Android artifact or the explicitly requested artifact
validation. Establish its source SHA, file hash, build tools, target ABI,
Android API floor, binding and actual consumer. Select only the gates needed
for that artifact. Use guarded host commands for file and symbol checks. Run
load and behavior checks through the declared consumer on the real device
or AVD. Use the build reference in `xray-runtime-qualification` if you need
the ABI/toolchain qualification procedure.

Example: an arm64 library may have the expected machine architecture and
declared symbol while its consumer still fails to load it because of an
unavailable dependency. Record architecture and symbol checks as executed;
the Android load stays failed until that consumer succeeds. Match the
deployed artifact hash to the file checked on the host.

When reached by the change, exercise startup, cancellation, release and
restart. Report which owner closes a socket or binding and when it returns
to baseline. Check packet handling and platform socket/protect ownership
through the actual path when those boundaries change. Give exact commands,
artifact hash, device/AVD, consumer and workload. State host, cross-build,
artifact, binding, device, network, performance and release results separately.
If the required artifact or device is missing, report the unavailable gate.
