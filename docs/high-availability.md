# High availability

New in 0.3.0. Tested with two gateway processes on one machine, and with two pods on a one-node Kubernetes cluster
(kind, a shared host folder, a Postgres store): requests through the follower, and the other pod leading after the
leader pod was deleted. Not yet on a cluster of several nodes with a real shared volume: try it before you rely on it.

Several gateways can run behind one address. One leads at a time; when it stops or is lost, another takes over.

## What it gives, and what it doesn't

- The API stays up through the loss of a gateway or its node. A request may go to any gateway.
- After a leader is lost, another leads within about 15 seconds (measured: 13 s after `kill -9`, 4 s after a clean
  stop). Requests in those seconds answer 503 `no_leader` with `Retry-After: 5`.
- Merges pause for those seconds. A merge that was in flight is settled by the engine from the database's own
  record of merges, as after any crash: it either happened whole or not at all.
- **A run that was open when the leader died hard keeps its work.** The gateway makes each run's world durable
  when it forks it (`GATEWAY_RUN_DURABLE`, on by default), so its writes are on disk before they are acknowledged:
  the next leader's engine opens the folder with them, and the run goes on and merges. A held run was kept already
  (the engine makes a held world durable itself). With `GATEWAY_RUN_DURABLE=off`, an open run's unmerged changes
  survive a clean stop (a rolling update, `SIGTERM`) but not a crash: its next call answers 409 `world_lost`, the
  run becomes `failed`, and nothing of it has reached the database.
- It does not make the database agents work on highly available: that is yours.

## What it needs

1. **A store in Postgres**, shared by every gateway: `GATEWAY_STORE_URL=postgres://...`. A database for the
   gateway's own tables (keys, runs, approvals, events, the lease). It can live on the server agents work on, in a
   database of its own. Without this setting the store is SQLite in the data folder, and there is one gateway.
2. **One data folder**, mounted by every gateway at `GATEWAY_DATA`: a ReadWriteMany volume (EFS, Filestore, Azure
   Files, CephFS, NFS). It holds the engines' folders, the database URLs and the key that seals the store's secrets.
   Only the leader's engines write it.
3. **`GATEWAY_NODE_URL`** on each gateway: how the others reach it (`http://10.0.0.5:7400`). The leader's goes into
   its lease, and followers send requests there. Allow that traffic between the gateways.
4. The engine run by the gateway itself (not `CHRONOS_ENGINE_URL`).

If the gateways don't share a data folder's `secret.key`, give each the same key file with `GATEWAY_SECRET_FILE`.

With `GATEWAY_SOURCE_FILE` or `GATEWAY_ENGINE_TOKEN_FILE`, mount the same file at the same path on every gateway.
The next leader reads both when it starts its engines: if the file is missing on that node, its engine doesn't
start. The Helm chart mounts the same Secrets on every replica.

## How it works

- **The lease.** A row in the store (`leases`), taken in one statement, renewed every 5 seconds, good for 15. Time
  is the store's clock, not each machine's.
- **The leader** runs the engines and the work that must happen once: the sweeper, webhook deliveries, the model
  reviewer, Chronos Cloud's link.
- **A follower** answers `/health` itself and sends every other request to the leader, unchanged, and returns the
  leader's answer. The engines stay on the leader's loopback.
- **Taking over.** A leader that stops gives the lease up. One that dies stops renewing; after 15 seconds a
  follower takes the lease and starts the engines on the shared folder.
- **Two engines never share a folder.** A leader that can't renew for 8 seconds (the store unreachable, or the
  lease taken) stops its engines, kills any still there 4 seconds later, and exits: all before its 15-second lease
  runs out. Whatever runs it starts it again, as a follower. The lease is renewed and watched on threads of their
  own, so a store that stops answering can't hold them. Measured with the store frozen: engine gone and gateway
  exited after 6.5 s. On Linux an engine is also told to stop when its gateway dies.
- **Writes are fenced by the lease's epoch.** The lease has an epoch, one higher at each takeover by another
  gateway (a renewal keeps it). Before each call that can write the database (a merge, an undo, a review's decision,
  SQL or an MCP tool that merges or undoes), the leader checks in the store, in one read, that the lease is still its
  own at its epoch and hasn't run out. If it isn't, the write is refused (503 `no_leader`: the leader that holds the
  lease takes it), and the old leader stops as above. This is what stops a leader that was paused (a frozen VM, a
  stopped process) longer than the lease and woke with a merge in hand.

`GET /v1/status` says `ha: {shared, node, role, epoch, leader: {node, url, expires, epoch}}`.
The leader starts its engines with `CHRONOS_LEADER_EPOCH` set to its epoch, and logs it (`starting the engine as the
leader`): an engine from 0.8.0 prints `started by the gateway leading at epoch N` in its
`engine.log`, so after a failover the log says which leader each engine ran under. The engine only says it: it
doesn't check its writes against it yet (see Limits).

## Kubernetes

```yaml
ha:
  enabled: true
  replicas: 2
  storeExistingSecret: chronos-store      # key storeUrl
  existingClaim: chronos-gateway-shared   # ReadWriteMany
```

The chart sets `GATEWAY_NODE_URL` from each pod's address. With a NetworkPolicy, allow the gateways' pods to reach
each other on 7400.

## Limits

- One connection to the store's Postgres per gateway, one statement at a time.
- A follower holds a request's body in memory to send it on (64 MB at most).
- The fence is checked by the gateway just before it asks its engine to write, not by the engine inside its write
  to the database. A leader paused in the instant between the check and the engine's write, for longer than the
  lease, can still let that one write through when it wakes. Closing that needs a token the engine checks inside the
  write-back transaction (an engine change, not built). The engine's folder is also fenced by time only: a paused
  leader's engine keeps the folder until the old leader wakes and stops it, so the new leader's engine waits for it.
- Tested on one machine: two gateway processes, the leader killed, stopped cleanly, and paused with `SIGSTOP` past
  the lease and resumed with a merge in flight (refused, nothing written: `tests/e2e_ha.rs`). Not yet run on several
  machines or Kubernetes nodes with a real shared volume. `deploy/ha-test/kind-3-node.sh` is that test on three
  Kubernetes nodes of one machine (kind: a control plane and two workers, the data folder on an NFS volume, Postgres
  as the store and the database): it freezes the leader's whole node with `docker pause`, checks the other pod leads
  at a higher epoch, that a merge sent to the frozen leader is refused as it wakes with nothing written to Postgres,
  and that the run then merges through the new leader. It is written, not yet run: its results go here when it is.
  Separate VMs (a frozen VM's clock and network, not one kernel's) wait for a cloud account.
- A statement the store's Postgres doesn't answer in 30 seconds fails its request.
- Not built: taking the engine's folder over from object storage (so no shared volume is needed), a pool of store
  connections, moving an existing SQLite store into Postgres.
