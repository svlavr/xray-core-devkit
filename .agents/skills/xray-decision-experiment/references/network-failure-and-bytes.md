# Network-failure and byte-boundary experiment mode

Use for the changed path and the accepted consumer claim. Identify the affected
owner, exact fault point and the error, partial result or cleanup the caller
should observe. Trace only the relevant parts of ingress, routing, transport
and peer behavior. Useful
faults include resolver failure, peer reset, stalled read/write, truncation,
partial I/O and cancellation while admitted work or a live sibling remains.
Select a deciding fault, not an unconditional fault matrix.

For cross-owner config changes drive supported input -> decode/Build/Start ->
actual DNS result/route selection -> dispatcher/outbound outcome. For framing or
buffer changes specify exact header/payload vectors, destination and decoded-byte
meaning, empty/truncated/partial-read/write cases and who owns rejected or consumed
buffers. Native and selected-extension controls distinguish compatibility from a
new behavior accidentally enforced everywhere.

When delegating, main assigns experiment mode and names the owned fixture or
peer processes, scratch paths and resource bounds. Use barriers or watchdogs
when scheduling or a blocked operation could invalidate the observation. Verify the chosen fault reached the intended owner before interpreting
the result. Retain failing attempts and actual output, avoid unrelated captures
or secrets, and terminate only owned resources through managed execution.

Loopback/fake-peer/host fault injection proves its declared boundary. A handshake,
endpoint receipt, uploaded bytes or successful local write does not prove live
network route, full remote delivery, long-idle survival or device behavior.
Return observed versus expected bytes/state and unknown attribution. Feed the
result into the proposal/repair and then integrated consumer acceptance; no new
network-experimenter framework or production hardening policy follows.
