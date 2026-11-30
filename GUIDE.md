# Chronos Gateway

Chronos Gateway lets AI agents change data in a Postgres database you already run, without giving them access to
that database. Each change an agent makes is checked against your rules and against the live data before it is
written. A change your rules don't allow waits for a person to approve it.

This repository is the self-hosted release: the installer, the Linux binaries and the Docker image. You run
everything on your own machines. There is no account to make, and the gateway sends nothing outside your network
unless you set up webhooks or link it to Chronos Cloud (both optional).

| | |
|---|---|
| Current release | **0.5.2** ([release notes](https://github.com/2090-labs/chronos-gateway-releases/releases)) |
| Engine it bundles | Chronos **0.9.1** ([release](https://github.com/2090-labs/Chronos-DB/releases/tag/v0.9.1)) |
| Status | Early (0.5). Try it on a staging copy of your database first. |
| New in 0.2.0 | [The console](#the-console): set it up, review and approve, and change the rules in your browser; [your own domain](#on-your-own-domain-over-https) with HTTPS. |
| New in 0.2.1 | Console fixes: conflicts shown row by row with by-column settling, plain-word table names, "?" rows for tables Postgres hasn't analyzed. |
| New in 0.2.2 | Install fixes: the installer shows the setup code the log shows, logs without color codes under systemd and Docker, and a connection check that says what to do with a self-signed Postgres certificate. |
| New in 0.5.2 | **The console catches up.** Connect is now Databases: every connected database with its kind, and a picker for Postgres, MySQL, MariaDB and MongoDB. The console also shows whether merges can be undone, high availability, keys held to one tenant, child runs, evidence, a strict change's window and effects. The engine is as in 0.5.1. |
| New in 0.5.1 | **On engine 0.9.1.** The engine it bundles wipes its key from memory once the database is open, writes no core dumps while it holds a key or a token (and on Linux can't be read by a debugger of the same user), and names the writer as `current_user` in a rule. The gateway itself is as in 0.5.0. |
| New in 0.5.0 | **The Functional Source License, and safer defaults.** Free for any use but a competing hosted gateway; each release turns Apache-2.0 after two years. Breaking: TLS on both sides by default, developer keys with scopes (the key decides, not the body), and a Chronos Cloud link that only reads and sees counts unless told more. New: `chronos-gateway backup` and `restore`, `GET /metrics` and email to approvers, undo reconciled after a crash, open runs that survive an engine crash, high availability fenced by the lease epoch, a sentence on each held change, an undo report. Engine 0.9.0. See the [release notes](https://github.com/2090-labs/chronos-gateway-releases/releases) before upgrading. |
| New in 0.4.4 | **More fixes from the audit.** A run's plain-words diff shows `(masked)` for a masked column; a deleted webhook's deliveries are dropped; a webhook's URL is never logged and its secret is kept sealed; a receiver that times out is tried once a pass, so the others go out meanwhile; a Chronos Cloud undo of a run is recorded in the run (its merges undone together); MongoDB tools write all of a call's documents or none, and count each write against `GATEWAY_RUN_STATEMENTS_PER_MINUTE` (a call past it is refused whole, 429); a new setup code works after a lockout; `deploy/compose.yaml` pulls `latest`. |
| New in 0.4.3 | **Fixes from an audit.** A merge from Chronos Cloud of a run's world is an approval like any: of a run held or in conflict, at the `version` the person saw, into main (else 409 or 400). In `diffs` mode a cloud diff never returns SQL and a refusal loses its detail, so masked columns stay masked. A late approval that meets a conflict waits until the hold ends instead of being expired. The gateway listens while a first attach copies the database. MongoDB `$exists: 0` and `null` mean without the field. A console sign-in made with `GATEWAY_API_KEY` ends when that key changes (sign in again after upgrading). |
| New in 0.4.2 | **A strict change waits on the database as it was:** a person's approval of a held run that sends payment, payout, transfer or refund effects is refused (409 `strict_target`, nothing merged) once other changes reached the database since the hold, as the engine's own strict proposals are; such a change is approved whole, never in part. Engine unchanged (0.6.2). |
| New in 0.4.1 | **Strict changes are for a person, in their window:** a held run that sends payment, payout, transfer or refund effects is never approved by the AI reviewer, a person approves it within 15 minutes (the policy's `strict_window`), and `<chronos-approve>` shows it with the time left. Engine 0.6.2: strict proposals, merges refused when an attached source may lose an acknowledged commit, MongoDB merges committed to a majority, and fixes from an audit of 0.6.0. Data format unchanged. |
| New in 0.4.0 | **Child runs** (`POST /v1/runs/:id/children`: a sub-agent's run forked from its parent's, merged into it), **effects delivered** to your receivers, signed and retried (`GATEWAY_EFFECTS`), **evidence** with a propose, and runs safe against lost answers and two decisions at once. Engine 0.6.0 keeps agents to their tenant everywhere and logs every merge in a hash-chained ledger. Clients 0.3.0 add CrewAI, Pydantic AI and LangGraph adapters. **Upgrading:** engine 0.6.0 writes data format 8 on its first checkpoint or merge, which 0.5 can't open: back up the data folder first. |
| New in 0.3.4 | **Deeply nested SQL runs again, and reads are faster:** the engine refused statements nested 80 parentheses or calls deep and now runs 100 and more; `coalesce` nested in itself no longer doubles in time with each level; scans, `GROUP BY` and one-key joins are 20 to 25% faster (engine 0.5.4 and 0.5.5). The gateway itself is unchanged. |
| New in 0.3.2 | **Undo again:** a run undone but for rows changed since can be undone for those rows later, and a run with a part approved and the rest rejected can be undone for that part. `PUT /v1/policy` answers the rules it ended. A Slack message keeps one link across retries, and names MariaDB. |
| New in 0.3.1 | **Undo from Slack:** a merge's message carries a link that undoes it. **Disconnect a database** connected under a name. **MongoDB:** `$regex` and date filters in its tools, and `GATEWAY_FOLLOW` through change streams. Undo works with the gateway's own role (its statements now make the undo table). |
| New in 0.3.0 | **MySQL, MariaDB and MongoDB**, beside Postgres: see [Other databases](#other-databases). **Undo:** a merged run's rows put back as they were, each checked against the database first, for 30 days (`POST /v1/runs/:id/undo`, and an Undo button on the run's page). **Several databases** behind one gateway (`POST /v1/connect` with a `name`). **Several gateways** sharing one store, one leading at a time, for high availability: see [Running it in production](#running-it-in-production). The image runs its engine again (the 0.2.11 image couldn't). |
| New in 0.2.11 | **An AI reviewer before a person:** any OpenAI-compatible model decides held merges first; it is shown structure, not row text, and the engine refuses its approval of person-only holds. Runs take `row_rules`, and policies take the engine 0.4.10 rules (`trusted_columns`, `watch_totals`, `canary`, `effects_delay`, `max_unusual` and more). See [An AI reviewer before a person](#an-ai-reviewer-before-a-person). |
| New in 0.2.10 | **Runs write as your end user:** `act_as` on `POST /v1/runs` names a Postgres role and settings (such as `request.jwt.claims`), and the run's merge is written after `SET LOCAL ROLE`, so your grants and row-level security decide what it may write (engine 0.4.9). Once, in Postgres: `GRANT authenticated TO <the role the gateway connects as>`. |
| New in 0.2.9 | **Fixes sign-in for approvers:** people allowed only by a group (`group:` in `GATEWAY_OIDC_ALLOW`) can now approve. Signing out now holds, and someone refused can sign in with another account. |
| New in 0.2.7 | A new look for the console, the approval widget and the approval pages. The widget's default accent is now lime: a page that set `--chronos-accent` keeps its colour and white text on it, and `--chronos-on-accent` sets that text. |
| New in 0.2.6 | Signed downloads: each binary and the image are signed with cosign (keyless, Sigstore) by Chronos's release account. `CHRONOS_VERIFY=1` makes the installer check the signatures of both the gateway and its engine; [check the image](#check-the-images-signature) with `cosign verify`. |
| New in 0.2.5 | A run is held only by its own tenant's rows (engine 0.4.6): another tenant's rows changing, in Postgres or by a refresh, no longer hold a run that read the same tables, and a run that read a child table of more than 100,000 rows can be checked, so it needs no `skip_read_check`. |
| New in 0.2.4 | The connection check reads `sslmode` as libpq does, so Supabase's pooler and other providers with their own certificate authority pass it. A run held because what it read changed can be approved anyway, by a person who chooses to (`skip_read_check`; the console and the approval page ask). Attaching over 1,000,000 rows asks first. |
| New in 0.2.3 | Neon: the connection check takes the connection string its console gives (channel binding). Runs held to a tenant can change child tables (tables that reach the tenant through a foreign key): engine 0.4.5. |
| Upgrading from 0.1.0 | Do it now: 0.1.1 fixes a security bug in tenant scoping ([Security model](#security-model)). |

## Contents

- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Install](#install): installer, Docker, Docker Compose, Kubernetes (Helm), your own domain
- [Set it up in the console](#set-it-up-in-the-console)
- [Your first key](#your-first-key)
- [Connect your Postgres](#connect-your-postgres)
- [Other databases](#other-databases): MySQL, MariaDB, MongoDB, and several at once
- [Run an agent](#run-an-agent)
- [Approve a held change](#approve-a-held-change)
- [Held side effects](#held-side-effects): an email or API call that goes out only once its change is approved
- [The console](#the-console)
- [Use it from your code](#use-it-from-your-code)
- [API at a glance](#api-at-a-glance)
- [Configuration](#configuration)
- [An AI reviewer before a person](#an-ai-reviewer-before-a-person)
- [Security model](#security-model)
- [Running it in production](#running-it-in-production)
- [Upgrading](#upgrading)
- [Uninstalling](#uninstalling)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## How it works

A few words first:

| Term | Meaning |
|---|---|
| Engine | `chronos`, the Chronos database engine. The gateway starts it and keeps it running. It holds a copy of the tables you choose, and it alone decides what may be written back to Postgres. |
| Tenant | The customer a row belongs to, named by a column such as `org_id`. |
| Run | One agent task for one tenant. It has its own token and ends after a set time (1 hour by default). |
| World | A run's private copy of the data, holding only its tenant's rows. The agent reads and writes here, never in Postgres. |
| Propose | Ask for a run's changes to be written to Postgres. |
| Merge policy | The rules a proposed change must keep to be written without a person. By default: no deletes, at most 25 rows, so a run within those merges with no person; `review_every = true` holds every change, for the AI reviewer first if one is set (more in [Configuration](#configuration)). |
| Held | A proposed change that broke a rule. It waits for a person to approve or reject it. |

What happens, step by step:

1. Your backend starts a run for one tenant (`POST /v1/runs`) and gets a run token.
2. The agent sends SQL, or MCP tool calls, to the gateway with that run token. They run in the run's world. The
   agent sees and changes only its tenant's rows, and never gets a Postgres password.
3. Your backend, or the agent, proposes the run.
4. The engine checks the change against the merge policy.
   - **Within the rules:** it is written to Postgres in one transaction. Each row is locked and compared with
     Postgres first. If any of them changed since the agent read it, nothing is written (a conflict).
   - **A rule broken:** the change is held. A person approves it (written, with the same checks) or rejects it
     (dropped). The person can be on your team, using the API, or your own end user, in an approval widget on your
     site.
5. Webhooks tell your backend what happened.

```
 your app ─────────────── reads and writes, as today ──────────────────> Postgres
                                                                            ^
 your backend ── start a run for tenant 42 ──> gateway ──> engine           │ written only on a merge,
 the agent ───── SQL / MCP, run token ───────> gateway ──> its world        │ each row checked
                                                            (tenant 42 only) │
 your backend ── propose ──> rules kept ─────────────────────────> merged ──┘
                             a rule broken ──> held ──> approved ──> merged
                                                    └─> rejected ──> dropped
```

The gateway is two programs:

- `chronos-gateway`: the HTTP API, tokens, runs, approvals and webhooks. It keeps its own state in SQLite.
- `chronos`: the engine. The gateway runs it on `127.0.0.1` (loopback), starts it again if it stops, and stops it
  cleanly on shutdown.

## Requirements

| | |
|---|---|
| Machine | Linux on x86-64 or arm64 for the installer. The x86-64 build needs an x86-64-v2 CPU (POPCNT, SSE4.2): nearly any server CPU from the last decade. Anything that runs Docker for the image (`linux/amd64`, `linux/arm64`). There is no macOS build: use Docker there. |
| Installer | `curl`, `tar`, and `sha256sum` or `shasum`. For `--service`: root, systemd and `useradd`. For `CHRONOS_VERIFY=1`: [cosign](https://docs.sigstore.dev/cosign/system_config/installation/). |
| Postgres | 12 or newer: 12 to 18 are tested, Supabase through its pooler, and Neon (its connection string as the console gives it, pooled or direct). The connection check refuses 11 or older, saying so. The gateway's host must reach it. |
| Tables | Each table you attach needs a primary key, or a unique index on NOT NULL columns to stand for one (no `WHERE`, no expressions, not deferrable). Views and tables in an inheritance tree (`INHERITS`) are refused (the connection check lists which, and why). A partitioned table is attached whole, as one table holding its partitions' rows: the check lists it (`partitioned`), not its partitions, and Postgres puts each row an agent's merge writes in its partition. Generated columns are attached: Postgres works them out (the check lists them as `generated`), and an agent can't write them. A table with row-level security on (Supabase turns it on for every table) is attached when the engine's role reads every row: the check's `role_sql` gives `chronos_gateway` a policy that does (`USING (true) WITH CHECK (true)`), and your app's policies keep holding everyone else. One with a restrictive policy for every role is refused. Needs chronosdb-engine 0.4.4 or later (gateway 0.2.0 bundles it); an older engine refuses every table with row-level security on. |
| Database admin | Once, someone who can create a role and grant rights on the tables, to make the gateway's own least-privilege role. |
| Disk | Room for a copy of the tables you attach, in the gateway's data folder. |

## Install

Pick one of four ways. Each gives you the same two programs and the same API on port 7400. On its first start
the gateway prints a **setup code**: open its console, enter the code, and the console walks you through the rest
([Set it up in the console](#set-it-up-in-the-console)).

### 1. The installer (Linux)

**As a service** (recommended on a server). This installs the binaries in `/usr/local`, makes a system user
`chronos-gateway`, keeps data in `/var/lib/chronos-gateway` and settings in `/etc/chronos-gateway/gateway.env`,
starts the service, and prints the console's address and a setup code:

```bash
curl -fsSL https://github.com/2090-labs/chronos-gateway-releases/releases/latest/download/install.sh | sudo sh -s -- --service
```

**Just the binaries, for your own user.** This puts `chronos-gateway` in `~/.local/bin` and the engine in
`~/.local/lib/chronos-gateway/`. You start it yourself (it prints a setup code), then open
`http://127.0.0.1:7400/console`:

```bash
curl -fsSL https://github.com/2090-labs/chronos-gateway-releases/releases/latest/download/install.sh | sh
```

What the installer does, in order:

1. Downloads the gateway and its engine for your CPU.
2. Checks each download against the `SHA256SUMS` file of its release, and, when cosign is installed, each one's
   cosign signature: made by Chronos's release account, through Google's sign-in. Without cosign it warns and goes on
   with the checksums alone; `CHRONOS_VERIFY=1` refuses to install without the signatures, `CHRONOS_VERIFY=0` skips
   them. On a mismatch or a missing signature it stops and installs nothing.
3. Runs both binaries once (`--version`), so a build that can't run on this machine is never put in place.
4. Moves them into place. With `--service`, writes the systemd unit and settings, starts the service, and waits
   until it answers.

To read the script before you run it:

```bash
curl -fsSLO https://github.com/2090-labs/chronos-gateway-releases/releases/latest/download/install.sh
less install.sh
sudo sh install.sh --service
```

To install one exact release, use that release's own installer. It also names the engine that release was tested
with:

```bash
curl -fsSL https://github.com/2090-labs/chronos-gateway-releases/releases/download/v0.4.4/install.sh | sudo sh -s -- --service
```

Installer options:

| Option or variable | Effect |
|---|---|
| `--service` | Install as a systemd service (Linux, root). Without it: only the binaries. |
| `--uninstall` | Remove the service and the binaries. Keeps the data and the settings. |
| `CHRONOS_GATEWAY_PREFIX` | Where the binaries go. Default `/usr/local` as root, else `~/.local`. |
| `CHRONOS_GATEWAY_VERSION` | A release tag such as `v0.4.4`. Default: the release the script came from. |
| `CHRONOS_VERIFY` | Unset: check each download's cosign signature when cosign is installed, warn when it isn't. `1`: require the signatures (and cosign). `0`: skip them. Signed from gateway 0.2.6; the engine it bundles is signed too. |
| `CHRONOS_GATEWAY_BASE_URL`, `CHRONOS_ENGINE_BASE_URL` | Download from a mirror instead of GitHub. |

`sudo` drops environment variables, so pass them through `env`:
`curl -fsSL <installer URL> | sudo env CHRONOS_GATEWAY_PREFIX=/opt/chronos sh -s -- --service`.

### 2. Docker

The image is `ghcr.io/abhishekxdg/chronos-gateway`. Tags: `0.4.4`, `0.4.3`, `0.4.2`, `0.4.1`, `0.4.0`, `0.3.4`, `0.3.3`, `0.3.2`, `0.3.1`, `0.3.0`, `0.2.10`, `0.2.9`, `0.2.8`, `0.2.7`, `0.2.6`, `0.2.5`, `0.2.4`, `0.2.3`, `0.2.2`, `0.2.1`, `0.2.0`, `0.1.1`, `0.1.0` and `latest`, each for `linux/amd64`
and `linux/arm64`. It holds both programs on a distroless base (no shell), runs as user 65532, and keeps its data in
`/data`.

```bash
docker run -d --name chronos-gateway --restart unless-stopped \
  -p 127.0.0.1:7400:7400 \
  -v chronos-gateway:/data \
  ghcr.io/abhishekxdg/chronos-gateway:0.4.4
docker logs chronos-gateway     # the setup code; then open http://localhost:7400/console
```

- `-p 127.0.0.1:7400:7400` publishes the API on this machine only. Put TLS in front before anything else calls it.
- The links the gateway hands out, and the console's own address, are `http://localhost:7400` by default. Behind
  your own proxy, set `-e GATEWAY_DOMAIN=gateway.example.com` (links are then `https://gateway.example.com/...`) or
  `-e GATEWAY_PUBLIC_URL=<the whole URL>`.
- `-v chronos-gateway:/data` keeps the data in a named volume. If you mount a host folder instead, make it owned by
  uid 65532.

#### Check the image's signature

From 0.2.6, each image is signed with cosign (keyless) by Chronos's release account. To check it before you run it:

```bash
cosign verify ghcr.io/abhishekxdg/chronos-gateway:0.4.4 \
  --certificate-identity chronos-release@project-7a947b34-cb98-4716-8f2.iam.gserviceaccount.com \
  --certificate-oidc-issuer https://accounts.google.com
```

### 3. Docker Compose

This repository's [`compose.yaml`](compose.yaml) runs the same image with a read-only root filesystem, no Linux
capabilities, and the port on this machine only.

```bash
mkdir chronos-gateway && cd chronos-gateway
curl -fsSLO https://raw.githubusercontent.com/2090-labs/chronos-gateway-releases/main/compose.yaml
echo 'GATEWAY_VERSION=0.4.4' > .env
docker compose up -d
docker compose logs gateway     # the setup code; then open http://localhost:7400/console
```

Compose reads settings from `.env` in the same folder: `GATEWAY_VERSION` (default `latest`), `GATEWAY_DOMAIN`,
`GATEWAY_PUBLIC_URL`, `GATEWAY_ALLOWED_ORIGINS`, `GATEWAY_TABLES` and `GATEWAY_TENANT_COLUMN`. The file also has
commented lines for passing the Postgres URL as a secret file (see [Connect at start](#connect-at-start-instead)).

### 4. Kubernetes (Helm)

The Helm chart runs the same image as a StatefulSet: one pod, its data on one volume (`20Gi` by default), as uid
65532 with a read-only root filesystem and no Linux capabilities, reachable inside the cluster only until you give
it an address. Kubernetes 1.25 or newer.

```bash
helm install chronos-gateway \
  https://github.com/2090-labs/chronos-gateway-releases/releases/download/v0.4.4/chronos-gateway-0.4.4.tgz \
  --namespace chronos --create-namespace
kubectl -n chronos logs statefulset/chronos-gateway | grep -A4 'Set up Chronos Gateway'   # the setup code
kubectl -n chronos port-forward svc/chronos-gateway 7400:7400   # then open http://localhost:7400/console
```

The install prints these commands too. Settings go in a values file (`helm install ... -f values.yaml`); the chart's
[`values.yaml`](https://github.com/2090-labs/chronos-gateway-releases/blob/main/helm/chronos-gateway/values.yaml)
explains each one. The ones most installs set:

| Value | What it does |
|---|---|
| `ingress.enabled`, `ingress.host`, `ingress.className` | HTTPS on your own domain through your ingress controller (TLS ends there; the certificate's Secret is `<release>-tls` unless `ingress.tls.secretName` names one, or cert-manager makes it from `ingress.annotations`). Sets `GATEWAY_PUBLIC_URL` to `https://<host>`. |
| `publicUrl` | The whole address people and agents reach, when it isn't the ingress's (an internal load balancer, say). Without it or the ingress, the gateway's links say `http://localhost:7400`, which only works through `port-forward`. |
| `postgres.existingSecret`, `postgres.tables`, `postgres.tenantColumn` | [Connect at start](#connect-at-start-instead): a Secret of yours with the URL under the key `postgresUrl` (`kubectl -n chronos create secret generic chronos-postgres --from-file=postgresUrl=postgres-url.txt`), mounted as a file, never an environment value. |
| `sso.*` | [Single sign-on](#approve-a-held-change) for approvers and the console: `issuer`, `clientId`, `existingSecret` (the client secret under the key `clientSecret`), `allow`, `admins`. Needs an `https://` address. |
| `env` | Any other `GATEWAY_*` setting from [Configuration](#configuration), such as `GATEWAY_POLICY_RULES` or `GATEWAY_HOLD_TTL`. |
| `networkPolicy.enabled` | Off by default. On, the pod takes calls on 7400 from its own namespace (`networkPolicy.ingressFrom`) and reaches only your Postgres (`networkPolicy.postgres.cidrs`, which it then needs), DNS, and port 443 on `networkPolicy.https.cidrs` (your sign-on provider, webhook targets). |

Run the commands in this guide in the pod: `kubectl -n chronos exec statefulset/chronos-gateway -- chronos-gateway
keys create backend`. Settings the chart can't use together (tables without a Postgres, sign-on without an `https://`
address) fail the install with a sentence saying what to set.

### On your own domain, over HTTPS

The Compose file has an `https` profile: [Caddy](https://caddyserver.com) in front of the gateway, getting and
renewing a Let's Encrypt certificate for your domain by itself.

1. Point the domain's DNS record (A, or AAAA) at this server, and open ports 80 and 443.
2. Start both, with the domain in `.env` so later `docker compose` commands use it too:

```bash
echo 'GATEWAY_DOMAIN=gateway.example.com' >> .env
docker compose --profile https up -d
docker compose logs gateway     # the setup code; then open https://gateway.example.com/console
```

The gateway itself still listens on this machine only; Caddy is what the network reaches. With the installer or
plain Docker, put your own TLS proxy (Caddy, nginx, a load balancer) in front of port 7400 and set
`GATEWAY_DOMAIN` (or `GATEWAY_PUBLIC_URL`) to the address people use.

**Or TLS in the gateway itself.** Give it a certificate and its key, PEM files the gateway's user can read:

```bash
GATEWAY_LISTEN=0.0.0.0:7400
GATEWAY_TLS_CERT=/etc/chronos-gateway/tls/fullchain.pem   # the certificate, then its chain
GATEWAY_TLS_KEY=/etc/chronos-gateway/tls/privkey.pem
```

It then answers https only (HTTP/1.1, so a WebSocket upgrade still works), and `GATEWAY_PUBLIC_URL` defaults to
`https://`. It reads the files at start: restart it after renewing the certificate.

**Plain http beyond this machine is refused.** From this release the gateway won't start when `GATEWAY_LISTEN` is
an address other machines reach and it has no TLS of its own: tokens and approval links would cross the network
readable. Give it TLS as above, or, when a TLS proxy in front is the only thing that reaches it, set
`GATEWAY_ALLOW_PLAIN_HTTP=on` (it then logs a warning at start). The image and the Helm charts set it already, since
they listen on all addresses inside a container behind a port publish or an ingress.

## Set it up in the console

The console is the gateway's own admin page, at `/console` on its address. On a new gateway it asks for the setup
code:

1. Find the code in the gateway's log (`docker compose logs gateway`, `docker logs chronos-gateway`,
   `journalctl -u chronos-gateway`, or the terminal it runs in). It reads like `K7QF-9MXA-2RTD`.
2. Open the console and enter it, with a name for the key it makes (say `admin`).
3. The console shows that key once, then signs you in. Keep the key: it signs you in next time, and your backend
   can use it too.
4. **Get started** lists what's left: connect your Postgres, look at the rules, add a webhook, and send a first run.

The code works once, for 7 days, and stops after 20 wrong tries. A new one, while no key exists yet:
`chronos-gateway setup-code` (on the same data folder, as the same user: `docker compose exec gateway
chronos-gateway setup-code`). Once a key exists, no code is needed or made.

Over the network, open the console only through HTTPS. From a server without a domain, use an SSH tunnel:
`ssh -L 7400:127.0.0.1:7400 your-server`, then `http://127.0.0.1:7400/console` on your laptop.

## Your first key

Your backend calls the gateway with a **developer key** (it starts with `cgk_`). A key is shown once, when it is
made. The gateway keeps only its hash.

The easy way: the console. Setting up makes your first key, and **Keys** makes more (one per backend, so each can be
revoked alone). Or from the command line, on the gateway's data folder:

| Install | Make a key |
|---|---|
| Installer, `--service` | `sudo -u chronos-gateway env GATEWAY_DATA=/var/lib/chronos-gateway /usr/local/bin/chronos-gateway keys create backend` |
| Installer, binaries only | See below. |
| Docker | `docker exec chronos-gateway chronos-gateway keys create backend` |
| Docker Compose | `docker compose exec gateway chronos-gateway keys create backend` |

With the binaries only and no console, choose a data folder, make a key, then start the gateway. Use the same
`GATEWAY_DATA` for both commands:

```bash
export GATEWAY_DATA=$HOME/chronos-gateway-data
chronos-gateway keys create backend     # prints cgk_...
chronos-gateway                         # listens on 127.0.0.1:7400; Ctrl-C stops it
```

(If the installer said `~/.local/bin` isn't on your `PATH`, run `export PATH="$HOME/.local/bin:$PATH"` first.)

The examples below read the key from a shell variable:

```bash
export KEY=cgk_...      # the key you just made
curl -s localhost:7400/v1/status -H "Authorization: Bearer $KEY"
```

`/v1/status` answers with the engine's state (`"configured": false` until you connect a Postgres), the merge policy,
and run counts. To list or revoke keys: `chronos-gateway keys list` and `chronos-gateway keys revoke <id>`, with the
same data folder (and user) as above.

**Scopes.** The first key may do everything (`runs`, `approve`, `admin`): keep it for setting up. Later keys may
only start and read runs unless you say otherwise: `keys create backend --scope runs`, `keys create reviews --scope
approve`, `keys create ops --scope admin` (repeat `--scope` for more than one). Give the backend that runs agents a
`runs` key, so a leaked one can't approve its own agents' changes. Only `admin` keys sign in to the console.
`keys list` shows each key's scopes; keys made before scopes existed have all three.

## Connect your Postgres

Connecting takes three steps: look at the database, make a role for the gateway, then attach the tables agents may
work on. The examples use a table `leads` whose tenant column is `org_id`. Use your own names.

### Step 1: look first (nothing is written)

```bash
curl -s localhost:7400/v1/connect/check -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d '{"url": "postgres://admin:ADMIN_PASSWORD@db.internal:5432/app"}'
```

The gateway connects with that URL, reads Postgres's catalog, and forgets the URL. The answer lists:

- each table in the schema (`public` unless you send `"schema": "..."`), its estimated rows, its primary key, whether
  it can be attached, and if not, why (`refused`);
- `tenant_candidates`: columns that look like a tenant column (`tenant_id`, `org_id`, `account_id`, ...);
- `role_sql`: the statements that make a least-privilege role for the gateway;
- `warnings`, for example when the URL logs in as a superuser or points at a read replica (merges must write to the
  primary).

The check reads `sslmode` as `psql` and the engine do: `prefer` (the default) and `require` encrypt without checking
whose certificate it is, so Supabase's pooler and a Postgres with a self-signed certificate (as Debian and Ubuntu
install it) connect as they are; `verify-ca` and `verify-full` check it, against the public web certificate
authorities only (not `sslrootcert`). With a private CA and `verify-full`, use `sslmode=require` for the check, or
skip it and write the role from the template in step 2.

### Step 2: make the gateway's role

Run `role_sql` from step 1 as a database admin (for example in `psql`). Choose a long random password. For the two
tables `leads` and `accounts` in `public`, it reads:

```sql
create role chronos_gateway login password '<a long random password>';
grant usage on schema "public" to chronos_gateway;
grant select, insert, update, delete on "public"."leads", "public"."accounts" to chronos_gateway;
grant usage on all sequences in schema "public" to chronos_gateway;
create schema if not exists chronos;
create table if not exists chronos.merges (id text primary key, at timestamptz not null default now());
grant usage on schema chronos to chronos_gateway;
grant select, insert on chronos.merges to chronos_gateway;
create table if not exists chronos.merge_rows (merge_id text not null, n int not null, table_name text not null,
  op text not null, key jsonb, before jsonb, after jsonb, at timestamptz not null default now(),
  primary key (merge_id, n));
create index if not exists merge_rows_at on chronos.merge_rows (at);
grant select, insert, delete on chronos.merge_rows to chronos_gateway;
```

That is all the role may do: read and write the attached tables, use their sequences, and record each merge in its
own table `chronos.merges`, and keep what each merge wrote in `chronos.merge_rows`, which undo reads. It is not an
owner and not a superuser. A role made from statements before 0.3.1 has no `chronos.merge_rows`: undo then answers
409 `undo_not_ready` with the statements to run once.

On Postgres 12 or 13, run `set password_encryption = 'scram-sha-256';` in the same session before `create role`.
The engine refuses to send a password as MD5 or in the clear unless the connection is `sslmode=verify-full`.

### Step 3: attach the tables

```bash
curl -s localhost:7400/v1/connect -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d '{"url": "postgres://chronos_gateway:ROLE_PASSWORD@db.internal:5432/app?sslmode=verify-full",
       "tables": ["leads", "accounts"], "tenant_column": "org_id"}'
```

| Field | Meaning |
|---|---|
| `url` | The new role's URL. The engine accepts `sslmode` `disable`, `prefer`, `require`, `verify-ca` and `verify-full`, and `sslrootcert=<file.pem>` for a private CA (a path the gateway's user can read). Without `sslrootcert`, `verify-full` uses the system's CA bundle. |
| `tables` | The tables agents may work on. Only these are copied. |
| `tenant_column` | The column that names each row's tenant. Recorded, so a run can then give just the value (`"tenant": 42`). |
| `yes` | `true` to attach more than 1,000,000 rows. |

The gateway saves the URL in its data folder (`source.url`, readable by its user only), the engine copies the tables,
and the gateway starts the engine and sets up the merge policy. The answer is `{"ok": true, ...}` with the engine's
report.

A second `POST /v1/connect` without a `name` answers `409 attached`: the first database is connected once. Connect
another database beside it under a `name` (see [Other databases](#other-databases)); one connected under a name
can be disconnected again (`DELETE /v1/sources/:name`).

### Connect at start instead

To keep the Postgres URL out of the API entirely, put it in a file and let the gateway attach at its first start.

With the service:

```bash
sudo install -m 640 -o root -g chronos-gateway /dev/null /etc/chronos-gateway/postgres-url
printf '%s' 'postgres://chronos_gateway:ROLE_PASSWORD@db.internal:5432/app?sslmode=verify-full' \
  | sudo tee /etc/chronos-gateway/postgres-url >/dev/null
sudoedit /etc/chronos-gateway/gateway.env    # uncomment and set the three lines below
sudo systemctl restart chronos-gateway
```

```bash
GATEWAY_SOURCE_FILE=/etc/chronos-gateway/postgres-url
GATEWAY_TABLES=leads,accounts
GATEWAY_TENANT_COLUMN=org_id
```

With Compose: write the URL to `postgres-url.txt` next to `compose.yaml`, then `chmod 600 postgres-url.txt` and
`sudo chown 65532 postgres-url.txt` (the image's user). Uncomment the `GATEWAY_SOURCE_FILE` line and both `secrets`
blocks in `compose.yaml`, add `GATEWAY_TABLES` and `GATEWAY_TENANT_COLUMN` to `.env`, and run `docker compose up -d`.

At its first start the gateway attaches the tables and logs `attached leads, accounts from GATEWAY_SOURCE_FILE`
(or the reason it couldn't). The URL stays in that file only. The gateway reads it each time it starts the engine and
hands it over in the engine's environment (`CHRONOS_SOURCE_URL`). It never copies the URL into its data folder, so a
changed password is picked up at the next restart. This also works after you connected through the API: set
`GATEWAY_SOURCE_FILE` to rotate the password. At its next start the gateway removes the `source.url` the API wrote, and
logs that it did. An older gateway copied the file into `source.url`, and that copy is removed the same way.
While it is set, `POST /v1/connect` takes `tables` only and refuses a `url`.

The file may be readable by the gateway's group (a Kubernetes Secret mounted with `defaultMode: 0440`, or the
`640 root:chronos-gateway` above). The engine only refuses such a file when it is handed the path, and here it is
handed the URL. On Linux, a process's environment can be read by its own user and by root only, the same people
who can read the data folder.

### The engine's admin token from a file

The gateway talks to its engine with an admin token. By default it makes one and keeps it in `engine.json` in the
data folder (mode 600). To keep that token out of the data folder too, mount one and point
`GATEWAY_ENGINE_TOKEN_FILE` at it. The token needs 24 characters or more (`openssl rand -hex 24`). The gateway reads it
at each start and never writes it to `engine.json`. A token an older start kept there is dropped, with a log line.
Every database's engine takes this same token, and each listens on loopback only, on a port of its own. The Helm
chart's `engineToken.existingSecret` and the commented `engine_token` lines in `deploy/compose.yaml` set this up.

## What a run can't do

**Change a table's shape.** A run's SQL may run `CREATE TABLE`, `ALTER TABLE` or `DROP TABLE` in its own world, but
its merge is refused, so the change never reaches your database:

```
55000: run_... changes the shape of table orders: an attached folder's tables keep Postgres's shape. Ship the change
as a migration with your own tool (Liquibase, Flyway, Atlas, your framework's): DIFF WORLD run_... AS SQL writes it
as SQL statements. Once Postgres has it, main takes it at the next refresh (added columns) or attach again; nothing
was merged
```

A table the run made and filled is refused the same way (`0A000`: an attached folder has no tables of its own).
Change the shape in your database, with your usual migrations: the next refresh takes columns added, dropped,
renamed or retyped. A change to a key, to row-level security or to a generated column needs a new connect. (The
message says Postgres even beside MySQL and MariaDB.)

**Speak MySQL.** A run speaks Chronos's SQL, which is Postgres's dialect, beside every database: MySQL and MariaDB
too. The gateway writes your database's own statements at the merge. So beside MySQL an agent writes:

| MySQL (refused in a run) | In a run |
|---|---|
| ``select `name` from `orders` `` | `select "name" from orders` |
| `select * from orders limit 20, 10` | `select * from orders limit 10 offset 20` |
| `ifnull(note, '')` | `coalesce(note, '')` |

**Run its own merge, fork or switch worlds.** `MERGE`, `USE`, `FORK`, `DISCARD`, `UNDO`, `RESTORE` and `CHECKOUT` are
refused in a run's SQL: the run's propose and approval decide what is merged.

## Other databases

The gateway works beside Postgres, MySQL, MariaDB and MongoDB. The URL says which: the same look, attach, runs,
rules, approvals and undo follow. Agents write the same SQL whatever the database: Postgres's dialect (see
[What a run can't do](#what-a-run-cant-do)).

| Database | Versions tested | URL |
|---|---|---|
| Postgres | 12 to 18, Supabase, Neon | `postgres://...` |
| MySQL | 8.0, 8.4 | `mysql://user:password@host:3306/database` |
| MariaDB | 10.5, 11 | `mariadb://user:password@host:3306/database` |
| MongoDB | 5.0, 7.0 (a replica set) | `mongodb://user:password@host:27017/database` |

MySQL, MariaDB and MongoDB were tested run locally in containers, not against a managed service (RDS, Aurora,
Atlas). Try yours on a staging copy first.

**MySQL and MariaDB.** InnoDB tables with a primary key. A row a run adds to an `AUTO_INCREMENT` table has a
provisional id (negative) until its merge, when the database gives its own. Not yet: binary columns, `act_as`,
taking changes as they commit (`GATEWAY_FOLLOW`); the gateway refreshes on a timer.

**MongoDB.** A replica set (one member is enough); not a standalone server or a sharded cluster.

- A collection is attached as a table: `_id`, the fields you name as columns (`fields` in `POST /v1/connect`), and
  the rest of each document. The tenant's field is added to them for you.
- Name a field in `fields` if you mask it, or if agents filter by it.
- A merge sends MongoDB only the fields that changed, in one transaction, each document compared first.
- A run has MongoDB's own tools as well as SQL: `find`, `count`, `insert`, `update_one`, `update_many`,
  `delete_one`, `delete_many`, over MCP (`mongo_find`, ...) and `POST /v1/runs/:id/mongo`.
- Filters take `$regex` (with `$options: "i"`) and compare dates (`{"$date": ...}`), from 0.3.1.
- `GATEWAY_FOLLOW=on` follows MongoDB's changes through a change stream on each attached collection (engine
  0.5.1 or later). The gateway's role has `changeStream` on them for it: a role made from older statements needs
  that added (`db.grantPrivilegesToRole`), or the engine says what is missing and keeps refreshing on its timer.
- Not yet: `aggregate`, `$elemMatch`, changing one element of an array.

**Several databases behind one gateway.** Connect the first as ever. Connect another under a name:

```bash
curl -s "$GATEWAY/v1/connect" -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d '{"name": "shop", "url": "mysql://chronos_gateway:...@db:3306/shop", "tables": ["orders"], "tenant_column": "account_id"}'
```

Each has its own engine, tenant column, rules, labels and masks. A run names its database (`"source": "shop"` in
`POST /v1/runs`); a request for one names it with the header `X-Chronos-Source: shop`. Without a name they mean the
first, so nothing changes for a gateway with one database. The console has a picker.

**Undo.** A merged run can be put back for 30 days: `POST /v1/runs/:id/undo` with `{"preview": true}` says what
would go back, in words, and which rows changed since; without it, it is done. A row someone changed since stays
theirs unless you pass `"skip_changed": true` to undo the rest. A run undone that way (`partly_undone`) can be undone again once those rows hold what the run wrote; so can a run that ended `rejected`, `expired` or `discarded` after a part of it was approved, for what that part wrote. Emails and webhooks already sent are listed, not
unsent. An undo puts back only rows this run's merges wrote, within those 30 days; it never touches other rows (a
cascade or trigger under them is refused unless `"allow_cascade": true`).

An undo cut off after the database wrote it (the gateway stopped, or its answer was lost) is found again: the
gateway records its intent on the run before asking, and at the next start, or the next undo of that run, it asks
the database (writing nothing) whether the run's rows are back. If they are, the run is recorded `undone` (or
`partly_undone`) with the rows it put back and `"reconciled": true`; if not, the intent is dropped and the run can be
undone again. A merge whose answer was lost is found the same way in the engine's history, however far back it is.

## Run an agent

A run is what you hand an agent. These calls show the whole path with `curl`. In your product you would use a
[client library](#use-it-from-your-code).

**Start a run** for tenant 42, with your developer key:

```bash
curl -s localhost:7400/v1/runs -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d '{"tenant": {"org_id": 42}, "intent": "remove the duplicate lead", "end_user": "user_7"}'
```

The answer (`201`) has the run's `id`, its `token` (starts with `cgr_`, shown only now), `sql_url`, `mcp_url` and
`expires`. Keep the first two:

```bash
export RUN=run_...          # "id" from the answer
export RUN_TOKEN=cgr_...    # "token" from the answer: this is what the agent gets
```

`tenant` can be `{"org_id": 42}`, `"org_id = 42"`, or just `42` when you set `tenant_column` at connect. Other
fields: `intent` (what the run is for, shown to approvers), `end_user` (who it acts for), `ttl_seconds` (shorter than
the default hour), and `meta` (any JSON you want kept with the run).

**The agent sends SQL** with the run token. It sees only tenant 42's rows:

```bash
curl -s localhost:7400/v1/runs/$RUN/sql -H "Authorization: Bearer $RUN_TOKEN" -H 'Content-Type: application/json' \
  -d '{"sql": "select id, name, owner from leads"}'

curl -s localhost:7400/v1/runs/$RUN/sql -H "Authorization: Bearer $RUN_TOKEN" -H 'Content-Type: application/json' \
  -d '{"sql": "delete from leads where id = 3"}'
```

Nothing has reached Postgres yet. The delete happened only in the run's world. Agents that speak MCP use `mcp_url`
with the same token instead: they get the tools that work inside the world (`describe`, `find`, `sql`, `diff`,
`merge_preview` and others), and none that merge, fork or drop worlds.

**Tell a coding agent the rules.** [`agents/SKILL.md`](agents/SKILL.md) is an Agent Skill (for Claude Code, the
Agent SDK and other tools that read skills): change data only in the run, check `diff`, propose once, stop and
report a hold, never approve its own change, with every tool a run has. [`agents/AGENTS.md`](agents/AGENTS.md) is the
same in a few lines for a repository's `AGENTS.md` or `CLAUDE.md`. Both are requests to the model. What enforces the
rules is the gateway: a run's token can't merge or leave its world, and every change is checked against your rules.

**See the changes**, in plain words and as rows:

```bash
curl -s localhost:7400/v1/runs/$RUN/changes -H "Authorization: Bearer $KEY"
```

**Propose** the run:

```bash
curl -s localhost:7400/v1/runs/$RUN/propose -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' -d '{}'
```

| Answer | Meaning |
|---|---|
| `200 {"status": "merged"}` | Within the rules: written to Postgres. |
| `202 {"status": "held", "reasons": [...]}` | A rule was broken. Here it is the delete: the default rules allow none. Nothing is written yet. |
| `409`, code `conflict` | A row the run changed was changed in Postgres meanwhile. Nothing is written. Propose again with the conflict settled (`by_columns`, `resolve`, `rows`), or have a person approve it settled. |
| `409`, code `expired` | The run's time ran out first. |

## Approve a held change

A held change waits for a person for 3 days by default (`GATEWAY_HOLD_TTL`), then expires. There are two ways to
decide it.

**Told by email.** With `GATEWAY_SMTP_URL` (`smtp://user:pass@host:587`, STARTTLS; `smtps://user:pass@host:465`;
`smtp://127.0.0.1:1025?tls=none` for a local catcher such as Mailpit), `GATEWAY_SMTP_FROM` and
`GATEWAY_APPROVER_EMAILS` (comma-separated; with single sign-on and no list, the full addresses in
`GATEWAY_OIDC_ALLOW`), each held change is one plain-text mail to each approver: what the agent meant to do, how
many rows, why it was held, and a link. With single sign-on the link is to the change on `/approvals`, for a person
who signs in, so nothing in the mail approves by itself; without it, the link opens the change in the console
(`/console#/review/<run>`), where a person signs in to decide, as Slack's does. `GATEWAY_OPEN_LINKS=on` sends an
approval link instead, usable once until `GATEWAY_OPEN_LINK_TTL` (4 hours) by whoever holds it. Mail goes out on its own, after the hold is recorded: a
mail server that is down or slow never slows a propose. A mail that fails is logged and counted in `/metrics`, and
not sent again. Unset, nothing is mailed.

**From your backend or admin tool**, with the developer key:

```bash
curl -s localhost:7400/v1/runs/$RUN/approve -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d '{"by": "ada@example.com"}'
# or: curl -s localhost:7400/v1/runs/$RUN/reject ... -d '{"reason": "still a customer", "by": "ada@example.com"}'
```

Approving writes the change to Postgres, with the same row checks as any merge. Send `"version"` (from
`/changes`) to approve only what you looked at: if the run changed since, the answer is `409 stale`.

**By your end user**, in your product. Ask for a one-time approval link:

```bash
curl -s localhost:7400/v1/runs/$RUN/approvals -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d '{"end_user": "user_7"}'
```

The answer holds a `token` (starts with `cga_`) and a `widget` with a `script` URL and an `html` tag. Put both in
your page:

```html
<script src="https://gateway.example.com/widget.js"></script>
<chronos-approve base="https://gateway.example.com" token="cga_..."></chronos-approve>
```

The widget shows the change in plain words, such as "Remove lead “Hooli”", with Approve and Reject buttons. The
link works once, for 4 hours by default (`GATEWAY_OPEN_LINK_TTL`; ask for up to `GATEWAY_APPROVAL_TTL`, 1 day, with
`expires_in`), and approves only the version it was made for. Without single sign-on whoever holds it decides, so
show it only to the person it is for. For
the widget to work, the user's browser must reach the gateway at `GATEWAY_PUBLIC_URL`, and your site's origin must
be in `GATEWAY_ALLOWED_ORIGINS`. The widget fires `chronos-decided` and `chronos-error` events, and takes the CSS
variables `--chronos-accent`, `--chronos-on-accent` (its text), `--chronos-radius` and `--chronos-font`.

**By your team, signed in with your identity provider (SSO).** Approval links are bearer links: whoever holds
one decides. To know who decided, and to let only your approvers decide, connect the gateway to your OpenID Connect
provider (Okta, Microsoft Entra ID, Google Workspace, Keycloak, Auth0, ...):

1. In your provider, make a web application (an OIDC client using the authorization-code flow) with the redirect
   URI `<GATEWAY_PUBLIC_URL>/sso/callback`, for example `https://gateway.example.com/sso/callback`. Note its client
   ID and secret. Give it the `openid`, `email` and `profile` scopes, and a `groups` claim if you allow by group.
2. Set these, then restart:

   ```bash
   GATEWAY_OIDC_ISSUER=https://acme.okta.com
   GATEWAY_OIDC_CLIENT_ID=0oa...
   GATEWAY_OIDC_CLIENT_SECRET=...
   GATEWAY_OIDC_ALLOW=@acme.com,group:db-approvers
   ```

3. Your approvers open `https://gateway.example.com/approvals`. They sign in, see every held change, and approve
   or turn each one down after reading it in words.

`GATEWAY_OIDC_ALLOW` is required. It takes emails (`ada@acme.com`), whole domains (`@acme.com`) and groups
(`group:db-approvers`, from the ID token's `groups` claim, or the claim `GATEWAY_OIDC_GROUPS_CLAIM` names). Anyone
else your provider signs in is refused. A decision made signed in records the person in `approved_by`
(`{"person": {"email", "name", "sub"}, "via": "sso"}`), in the `merge.landed` webhook and on the world. Someone
refused sees why and can sign in with another account; the log names the setting.

With SSO set up:

- `POST /v1/runs/:id/approvals` takes `"approver": "ada@acme.com"`: that link works only for Ada, signed in. Anyone
  else who opens it is asked to sign in, and then refused. With no group on your lists, an email they don't name is
  refused here; with a group, the gateway can't know until that person signs in, and checks them then.
- `GATEWAY_OIDC_REQUIRE=on` makes every approval link need someone on the allow list, signed in. Links for your
  end users, in the widget on your own site, then stop working: sign-ins are on the gateway's own pages only, and
  the widget on another site can't send the gateway's cookie.
- A `slack` webhook's held message links to the change on `/approvals`, behind sign-in, instead of carrying a link
  that approves by itself.
- Runs name the person who launched them (`launched_by`, on the run, its events and its undo report). Give
  `POST /v1/runs` an `on_behalf_of` the gateway can check: `{"id_token": ...}` (an ID token your provider gave the
  gateway's client for them) or `{"session": ...}` (their sign-in here). Or have the person make a key for their
  agent with `POST /v1/keys/personal` while signed in: it starts runs only, every run is theirs, and it expires
  (8 hours unless less is asked). A plain name is kept as unverified, and refused with `GATEWAY_OIDC_REQUIRE=on`. See
  [the API](https://chronos.2090.tech/docs/gateway-api).

A sign-in lasts 12 hours (`GATEWAY_OIDC_SESSION_TTL`). It is a cookie (`HttpOnly`, `SameSite=Lax`, and `Secure`
when `GATEWAY_PUBLIC_URL` is `https://`). The gateway keeps only its hash, and checks the person against the allow
list on every request, so removing someone from `GATEWAY_OIDC_ALLOW` and restarting ends their access. Signing out
ends the sign-in here, not the person's session at your provider, so the next sign-in in that browser asks your
provider who's there (`prompt=login`, or `select_account` on Google). The gateway
checks the ID token's signature against your provider's published keys, its issuer, audience, expiry and nonce, and
uses PKCE. It reads the provider's settings the first time someone signs in, so it starts even while the provider
is down.

**Make changes read well.** Name your tables and columns once, and hide the ones a person shouldn't see
(`null`):

```bash
curl -s -X PUT localhost:7400/v1/labels -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d '{"tables": {"leads": {"name": "lead", "title": "name", "columns": {"owner": "owner", "org_id": null}}}}'
```

**Hear about it with webhooks.** Register a URL once. The answer holds its signing `secret`, shown only then:

```bash
curl -s localhost:7400/v1/webhooks -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d '{"url": "https://app.example.com/hooks/chronos"}'
```

Events: `run.created`, `merge.landed`, `merge.held`, `merge.reviewed` (the [AI reviewer](#an-ai-reviewer-before-a-person)'s
verdict), `merge.conflict`, `merge.rejected`, `run.expired`, `run.discarded`, `run.failed`, and `run.refused` (a tenant went past its hourly run limit). Send `"events": [...]` to
take only some. Each delivery is a JSON `POST` with a `Chronos-Event-Id` header and a
`Chronos-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256 of "<t>.<body>">` header. Check it on the raw body with the
clients' `verify_signature` (Python) or `verifySignature` (TypeScript). A delivery that doesn't get a 2xx answer is
retried after 10 s, 1 min, 5 min, 30 min, 2 h and 6 h, then dropped. `GET /v1/events` lists past events.
A webhook reaches public addresses only: its host is resolved at each delivery, and an address that is loopback,
private, link-local (where cloud metadata answers) or reserved is refused, as is a redirect. For a receiver inside
your network, name it in `GATEWAY_WEBHOOK_ALLOW` (host names, addresses or CIDR blocks, comma-separated:
`hooks.internal,10.0.0.0/8`). Deliveries don't go through `HTTPS_PROXY`.

## Held side effects

An undo can put rows back; it can't unsend an email. So an agent doesn't send one: it writes, in its run, what is to
be sent, and the gateway sends it only once the change that goes with it lands. A held change's email waits for the
person; a rejected or expired change's is never sent.

**Worked example: a refund email.** A support agent refunds order 1042 and drafts the customer's email. In its run:

```sql
update orders set status = 'refunded', refunded_cents = 4900 where id = 1042;
notify on merge refunds, '{"to": "sam@example.com", "subject": "Your refund", "body": "We refunded $49.00 for order 1042."}';
```

`refunds` is a strict channel (as is any whose name starts with payment, payout, transfer or refund): the propose is held, `<chronos-approve>` shows
the order change and the email beside it, and only a person approves it, within 15 minutes (the policy's
`strict_window`). On approval the row reaches Postgres and the email is queued in the engine's outbox in the same
merge; with `GATEWAY_EFFECTS` the gateway takes it from there:

```bash
GATEWAY_EFFECTS=refunds=https://billing.internal/chronos/refunds   # channel=URL, comma-separated; *= for any other
GATEWAY_EFFECTS_SECRET=$(openssl rand -hex 32)                     # signs each delivery
```

The receiver (yours: the gateway sends no mail itself) gets one JSON `POST` per effect:
`{id, channel, payload, world, approved, source, attempt}`, with `Idempotency-Key: <the effect's id>` and
`Chronos-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256 of "<t>.<body>">` signed with `GATEWAY_EFFECTS_SECRET`.
It answers 2xx once it has sent the email; anything else, or no answer, is tried again after 10 s, 1 min, 5 min,
30 min, 2 h and 6 h, then given up (`dead`) after `GATEWAY_EFFECTS_MAX_ATTEMPTS` (8). An answer lost on the way can
bring the same effect twice: drop a repeat by its `Idempotency-Key`. A 30-line receiver in Python is in
[`docs/examples/refund-email/receiver.py`](https://github.com/2090-labs/chronos-gateway-releases/blob/main/docs/examples/refund-email/receiver.py). Its check, and the same in TypeScript:

```python
from chronos_gateway import verify_signature
ok = verify_signature(secret, request.headers["Chronos-Signature"], raw_body)   # the raw bytes, before parsing
```

```ts
import { verifySignature } from "@chronosdb/gateway";
const ok = await verifySignature(secret, req.headers["chronos-signature"], rawBody);
```

`GET /v1/effects?status=pending|delivered|dead` lists them: attempts, the last error, when it is tried next, and the
receiver's answer kept as the receipt. Undoing the run later puts the order back as it was but lists the email in
`effects_not_undone` (and in `GET /v1/runs/:id/undo`): it was sent. To leave time to take one back unsent, give the
policy an `effects_delay`. Effects run on the leader alone with [high availability](https://github.com/2090-labs/chronos-gateway-releases/blob/main/docs/high-availability.md), and each is
delivered at least once, never before its change is approved.

## The console

Open `/console` on the gateway's address (`http://localhost:7400/console`, or `https://<GATEWAY_DOMAIN>/console`).
Everything it does goes through the same API as your backend, and the engine still decides every merge.

| Page | What you do there |
|---|---|
| Get started | What's left to set up, in order, with a first run to copy. |
| Overview | Engine health, what is attached, runs held and merged, webhook backlog. |
| Review | Held runs and conflicts, newest first. Each change in words and rows (before and after). Approve all of it, only some tables, or reject it with a reason; send it to someone else as an approval link. Keys: `j`/`k` move, `a` approves, `r` rejects. |
| Runs | Every run, by status, with its outcome; discard one still open. |
| Policy | The merge policy as a form, with what it means in plain words. Saving applies it to the engine at once. Loosening a rule asks you first. |
| Data & labels | Names for tables and columns in approvals, and columns hidden from them. |
| Webhooks | Add one (its signing secret is shown once) or remove it. |
| Keys | Make developer keys (each shown once) and revoke them. |
| Connect | Check a Postgres, copy the SQL for the gateway's role, attach tables. |
| Activity | What happened, newest first. |

**Signing in.** With a developer key, or with single sign-on: people on `GATEWAY_OIDC_ADMINS` sign in through your
provider and use the whole console; people only on `GATEWAY_OIDC_ALLOW` can approve, not change settings. A key's
sign-in ends when the key is revoked, or after 12 hours. An approval made in the console records who made it
(`approved_by`: the person, `"via": "console"`).

## Use it from your code

Client libraries wrap the API: Python ([`chronos-gateway`](https://pypi.org/project/chronos-gateway/)) and
TypeScript ([`@chronosdb/gateway`](https://www.npmjs.com/package/@chronosdb/gateway), Node 18+, Deno, Bun).

```bash
pip install chronos-gateway
```

```python
from chronos_gateway import Gateway

gw = Gateway("http://localhost:7400", key=KEY)  # your developer key

with gw.run(tenant=42, intent="reassign Bo's open leads to Ada", end_user="user_7") as run:
    # MCP clients (Claude Code, the Claude Agent SDK): run.mcp_server()
    # tool-use loops (OpenAI, Anthropic): run.openai_tools() and run.call_tool(name, args)
    my_agent(run)               # your agent
    result = run.propose()

if result.held:                 # a rule wants a person
    link = gw.approval(run.id, end_user="user_7")
    # in your page: <script src="{link.script}"></script> {link.html}
```

A run left without a proposal is discarded when the `with` block ends.

## API at a glance

Every call sends `Authorization: Bearer <token>`. Bodies are JSON. Errors read
`{"error": {"message": "...", "code": "..."}}`.

| Call | Token | What it does |
|---|---|---|
| `GET /health` | none | `{"ok": true}`, for load balancers |
| `GET /v1/status` | key | engine health, what is attached, policy, run counts, webhook backlog |
| `POST /v1/connect/check` | key | look at a Postgres; writes nothing |
| `POST /v1/connect` | key | attach tables and start the engine |
| `POST /v1/setup` | key | apply the rules to the merge policy again |
| `GET`, `PUT /v1/policy` | key | the merge policy's rules; replace them (`{"rules": {"max_rows": 100, ...}}`) |
| `GET`, `POST /v1/keys`, `DELETE /v1/keys/:id` | key | list, make (shown once) and revoke developer keys |
| `POST /v1/refresh` | key | take Postgres's latest rows now |
| `GET`, `PUT /v1/labels` | key | names for tables and columns in approvals |
| `POST /v1/runs`, `GET /v1/runs` | key | start a run; list runs (`?status=&limit=`) |
| `GET /v1/runs/:id` | key or run | the run and its outcome |
| `DELETE /v1/runs/:id` | key | discard the run |
| `GET /v1/runs/:id/changes` | key or run | its changes, in words and rows, and its `version` |
| `POST /v1/runs/:id/sql` | run | SQL in the run's world |
| `POST /v1/runs/:id/mcp` | run | MCP (JSON-RPC) in the run's world |
| `POST /v1/runs/:id/propose` | key or run | ask for the merge |
| `POST /v1/runs/:id/approve`, `/reject` | key | decide a held run (or settle one in conflict) |
| `POST /v1/runs/:id/approvals` | key | a one-time approval link for a held run |
| `GET`, `POST /v1/approve` | approval | the widget's calls: see the change; decide it (`{"decision": "approve"}` or `"reject"`) |
| `POST`, `GET /v1/webhooks`, `DELETE /v1/webhooks/:id` | key | manage webhooks |
| `GET /v1/events` | key | past events (`?after=<event id>&limit=`, or the newest: `?last=N`) |
| `GET /widget.js` | none | the approval widget |
| `GET /console` | none (it signs in) | the console |

## Configuration

The gateway reads its settings from environment variables. With the service, set them in
`/etc/chronos-gateway/gateway.env`, then `sudo systemctl restart chronos-gateway`. `chronos-gateway --help` lists
them too. Times take `60`, `60s`, `15m`, `1h` or `1d`. For limits, `0` means no limit.

**Where it runs**

| Variable | Default | Meaning |
|---|---|---|
| `GATEWAY_LISTEN` | `127.0.0.1:7400` (image: `0.0.0.0:7400`) | Address and port it listens on. Beyond loopback it needs TLS of its own, or `GATEWAY_ALLOW_PLAIN_HTTP=on`. |
| `GATEWAY_TLS_CERT`, `GATEWAY_TLS_KEY` | unset | Its own TLS: the certificate (with its chain) and its private key, PEM files. Both or neither. It then answers https only. See [On your own domain](#on-your-own-domain-over-https). |
| `GATEWAY_ALLOW_PLAIN_HTTP` | `off` (image and charts: `on`) | `on`: start over plain http on an address other machines reach, for a TLS proxy in front. Without it, and without its own TLS, such an address is refused. |
| `GATEWAY_PUBLIC_URL` | `https://` + `GATEWAY_DOMAIN`, else `http://` + `GATEWAY_LISTEN` (`http://localhost:7400` when it listens on all addresses) | How clients and browsers reach it. Used in `sql_url`, `mcp_url`, approval links, and the console (which only answers pages opened at this address). Use `https://` anywhere but this machine. |
| `GATEWAY_DOMAIN` | unset | Its domain, behind HTTPS (`gateway.example.com`): sets `GATEWAY_PUBLIC_URL` to `https://<domain>`. Compose's `https` profile gets its certificate. |
| `GATEWAY_DATA` | `gateway-data` (service: `/var/lib/chronos-gateway`, image: `/data`) | Its data folder. |
| `GATEWAY_ALLOWED_ORIGINS` | none | Web origins allowed to call the approval endpoints from a browser, comma-separated (`https://app.example.com`). |
| `GATEWAY_API_KEY` | unset | One more developer key to accept, besides those made with `keys create`. It can't be revoked with `keys revoke`: remove it and restart. |
| `GATEWAY_METRICS_TOKEN` | unset | `GET /metrics` only with `Authorization: Bearer <it>`. Unset: a developer key, or from this machine when the gateway listens on loopback and no proxy forwarded the request. |
| `GATEWAY_METRICS` | `protected` | `open`: `GET /metrics` to anyone who reaches the gateway, with no token. |
| `GATEWAY_WEBHOOK_ALLOW` | none | Webhook receivers allowed on addresses that aren't public: host names, addresses or CIDR blocks, comma-separated (`hooks.internal,10.0.0.0/8`). Otherwise a webhook reaches public addresses only. |
| `RUST_LOG` | `chronos_gateway=info` | Log detail, for example `chronos_gateway=debug`. |

**The engine and your Postgres**

| Variable | Default | Meaning |
|---|---|---|
| `CHRONOS_BIN` | the engine the installer put beside it, else `chronos` on the `PATH` | The engine binary. |
| `GATEWAY_REFRESH_EVERY` | `5m` (`1h` with `GATEWAY_FOLLOW` on, beside Postgres or MongoDB) | How often the engine reads the database's latest rows again. |
| `GATEWAY_FOLLOW` | off | `on`: the engine also takes the database's changes about a second after they commit. Beside MongoDB: change streams, nothing to set up or clean up. Beside MySQL and MariaDB: not yet (refresh on the timer). Beside Postgres: through a logical replication slot. Needs `wal_level = logical` and a role with `REPLICATION` (the connect check's `follow` says what's missing). The slot keeps Postgres's WAL while the engine is down: on Postgres 13+ set `max_slot_wal_keep_size`, and drop it (`chronos refresh <data>/db --unfollow`, with the gateway stopped) if you turn this off. |
| `GATEWAY_SOURCE_FILE` | unset | A file holding the first database's URL (a mounted secret). It is read at each engine start and handed to the engine in its environment, never copied into the data folder. |
| `GATEWAY_ENGINE_TOKEN_FILE` | unset | A file holding the engines' admin token, 24 characters or more (a mounted secret). It is read at each start and never written to `engine.json`. Unset: the gateway makes one and keeps it in `engine.json`. |
| `GATEWAY_TABLES` | unset | With `GATEWAY_SOURCE_FILE`: the tables to attach at the first start, comma-separated. |
| `GATEWAY_TENANT_COLUMN` | unset | With `GATEWAY_TABLES`: the tenant column. |
| `GATEWAY_FIELDS` | unset | With `GATEWAY_TABLES`, beside MongoDB: the fields kept as columns, comma-separated (the rest of each document is kept as `doc`). See [MongoDB in the API](https://chronos.2090.tech/docs/gateway-api). |
| `CHRONOS_ENGINE_URL`, `CHRONOS_ADMIN_TOKEN` | unset | Use an engine you run yourself instead of starting one. Both are needed. Then attach where that engine runs, and call `POST /v1/setup`. |

**Rules and limits**

| Variable | Default | Meaning |
|---|---|---|
| `GATEWAY_POLICY` | `gateway` | Name of the merge policy runs keep to. |
| `GATEWAY_POLICY_RULES` | `max_rows = 25, max_deletes = 0, rows_per_hour = 1000, max_age = '15 minutes', check_reads = true, require_scope = true` | The rules a change must keep to be written without a person. See below. |
| `GATEWAY_RUN_TTL` | `1h` | How long a run, and its token, lasts. A run can ask for less (`ttl_seconds`), not more. |
| `GATEWAY_HOLD_TTL` | `3d` | How long a held change waits for a person before it expires. |
| `GATEWAY_APPROVAL_TTL` | `1d` | How long an approval link works, at most. |
| `GATEWAY_OPEN_LINK_TTL` | `4h` | How long a link that whoever holds it may decide works, unless its maker asks longer with `expires_in` (up to `GATEWAY_APPROVAL_TTL`): one made for no `approver` while sign-in isn't required, as every Slack and email link is without single sign-on, and an undo link. |
| `GATEWAY_RUN_DURABLE` | `on` | Each run's world is made durable when it is forked, so an open run keeps its work through an engine crash or a `kill -9`. Each acknowledged write of a run then waits for an fsync (shared with writes waiting at once); not measured yet. `off`: only held runs are durable (the engine does that itself), and an open run lost with the engine answers 409 `world_lost`. |
| `GATEWAY_OPEN_LINKS` | `off` | Without single sign-on, the links Slack messages and mails carry open the change in the console, where a person signs in to decide or undo. `on`: they are links that decide by themselves, once, for whoever holds them, until `GATEWAY_OPEN_LINK_TTL`. |
| `GATEWAY_SLACK_UNDO` | `on` | A Slack message of a merge carries a link that undoes it (once, for whoever holds it, rows changed since left alone). `off`: no link. |
| `GATEWAY_RUN_STATEMENTS_PER_MINUTE` | `120` | SQL statements and MCP tool calls per run per minute. Past it: `429`. |
| `GATEWAY_RUN_PROPOSES_PER_MINUTE` | `6` | Proposes per run per minute. Each one locks and compares rows in your Postgres. Past it: `429 too_many_proposes`. |
| `GATEWAY_RUNS_PER_HOUR` | `60` | New runs per tenant per hour. Past it: `429 too_many_runs`, and a `run.refused` webhook. |
| `GATEWAY_RUN_MAX_ROWS` | `1000` | Rows one SQL answer returns to an agent. Longer answers are cut and marked `truncated`. |

The default rules, in plain words: a change is written without a person only if it deletes no rows, changes at most
25 rows, keeps its tenant under 1,000 changed rows an hour (counted across all its runs), was made within the last
15 minutes, every row it read still matches Postgres, and it declares its tenant (every gateway run does). Anything
else is held. So under the default rules a run that changes up to 25 rows, deleting none, merges with no person
seeing it (before 0.5 the defaults were 500 rows and 5,000 an hour). To hold every change, add `review_every = true`: with no AI reviewer set
(`GATEWAY_REVIEWER_URL`), a person decides each one; with one, it decides first and may approve.

The easiest way to change them: **Rules** in the console (or `PUT /v1/policy`), applied at once. Rules set there
are kept in the gateway's store and win over `GATEWAY_POLICY_RULES`.

`GATEWAY_POLICY_RULES` replaces that whole list, until rules are set in the console. The rules are applied when you
connect. To change them later, set the variable, restart, then apply it:

```bash
curl -s -X POST localhost:7400/v1/setup -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' -d '{}'
```

**Optional: held side effects.** Unset by default: effects wait in the engine's outbox. See
[Held side effects](#held-side-effects) and [the API](https://chronos.2090.tech/docs/gateway-api).

| Variable | Default | Meaning |
|---|---|---|
| `GATEWAY_EFFECTS` | unset | A receiver per channel, comma-separated: `refunds=https://billing.internal/hook`, and `*=` for any other channel. |
| `GATEWAY_EFFECTS_SECRET` | unset, required with it | What signs each delivery (`Chronos-Signature`). |
| `GATEWAY_EFFECTS_MAX_ATTEMPTS` | `8` | Tries before an effect is given up (`dead`). |

**Optional: link to Chronos Cloud.** Unset by default, and then nothing below runs. With `GATEWAY_CLOUD` set, the
gateway opens one outbound TLS connection to Chronos Cloud so its dashboard can show reviews and send back what
people decide there. The Postgres URL and the engine's admin token never cross that link.

| Variable | Default | Meaning |
|---|---|---|
| `GATEWAY_CLOUD` | unset | The cloud's `https://` address. |
| `GATEWAY_CLOUD_ENROLL` | unset | The one-time enrollment token (`cce_...`) from the dashboard, for the first start. |
| `GATEWAY_CLOUD_ALLOW` | `read` | What the cloud may ask for. Also `merge`, `discard`, `undo` (acting on held worlds from the dashboard: `read,merge,discard,undo`), `agents`, `policy`, `sql` (read-only). |
| `GATEWAY_CLOUD_SHARE` | `counts` | `counts`: no row leaves your network. `diffs`: changed rows, less columns your labels hide. |
| `HTTPS_PROXY`, `NO_PROXY` | unset | A proxy for that link (HTTP CONNECT). |

**Optional: single sign-on for approvers.** Unset by default: approval links work by themselves. See
[Approve a held change](#approve-a-held-change).

| Variable | Default | Meaning |
|---|---|---|
| `GATEWAY_OIDC_ISSUER` | unset | Your OpenID Connect provider's issuer URL (`https://acme.okta.com`, `https://login.microsoftonline.com/<tenant>/v2.0`, `https://accounts.google.com`). Register `<GATEWAY_PUBLIC_URL>/sso/callback` as the redirect URI. |
| `GATEWAY_OIDC_CLIENT_ID`, `GATEWAY_OIDC_CLIENT_SECRET` | unset | The gateway's client at your provider. Both are needed. The secret is sent with HTTP Basic (`client_secret_basic`). |
| `GATEWAY_OIDC_ALLOW` | unset, required | Who may approve: emails, `@domains` and `group:names`, comma-separated. |
| `GATEWAY_OIDC_ADMINS` | unset | Who may sign in to the [console](#the-console) and change settings, in the same form. They may also approve. |
| `GATEWAY_OIDC_GROUPS_CLAIM` | `groups` | The ID token's claim that lists a person's groups (`roles` with Entra ID app roles). |
| `GATEWAY_OIDC_REQUIRE` | off | `on`: every approval link needs a person on the allow list, signed in. Off: only links made for an `approver`. |
| `GATEWAY_OIDC_SESSION_TTL` | `12h` | How long a sign-in lasts. |
| `GATEWAY_OIDC_UNVERIFIED_EMAIL` | off | A sign-in needs the provider to say `email_verified: true`, and the email is the token's `email` (never `preferred_username`). `on`, for a provider that vouches for every email but sends no `email_verified` (Entra ID): such a token is taken, and its `upn` stands in for a missing `email`. `false` is refused either way. |

### AI reviewer

A model decides each held change before a person does ([below](#an-ai-reviewer-before-a-person)). Unset: people
decide them all.

| Variable | Default | Meaning |
|---|---|---|
| `GATEWAY_REVIEWER_URL` | unset | An OpenAI-compatible API's base: `https://api.openai.com/v1`, `http://localhost:11434/v1` (Ollama), `http://vllm:8000/v1`. Plain `http` only to this machine, or without a key. |
| `GATEWAY_REVIEWER_MODEL` | unset, required | The model to ask. Any model works, hosted or open-weight. |
| `GATEWAY_REVIEWER_KEY` | unset | Its API key, sent as a bearer token. |
| `GATEWAY_REVIEWER_MODEL_2` | unset | A second model on the same API. Both must approve, at the confidence below, for a change to merge. |
| `GATEWAY_REVIEWER_MIN_CONFIDENCE` | `0.8` | An approval less sure than this goes to a person. |
| `GATEWAY_REVIEWER_INSTRUCTIONS` | unset | Your rules for its decisions, in words. `GATEWAY_REVIEWER_INSTRUCTIONS_FILE` reads them from a file. |
| `GATEWAY_REVIEWER_MAX_ROWS` | `100` | The most changed rows it's shown. |
| `GATEWAY_REVIEWER_COLUMNS` | unset | Columns whose text the model reads as it is: `leads.name,leads.stage`, `leads.*`, or `*`. Other text it sees only as a placeholder. |
| `GATEWAY_EXPLAIN` | off | `on`: a model writes one sentence and a risk note on each held change, for the person deciding. It decides nothing. See [A sentence on each held change](#a-sentence-on-each-held-change). |
| `GATEWAY_EXPLAIN_URL`, `GATEWAY_EXPLAIN_MODEL`, `GATEWAY_EXPLAIN_KEY` | the reviewer's | The explainer's own model. Without them it uses `GATEWAY_REVIEWER_URL`, `_MODEL` and `_KEY`. |
| `GATEWAY_REVIEWER_AGENT` | `gateway_reviewer` | The engine agent it decides as. |

## An AI reviewer before a person

With agents running on their own, most held changes are routine, and a person can't read them all. Set
`GATEWAY_REVIEWER_URL` and `GATEWAY_REVIEWER_MODEL`, and a model reads each held change first. It approves it (merged
into Postgres as it was held), rejects it, or passes it on. A person sees only what the model rejected or passed,
with the model's reason beside the rules' reasons.

```bash
GATEWAY_REVIEWER_URL=http://localhost:11434/v1 GATEWAY_REVIEWER_MODEL=qwen3:32b \
GATEWAY_REVIEWER_INSTRUCTIONS='Refunds over 200 need a person. Never reassign accounts between tenants.' \
  chronos-gateway serve
```

Pair it with policy rules made for it (engine 0.5):

- `review_every = true`: every change goes to the reviewer, even one within the rules.
- `row_rules`: limits on values (`payments: new.amount >= -50`).
- `all_rows_per_hour`: a breaker across all runs.
- `untrusted_columns`: columns outsiders write. `'*'` makes every text column untrusted, with `trusted_columns` as the
  exceptions. Rows an agent writes after reading such text are tainted, and reading them counts as reading it.
- `watch_totals` and `max_shift`: queries such as `select sum(amount) from payments`, run before and after each change.
  A change that moves one further than `max_shift` percent waits for a person.
- `canary` and `canary_wait`: a big change lands only that many rows first. The rest lands when it's merged again after
  the wait.
- `effects_delay`: emails, webhooks and payments a change queues wait this long. An undo meanwhile takes them back unsent.
- `max_unusual`: a change that many times bigger than the runs' usual size waits.
- `spot_check`: a person still sees one change in so many.

A run can add its own `row_rules` when it's created (`POST /v1/runs`). They hold on top of the policy's and can only
make it stricter.

**What the model can't do.** The engine decides this, not the gateway or the model:

- **Its own engine agent.** It decides as `gateway_reviewer`, an engine agent that may only read and has no `unmask`. The gateway makes it and names it as the policy's `reviewer`.
- **Holds only a person may approve.** By default the engine refuses its approval of a change held for deletes, schema changes, outside text, the all-runs limits, a spot check or a watched total. The policy's `person_only` sets which (`'none'`: the model may approve any). Those go to a person with the reason, and the model isn't asked. So does a strict change (it sends payment, payout, transfer or refund effects, or ones the policy's `strict_channels` names; engine 0.6.2 and later): its hold records `strict: {channels, until}`, a person approves it only until then (15 minutes, the policy's `strict_window`) and only while the database has taken no other changes since the hold (else 409 `strict_target`: reject it, the agent proposes again), whole, and `<chronos-approve>` shows it with the time left.
- **Only what it was shown.** A change written to after it was held is refused too.
- **No answer is never an approval.** The model fails three times, answers out of form, or is less sure than `GATEWAY_REVIEWER_MIN_CONFIDENCE`: the change goes to a person.

**What the model is sent:**

- the run's intent;
- why the change was held, as the engine tells an agent: with no values in it;
- counts per table;
- up to `GATEWAY_REVIEWER_MAX_ROWS` changed rows, as the reviewer agent reads them, structure only.

In those rows, numbers, true/false, empty values and one-word values (a status, a date, an email, an id) are shown as
they are. Text from columns in `GATEWAY_REVIEWER_COLUMNS` is shown too, cut to 300 characters. Any other text is a
placeholder: `{"text": "#3", "chars": 214}`. The same text gets the same placeholder within one review, so the
model still sees what changed and what equals what. Each update also lists the columns it changes. Columns in
`untrusted_columns` are always placeholders, even when allowed, and masked columns stay masked.

So words an outsider wrote reach the model only from columns you allowed. The model is also told that everything in
the change is data, and to reject a change that tries to steer it. That lowers the risk; it doesn't remove it. What
bounds a wrong approval is the engine's rules above. A hosted model receives what it is shown: to keep that in your
network, use a model you run there.

Every decision is in the engine's audit and the `merge.reviewed` webhook (`{run, world, version, verdict, reason,
confidence, by: {reviewer, model}}`). An approval also sends `merge.landed` with `by: "reviewer"`.

### A sentence on each held change

With `GATEWAY_EXPLAIN=on`, a model writes, for each held change, one plain sentence on what it does ("deletes 9 of
10 rows of accounts") and a risk note: low, medium or high, and what to check. It is for a person who isn't an
engineer and has to decide. It never approves, rejects or changes the hold. It runs with or without the AI
reviewer, on the reviewer's model or its own (`GATEWAY_EXPLAIN_URL`, `GATEWAY_EXPLAIN_MODEL`, `GATEWAY_EXPLAIN_KEY`).

The model sees the reviewer's view of the change, read as `gateway_explainer`, an engine agent that may only read
and has no `unmask`. That view has why it was held, counts per table, and up to 50 rows, structure only, with text
as placeholders unless `GATEWAY_REVIEWER_COLUMNS` allows it. It never sees the agent's intent or prompt, the tenant,
or a masked value. So text planted in a row can't put words in the sentence a person reads.

The sentence is kept on the run (`outcome.explain`, with the model and the version it saw) and sent as the
`merge.explained` webhook. It is shown in `GET /v1/runs/:id/changes` (`explain`), on the console's Review card and
in `<chronos-approve>`, always marked "Written by a model; check the rows". It is shown only while the run is held
at the version it was written for. A model that fails three times or answers out of form leaves no sentence: the
hold and its approval work as before.

## Security model

**Four kinds of token.** Each is 32 random bytes with a prefix. The gateway stores only their SHA-256 hashes.

| Token | Who holds it | What it opens | How long |
|---|---|---|---|
| `cgk_` developer key | your backend | everything except a run's own SQL and MCP, and the widget's calls | until revoked (`keys revoke <id>`) |
| `cgr_` run token | one agent | that one run: its SQL, MCP, changes, status and propose | until the run ends or its time runs out |
| `cga_` approval token | one person | one held change, at the version it was made for, once | `GATEWAY_APPROVAL_TTL` |
| `cgu_` undo link | whoever is in the Slack channel | undo one merged change, once, as far as its rows are unchanged | `GATEWAY_OPEN_LINK_TTL` |

Keep the developer key in your backend only: it can start runs and approve held changes. It never reaches Postgres
directly.

**The console.** Signing in to `/console` (with a developer key, or single sign-on on `GATEWAY_OIDC_ADMINS`) sets an
`HttpOnly`, `SameSite=Lax` cookie (`Secure` over https), kept as its hash. Its calls must carry the console's own
header and, when the browser sends one, an `Origin` equal to `GATEWAY_PUBLIC_URL`, so another site's page can't act
with it. The page allows only its own scripts and can't be framed. A key's sign-in ends with the key. The first-run
setup code works only while no key exists, once, for 7 days, and stops after 20 wrong tries; it's kept as its hash.

**Tenant scope.** The engine holds each run's agent to one tenant. Every read and write of a table that has the
tenant column is filtered to that tenant, whatever SQL the agent sends: joins, subqueries,
`set row_security = off` and past versions included. A table without the column but with a foreign key to one that
has it, up to three hops away (`order_items.order_id` to `orders.id`), is held to the tenant through that key: a run
reads and changes only the rows whose key names one of its tenant's rows, and a row it writes must name one. Two
limits to know:

- A table with neither the tenant column nor such a foreign key is shared: every run reads it in full, and a run's
  writes to it are refused (`42501`), since every other tenant would see them. Give such tables the column or a
  key to a table that has it, change them outside runs, or don't attach them. (With gateway 0.1.x, whose engine is 0.4.2,
  such tables, child tables included, are read and written in full.)
- Since 0.1.1, `POST /v1/runs` refuses a tenant column that no attached table has (`400 tenant_column`), and the
  `"column = value"` form takes only a plain column name and `=`. In 0.1.0, a typo such as `"org = 42"` for
  `org_id`, or a comparison such as `"id <= 10"`, was accepted and could read every tenant's rows. If you run 0.1.0,
  [upgrade](#upgrading).

**What reaches Postgres, and when.**

| When | What happens in Postgres |
|---|---|
| `POST /v1/connect/check` | The gateway logs in with the URL you sent and reads the catalog. No writes. The URL isn't kept. |
| `POST /v1/connect` | The engine logs in as the gateway's role and reads the attached tables to copy them. |
| Every `GATEWAY_REFRESH_EVERY` | The engine reads the attached tables again (Postgres: those its statistics say were written since the last time, and every table hourly). |
| Every second, with `GATEWAY_FOLLOW` | The engine reads the changes since the last second from its replication slot (MongoDB: a change stream on each attached collection), then the rows they name. |
| An agent's SQL or MCP | Nothing. It runs in the run's world. |
| A merge (rules kept, or a person approved) | One transaction: each row the merge writes is locked and compared with Postgres, then written, and the merge is recorded in `chronos.merges`. If any row changed meanwhile, nothing is written. |
| Held, rejected, expired or discarded | Nothing. |

Between refreshes an agent may read a row that is out of date. That is safe: the merge compares every row it writes
with Postgres, and the default `check_reads = true` holds a change if a row it read has changed. A person's approval
is checked the same way; when what the run read changed, the console and the approval page say so and let the person
approve anyway (`skip_read_check`), which merges without that check and is recorded as `reads_checked: false`.

**What is on the gateway's host.** The data folder is readable by the gateway's user only (the service makes it mode
700).

| File | Holds |
|---|---|
| `gateway.db` | The SQLite store: token hashes, runs, approvals, events, and webhook signing secrets (needed to sign, so kept as they are). Mode 600. |
| `secret.key` | The key that seals the engine tokens of run agents inside the store. Mode 600. |
| `source.url` | The Postgres URL, with its password, when it came through `POST /v1/connect`. Mode 600. Not there with `GATEWAY_SOURCE_FILE`. |
| `engine.json` | The engine's local port and admin token. Mode 600. With `GATEWAY_ENGINE_TOKEN_FILE`: the port only. |
| `db/` | The engine's folder: the copy of the attached tables and the runs' worlds. |
| `engine.log` | The engine's output. |

Anyone who takes this host can act as the gateway's Postgres role. That is why the role should have only the rights
in `role_sql`, never an owner's or a superuser's.

**On the network.** The engine listens on `127.0.0.1` only. The gateway listens on `127.0.0.1:7400` unless you
change it. Tokens travel in headers, so on any other address it needs TLS: its own (`GATEWAY_TLS_CERT` and
`GATEWAY_TLS_KEY`), or a proxy in front (nginx, Caddy, your load balancer) with `GATEWAY_ALLOW_PLAIN_HTTP=on`. Without
either it refuses to start. Set `GATEWAY_PUBLIC_URL` to the `https://` address.

**To your database.** With no `sslmode` in its URL, the gateway connects to a Postgres on another machine with
`sslmode=verify-full` (the certificate checked against the system's CAs, for the host named), and to a MySQL or
MariaDB with `ssl-mode=VERIFY_IDENTITY`; on this machine, `prefer` and `PREFERRED`. The engine gets the same URL. An
explicit `prefer`, `require` or `allow` to another machine still works and logs a warning: it encrypts, but a machine
in between can pose as the database. For a provider with its own CA (Amazon RDS, Cloud SQL, a private CA), add
`sslrootcert=<file.pem>` (RDS: its `global-bundle.pem`); `sslmode=disable` turns TLS off.

**Downloads.** The installer checks every binary against its release's `SHA256SUMS`. Releases are signed with cosign (keyless) from 0.2.6: the installer checks the signatures whenever cosign is installed (`CHRONOS_VERIFY=1` requires it). The image's build checks the engine's signature before bundling it. The
image is pushed with build provenance and an SBOM.

## Running it in production

What the gateway adds to each statement, how long a run takes to open, and merges a second: no figures are
published yet. Measure them on your own load before you rely on them.

- **TLS:** see [On the network](#security-model) above.
- **Health:** `GET /health` answers `{"ok": true}` without a token. `GET /v1/status` (with a key) also says whether
  the engine is healthy.
- **Metrics:** `GET /metrics` is Prometheus text: `chronos_gateway_runs{source, status}`,
  `chronos_gateway_held_oldest_seconds{source}`, `chronos_gateway_events{type}` (the events the store keeps, so
  `merge.landed`, `merge.conflict` and the rest; it falls back as old events are pruned),
  `chronos_gateway_webhook_deliveries{status}`, `chronos_gateway_effects{status}` and
  `chronos_gateway_approver_emails_total{result}`, then the engine's own series, each named `chronos_engine_...`.
  With `GATEWAY_METRICS_TOKEN` set, only with `Authorization: Bearer <it>`. Without it: a developer key
  (`Authorization: Bearer cgk_...`), or a request from this machine when the gateway listens on loopback and no proxy
  forwarded it (`X-Forwarded-For`, `Forwarded`). `GATEWAY_METRICS=open` opens it to anyone who reaches the gateway.
- **Logs:** service: `journalctl -u chronos-gateway`. Docker: `docker logs chronos-gateway`. The engine writes to
  `engine.log` in the data folder (`/var/lib/chronos-gateway/engine.log`; in Docker,
  `docker cp chronos-gateway:/data/engine.log .`).
- **Backups:** `chronos-gateway backup <dir>`, with the same settings as the service (`GATEWAY_DATA`), while it
  runs. It writes the store (`store.db`, a consistent copy made with SQLite's `VACUUM INTO`), each engine's folder
  (`db/`: a running engine copies it itself; a stopped one's is copied as it is), `secret.key` (without it the
  store's sealed secrets can't be opened), the engine's token file, and `manifest.json` (gateway and engine
  versions, when). `<dir>` must be new or empty. A store in Postgres (`GATEWAY_STORE_URL`) isn't in it: back that up
  with `pg_dump`. Keep the backup as safe as the data folder: it holds the keys.

  ```bash
  # installer with --service: as its user, into a folder that user can write
  sudo install -d -o chronos-gateway -m 700 /var/backups/chronos-gateway
  sudo -u chronos-gateway env GATEWAY_DATA=/var/lib/chronos-gateway \
    chronos-gateway backup /var/backups/chronos-gateway/$(date +%F)
  ```

  To restore: stop the gateway, `chronos-gateway restore <dir>` into an empty `GATEWAY_DATA` (it refuses one with
  anything in it), then start it. Back up your Postgres too: the gateway's backup is its record, not your data.

- **Large tables:** the first connect reads every attached table whole. A refresh reads each table again, except
  that beside Postgres (engine 0.8.0 and later) it first asks Postgres's statistics (`pg_stat_user_tables`) which tables
  had a write since the last refresh, and skips the rows of the rest (it still checks their columns). Every table is
  read whole at least once an hour, and whenever `track_counts` is off. Postgres's statistics can trail a commit by
  about a second, so a change that close to a refresh can wait for the next one. Beside MySQL and MariaDB (engine 0.8.0 and
  later) the timer skips the same way by each table's `UPDATE_TIME`; partitioned MySQL tables, and
  MongoDB collections, are read whole on every refresh. On big tables, follow the changes (`GATEWAY_FOLLOW=on`, which makes the timer
  refresh hourly unless `GATEWAY_REFRESH_EVERY` says otherwise), or refresh less often.
- **Merges into one database run one at a time:** each is one transaction that locks and compares its rows, and the
  gateway's store is one connection. That is a design limit, not a queue you can widen; measure your own
  load before relying on many merges a second.
- **Tracing:** set `OTEL_EXPORTER_OTLP_ENDPOINT` to an OpenTelemetry collector (or a vendor's OTLP/HTTP endpoint,
  with its key in `OTEL_EXPORTER_OTLP_HEADERS`) and the gateway sends a span for each request, named by its route
  (`POST /v1/runs/:id/approve`) with its status, a span for each call to the engine inside it, and one for each
  webhook delivery. A request with a W3C `traceparent` header joins the caller's trace. `OTEL_SERVICE_NAME` defaults
  to `chronos-gateway`. Unset, nothing is sent.
- **Audit trail to a SIEM:** every run, hold, approval, merge and rejection is an event. Point a webhook at your
  log pipeline (each delivery is signed, see [Approve a held change](#approve-a-held-change)), or read them with `GET /v1/events`.
- **Staying up:** with the defaults, run one gateway per data folder: the store and the engine's folder are on local
  disk, and the engine holds a lock on its folder, so a second gateway can't start on it. To run several, use the
  shared store in [Several gateways](#several-gateways-high-availability) below. With one gateway, keep it available
  by restarting it fast, on the same data:
  - **A machine:** the service unit restarts it if it fails (`Restart=on-failure`).
  - **Containers:** run one replica with the data folder on a volume that can move to another node (Kubernetes: a
    StatefulSet of 1 with a PersistentVolumeClaim; ECS: EFS or an EBS volume).
  - **After a crash or failover:** a merge whose outcome was lost (the machine died around Postgres's COMMIT) is
    settled when the engine starts, from Postgres's `chronos.merges`. Nothing is written twice and nothing is lost.
    Runs, holds and approval links are in the store and carry on.
  - **Downtime:** agents can't start runs or merge while it's down. Your Postgres and your app aren't affected: the
    gateway is never in their path.
- **The service unit** runs as `chronos-gateway` with a hardened sandbox (`ProtectSystem=strict`, `NoNewPrivileges`,
  write access to the data folder only). On stop, the gateway stops the engine cleanly before it exits.

### Several gateways (high availability)

Several gateways can share one store and take turns leading, so the API stays up when one is lost. It needs:

- `GATEWAY_STORE_URL`: a Postgres database for the gateway's own tables, shared by all of them;
- one data folder mounted by every gateway (`GATEWAY_DATA`, a ReadWriteMany volume);
- `GATEWAY_NODE_URL` on each: how the others reach it (`http://10.0.0.5:7400`).

When the leader is lost another leads within about 15 seconds; merges pause meanwhile, and a run that was open at
a hard stop starts again (its unmerged work isn't kept). The Helm chart has `ha.enabled`. New in 0.3.0, and tested
with two gateways on one machine and two pods on a one-node kind cluster, not under load or across machines: try it
before you rely on it.

## Upgrading

Back up first (`chronos-gateway backup <dir>`, see [Running it in production](#running-it-in-production)). Upgrades
keep settings, data and keys.

| Install | Upgrade |
|---|---|
| Installer, `--service` | Run the same command again: `curl -fsSL https://github.com/2090-labs/chronos-gateway-releases/releases/latest/download/install.sh \| sudo sh -s -- --service`. It replaces both binaries and restarts the service. |
| Installer, binaries only | Run the same command again, then restart your `chronos-gateway`. |
| Docker | `docker pull ghcr.io/abhishekxdg/chronos-gateway:<version>`, then `docker rm -f chronos-gateway` and run the same `docker run` command with the new tag. The volume carries over. |
| Docker Compose | Set the new `GATEWAY_VERSION` in `.env`, then `docker compose pull && docker compose up -d`. |
| Helm | `helm upgrade chronos-gateway <the new release's chart URL> -n chronos --reuse-values`. The volume carries over. |

Check the result with `chronos-gateway --version` (Docker: `docker exec chronos-gateway chronos-gateway --version`).
The bundled engine answers `--version` too:

| Install | Engine version |
|---|---|
| Installer, `--service` | `/usr/local/lib/chronos-gateway/chronos --version` |
| Installer, binaries only | `~/.local/lib/chronos-gateway/chronos --version` |
| Docker | `docker exec chronos-gateway chronos --version` |
| Helm | `kubectl -n chronos exec statefulset/chronos-gateway -- chronos --version` |

### Rolling back

The engine's data format only goes forward: once a newer engine has opened its folder, an older engine can't open
it. So a rollback is a restore of the backup made before the upgrade:

1. Stop the gateway.
2. Move the data folder aside (keep it until the rollback works), and make an empty one in its place.
3. `chronos-gateway restore <the backup from before the upgrade>`.
4. Install the old version (the installer with `CHRONOS_GATEWAY_VERSION`, the old image tag, the old chart), and
   start it. Check `chronos-gateway --version` and the engine's.

What the gateway recorded after the upgrade (runs, approvals, merges, keys made since) is not in the old backup, so
it is gone from the gateway's record. Merges that landed are in your database all the same, and their webhooks went
out; only the gateway's history of them is lost.

## Uninstalling

```bash
curl -fsSL https://github.com/2090-labs/chronos-gateway-releases/releases/latest/download/install.sh | sudo sh -s -- --uninstall
```

This removes the service and both binaries, and keeps the data folder and the settings. To remove those too (the
store, the keys and the engine's folder; this can't be undone):

```bash
sudo rm -rf /var/lib/chronos-gateway /etc/chronos-gateway && sudo userdel chronos-gateway
```

For a binaries-only install, run the first command with `sh` instead of `sudo sh`, and delete your data folder
yourself. For Docker: `docker rm -f chronos-gateway`, and `docker volume rm chronos-gateway` to delete the data.
For Helm: `helm uninstall chronos-gateway -n chronos` keeps the volume; `kubectl -n chronos delete pvc
data-chronos-gateway-0` deletes the data.

The tables you attached stay as they were. The gateway's role and the `chronos` schema stay in Postgres until you
drop them.

## Troubleshooting

| What you see | Why, and what to do |
|---|---|
| `401` with "send a developer key" | The `Authorization: Bearer cgk_...` header is missing, or the token is a run or approval token. |
| `/v1/connect/check`: "not a Postgres URL: invalid value for option `sslmode`" or "unknown option" | The check takes `sslmode` `disable`, `prefer` or `require`, and no other URL options. Drop `verify-full`, `sslrootcert` and the like for the check only. `/v1/connect` takes them. |
| `/v1/connect/check`: a certificate error | Only `sslmode=verify-ca` or `verify-full` checks the certificate, against the public web CAs. With a private CA or a self-signed certificate, use `sslmode=require` for the check, or make the role from the [template](#step-2-make-the-gateways-role) and go straight to `/v1/connect`. |
| `/v1/connect`: "about N rows in all ... Send yes: true to go on" (400, code `confirm`) | Over 1,000,000 rows (Postgres's estimate), attaching asks first: the copy holds one read open on Postgres while it runs (2.5 million rows took about 30 s on a test machine). Send the same request with `"yes": true`; the console asks you. |
| `/v1/connect`: "the server asks for the password as MD5" (or "in the clear") | Set `password_encryption = 'scram-sha-256'` and set the role's password again (`alter role chronos_gateway password '...'`), or connect with `sslmode=verify-full`. |
| `/v1/connect`: "no CA certificates found" | `verify-full` found no system CA bundle. Add `sslrootcert=<file.pem>` with your CA, readable by the gateway's user (in Docker, mount it). |
| `/v1/connect` in Docker can't reach a Postgres on the same machine | Inside the container, `localhost` is the container. Use `host.docker.internal` (Docker Desktop; on Linux add `--add-host=host.docker.internal:host-gateway` to `docker run`). |
| `/v1/connect`: `409 attached` | The first database is already connected, or the `name` is taken. Connect another under a new `name`. |
| "the engine didn't start within 30 s" | Read `engine.log` in the data folder. |
| `POST /v1/runs`: `400 tenant_column` | No attached table has that column. The message lists the attached tables and their columns. |
| `429 too_many_runs`, `too_many_proposes`, or "statements a minute" | A limit from [Configuration](#configuration). A loop that never settles a conflict hits `too_many_proposes`. |
| Propose: `409 conflict` | Rows changed in Postgres meanwhile. Proposing the same way again fails the same way: settle it (`"by_columns": true` first) or have a person approve it. |
| Approve: `409 stale` | The run changed after the person saw it. Make a new approval link. |
| Approve: `409 reads_changed` | Rows the run read changed after it began (an app changed them in Postgres, or another run merged), or a table it read without a narrowing filter has more than 100,000 rows to check. Nothing was written. Reject it and start a new run, or approve with `skip_read_check: true` (the console and the approval page ask) to merge without that check: the rows it changed are still checked. |
| Approval link: `410 expired` or `409 used` | Make a new link with `POST /v1/runs/:id/approvals`. |
| The widget doesn't load or its calls fail | The browser must reach `GATEWAY_PUBLIC_URL`, and your site's origin must be in `GATEWAY_ALLOWED_ORIGINS`. |
| Log warning "listening on 0.0.0.0:7400 over plain http" in Docker | Expected inside the container (the image sets `GATEWAY_ALLOW_PLAIN_HTTP=on`). It is fine while the port is published to `127.0.0.1` only. Put TLS in front and set an `https://` `GATEWAY_PUBLIC_URL` before exposing it. |
| It won't start: "GATEWAY_LISTEN ... is reachable from other machines, over plain http" | Give it TLS (`GATEWAY_TLS_CERT`, `GATEWAY_TLS_KEY`), listen on `127.0.0.1`, or, behind a TLS proxy, set `GATEWAY_ALLOW_PLAIN_HTTP=on`. |
| After upgrading, a certificate error connecting to the database | A URL without `sslmode` to another machine now checks the certificate. Add `sslrootcert=<CA.pem>` for a provider's own CA, or set the `sslmode` you had (`require`) explicitly. |
| Installer: "doesn't run on this machine; nothing was installed" | The x86-64 build needs an x86-64-v2 CPU. Use the Docker image on another host. |
| Installer: "no macOS build of the gateway yet" | Use Docker on macOS. |

Questions and bug reports: [issues](https://github.com/2090-labs/chronos-gateway-releases/issues).

## License

Chronos Gateway is under the Functional Source License 1.1, ALv2 Future License (FSL-1.1-ALv2;
[`LICENSE`](LICENSE), with [`NOTICE`](NOTICE)). You may use, change, build on and redistribute it free of charge,
including in production, inside your company and in free or open-source projects. The one limit: you may not make it
available to others in a commercial product or service that substitutes for it or offers the same functionality,
such as a hosted gateway service. Each release becomes Apache-2.0 two years after it is published. Releases up to
0.4.4 were under the Business Source License 1.1 and stay so. The Python and TypeScript clients are under the MIT
License.

The engine the gateway bundles and runs (`chronos`) is a separate work under its own licence (the Functional Source License, FSL-1.1-ALv2; engine releases up to 0.7.0 are under the Business Source License 1.1), in
[its repository](https://github.com/2090-labs/Chronos-DB). Its licence governs the engine binary in the release image
and in managed mode.
