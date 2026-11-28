---
name: xray-upstream-authoring
description: Implement an Xray change through the owning caller, preserving required config, wire, byte and lifetime behavior. Use for a native fix, refactor, feature or optimization.
---

1. Use the coordinator's revision, write set and accepted behavior. Read the affected entrypoint and its first downstream consumer. Carry the coordinator's design direction into the changed caller. If source evidence changes its premise or reveals another legacy path, revisit the choice before building on it.
2. Describe the patch in terms of what the caller gains or what responsibility moves. For a fix, find the diverging branch. For a refactor, retain each required behavior as you remove work or reassign ownership. For config, follow decode, normalized value, and actual use. For a wire change, state what each supported peer sends and accepts. For an optimization, preserve behavior and name the workload, metric and predicted effect.
3. Build the smallest complete candidate. Run or request the check that distinguishes it from the old behavior and a control for neighboring behavior. Record the baseline, exact candidate, result, and any unexecuted case. Send stable material changes to independent functional review.

## Worked example: retiring a replaced UDP connection

In `app/proxyman/inbound/worker.go`, map-key equality can survive replacement. A delayed cleanup that erases a key can remove the new connection. In the affected worker, make the comparison and removal part of the same locked transition. The local shape below assumes the caller holds the map's lock.

~~~go
if activeConn[key] == expected {
    delete(activeConn, key)
}
~~~

Trace the old producer's cleanup callback to this map and through any socket or goroutine that it also retires. Exercise create A, replace A with B at the same key, then retire A. B must still receive the next packet. The adjacent control retires B and checks that its entry and resources are released. An exact-entry change can stay in the existing owner when both checks pass. [Related Fangliding change in the UDP dispatcher](https://github.com/XTLS/Xray-core/pull/4899)

Only select historical work when it could settle an open implementation choice. Use the RPRX or Fangliding code-practice guide for a matching case. When the design couples resolver selection, caching or Lua to a route or outbound, use the [Meow policy cases](../xray-meow-review/SKILL.md) to choose a distinguishing input before implementation. For an attribution or imported-code decision, use the [provenance rules](references/provenance.md). If newer upstream changes could invalidate the contract, check the specific public caller or thread before choosing. Routine implementation can proceed from the current code and authorized contract.
