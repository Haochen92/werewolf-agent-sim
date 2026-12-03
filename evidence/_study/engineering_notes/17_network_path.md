# U17. The network path: how a request reaches my application, and what guards each step

<!-- Writing rules for every note: docs/writing/core_rules.md (the "Study notes" column of its table). -->

**Reading time:** about 25 minutes; the picture and table in Part 1 and the summary take 5 · **Builds on:** U0 · **Feeds write-up chapter:** none directly (background for 7)

**The question these notes answer:** a person types `wolf.liuhaochen.com` into a browser. Which
components does the request pass through before my code runs, what does each one decide, and what
does each one protect against?

**First answer, before reading on.** The browser looks up the name and sends its request to
Cloudflare. Cloudflare connects to my machine through Oracle's network. For traffic that Oracle
admits on port 443, Docker rewrites the destination to Caddy's container address. The host then
applies its forwarding rules. Caddy reads the request and chooses a process on the shared Docker
network. When I open the site, Next.js serves the page. Later, when I watch a game, FastAPI
serves the event stream. Both requests use the same public hostname and port.

All my deployed projects (Werewolf, dota2pred, nutri, the ACT server) use the same path up to and including step 6.
They differ only in which container the reverse proxy chooses.

## What these notes cover

1. The whole path as one picture and one table.
2. Each step in turn: what it does in general, what it is in my setup, what it protects.
3. Security collected across the path, and which step to suspect when a request fails.
4. The open gaps in my setup.

**Core and detail.** The core is four things: the order of the steps, the two separate encrypted
connections, the difference between forwarding by port and routing by HTTP request, and which step
allows or blocks traffic. Paragraphs marked **Detail** can wait for a second read.

**Covered in other notes:** how the browser keeps a stream open and catches up (U6) · who may see
what once a request reaches the server (U7) · where keys and passwords are kept (U10) · deploying
(U14).

---

# Part 1 — The whole path

```
 Browser
    │  1. DNS: name → address (the address is Cloudflare's, not my machine's)
    ▼
 Cloudflare                      2. receives HTTPS, decrypts, filters, forwards
    │  second HTTPS connection
    ▼
 Oracle cloud network (VCN)      3. public address → my machine's private address;
    │                               the security list allows or drops by port
    ▼
 My machine                      Docker rewrites host port 443 to Caddy's address (step 4).
    │                            The kernel then checks FORWARD (step 5). Docker's rule
    │                            accepts the packet here. UFW's INPUT rules cover host processes.
    ▼
 Caddy container                 6. decrypts HTTPS and chooses by hostname and path
    │                            7. Docker DNS resolves the chosen name on shared-caddy-network
    ├─ GET /                     → wolf-frontend:3000  → Next.js serves the page (8)
    └─ GET /api/games/{id}/events → wolf-server:8000    → FastAPI streams events (8)
                                  Caddy sends GET /games/{id}/events upstream.
```

The two branches show separate requests. For both, Caddy talks plain HTTP to the chosen container.

| Step | Component | What it decides | Works at | Security job |
|---|---|---|---|---|
| 1 | DNS | Which address the browser connects to | Application (layer 7) | DNS answers give Cloudflare's address, not my machine's |
| 2 | Cloudflare | Whether to forward the request, and to which origin | Application (7) | Encryption to the visitor; filters attack traffic |
| 3 | Cloud network and security list | Whether a connection to a port may reach the machine | Network and transport (3–4) | First firewall |
| 4 | Published port | Which container receives traffic for a host port | Transport (4) | Only published ports can be reached from outside the machine |
| 5 | Host firewall | Whether to deliver or forward a packet | Network and transport (3–4) | INPUT covers host processes. FORWARD covers traffic sent to Caddy |
| 6 | Caddy, the reverse proxy | Which application gets this HTTP request | Application (7) | Encryption from Cloudflare; one entry point for every site |
| 7 | Docker network | Which containers can reach each other, by name | Network (3), plus its own DNS | Databases stay unreachable from outside |
| 8 | Next.js or uvicorn + FastAPI | Which page or API handler runs | Application (7) | Everything about users: cookies, permissions (U7) |

The "Works at" column uses the seven-layer OSI model. For this path only three layers matter:
layer 3 (IP addresses), layer 4 (TCP and ports) and layer 7 (HTTP). A component that works at
layers 3–4 sees only addresses and port numbers. It cannot tell one website from another. A
component that works at layer 7 reads the HTTP request, so it can decide by hostname, path, header
or cookie.

**TLS** is the encryption protocol under HTTPS. It runs above TCP and below HTTP. On this path it
is set up twice, as two separate connections: browser to Cloudflare, and Cloudflare to Caddy.

### Check

A firewall (steps 3 and 5) and the reverse proxy (step 6) both handle traffic for port 443. What
can the reverse proxy decide that a firewall cannot, and why?

<details><summary>Answer</summary>

The reverse proxy (Caddy, in my setup) can send `wolf.liuhaochen.com` to one container and
`dota.liuhaochen.com` to another, and `/api/*` to a different container from the pages. It can do
this because it decrypts the
connection and reads the HTTP request, which contains the hostname and the path. The firewall
sees only the destination address and port 443, which are identical for every site on the machine.
</details>

---

# Part 2 — Each step

Every step has the same four headings: what it does in general, what it is in my setup, what it
protects, and which of my Heptabase cards hold more.

## 2.1 DNS: the name becomes an address

**What it does.** The browser asks a DNS resolver for the address of `wolf.liuhaochen.com`. The
answer comes from the **nameservers** of the domain, the servers that hold its records. An **A
record** maps a name to an IPv4 address. A **wildcard record** (`*`) answers for every subdomain
that has no record of its own.

**In my setup.** The domain's nameservers are Cloudflare's. The records are **proxied**: the
address a browser receives belongs to Cloudflare, and Cloudflare keeps my machine's address to
itself. The same domain serves every project through subdomains (`wolf.`, `dota.`, `nutri.`, `act.`).

**Security here.** A visitor who looks the name up learns Cloudflare's address only.

Control of the domain's DNS records is also what proves ownership of the domain. A certificate
authority issues a certificate for a name to whoever can change that name's records. Because the
nameservers are Cloudflare's, Cloudflare can obtain and renew the certificate that browsers trust
(2.2). The site's authenticity therefore depends on two accounts: the registrar account, where
the nameservers are set, and the Cloudflare account, where the records are kept. Someone who
takes over either one could serve a different site under my name with a valid certificate.

**Cards:** "Nameservers" · "Creating Subdomains in Cloudflare" · "Subdomains".

## 2.2 Cloudflare: a proxy in front of the machine

**What it does.** Cloudflare is a reverse proxy that I do not run. The browser's HTTPS connection
ends at Cloudflare. Cloudflare decrypts the request, drops traffic it identifies as an attack,
may compress or cache the response, and opens its own connection to my machine to fetch the
answer. Cloudflare calls my machine the **origin server**.

Because the connection ends at Cloudflare, there are two encrypted connections with two
certificates:

| Connection | Certificate | Who trusts it |
|---|---|---|
| Browser → Cloudflare | Issued and renewed by Cloudflare for my domain | Every browser |
| Cloudflare → my machine | A **Cloudflare origin certificate**, which I created in the dashboard and installed in Caddy | Only Cloudflare |

Cloudflare's setting for the second connection has three values that matter here. **Flexible** sends it as plain
HTTP. **Full** encrypts it without checking the certificate. **Full (strict)** encrypts it and
checks that the certificate is valid.

**In my setup.** One origin certificate covers `liuhaochen.com` and `*.liuhaochen.com`, valid until
October 2039, and every site in Caddy uses it. My setup notes from 2024 record the mode as Full
(strict); I have not rechecked the dashboard.

Two behaviours of Cloudflare forced changes in my configuration and code:

- **It held back the event stream.** Cloudflare may compress or otherwise change a response, and
  while it does so it collects the response instead of passing each piece on. For a Server-Sent
  Events stream this meant nothing reached the browser: in a test made when the stream was set
  up, the response headers had not arrived after 25 seconds, while a request sent straight to my
  machine received its first event at once. Caddy now adds `Cache-Control: no-cache,
  no-transform` to the stream's response. `no-transform` tells Cloudflare not to change the
  response, and with it Cloudflare passes each event on as it is sent.
- **A quiet stream still needs to send data.** Cloudflare limits how long it waits for the
  origin to respond. When no game event arrives for 15 seconds, my server sends a `ping` event.
  A player can leave the stream open between turns.

**Security here.** Visitors get HTTPS with a certificate their browser trusts. Attack traffic is
filtered before it reaches my machine. Cloudflare can read every request, because it decrypts
them; using it means trusting it with that.

Authenticity is checked twice, once on each connection. The browser checks Cloudflare's
certificate, which shows the visitor reached the holder of the domain. Cloudflare checks the
origin certificate, which shows Cloudflare reached my machine; it makes this check only in Full
(strict) mode. Cloudflare protects nothing behind Caddy and nothing that reaches the machine by
its address directly (gap 2 in 3.3): the firewalls, SSH and the application's own checks are mine.

**Cards:** "Understanding and Configuring Cloudflare, OCI, and Caddy for DNS, SSL/TLS, and Network
Security" · "Cloudflare's Certificates" · "HTTPS for Developers".

## 2.3 The cloud network: a public address and the first firewall

**What it does.** A cloud machine lives inside a private network that the provider creates for
the account. Oracle calls it a **VCN** (virtual cloud network); AWS calls it a VPC. The machine's
network interface has only a **private address**, one from the ranges that are not routed on the
internet (`10.x.x.x`, `172.16–31.x.x`, `192.168.x.x`). The provider owns the public address and
rewrites the destination of each incoming packet from the public address to the private one. This
rewriting is **network address translation (NAT)**.

A **security list** (AWS: security group) is the provider's firewall. Each rule allows traffic to
a port from a range of source addresses. Traffic that no rule allows is dropped before it reaches
the machine.

**In my setup.** The machine's interface holds an address in `10.0.0.0/24`. The public address
that Cloudflare connects to exists only in Oracle's network. I have not rechecked which ports the
security list allows today.

**Security here.** Of the two firewalls, this is the one traffic meets first, and it can drop traffic before
Docker's forwarding rules on the host accept it (sections 2.4–2.5).

**Cards:** "CIDR" · "subnets" · "Internet gateway" · the Oracle part of the Cloudflare, OCI and
Caddy card.

## 2.4 Published ports: from the machine into a container

**What it does.** A container has its own private address on a Docker network. `ports:
"443:443"` in a Compose file **publishes** a port: Docker adds a NAT rule (2.3) that rewrites the
destination of traffic arriving on the machine's port 443 to port 443 of that container. It forwards by
port number only and never reads the request.

Three facts decide whether a published port works and who can use it:

- **A prefix restricts who can connect.** `"127.0.0.1:5433:5432"` accepts connections only from
  the machine itself. Without a prefix the port accepts connections arriving on any of the
  machine's addresses.
- **The process inside must listen on `0.0.0.0`.** A process that listens on `127.0.0.1` inside
  its container accepts connections only from inside that container, so neither a published port
  nor another container can reach it.
- **UFW does not filter published ports.** Docker's NAT rule rewrites the destination to the
  container's address before the kernel decides where the packet goes. The packet is then no
  longer addressed to the machine, so it passes through the FORWARD chain, not INPUT, where UFW's
  port rules are. On the FORWARD chain Docker's own rules come before UFW's and accept the
  packet. A port published without a prefix is therefore open to the cloud network even when UFW
  has no rule for it.

**In my setup.** Caddy publishes ports 80 and 443 for visitors. The Werewolf frontend and server
listen on `0.0.0.0` inside their containers and Caddy reaches them over the shared network.
Neither application publishes a host port.

I can connect to PostgreSQL from a terminal on the host at `127.0.0.1:5433`. Docker maps that
loopback port to the database container's port 5432. The Werewolf server connects directly to
port 5432 over the private `werewolf` network. Its connection works independently of the host mapping.

**Detail.** The frontend's health check calls `127.0.0.1:3000`, not `localhost:3000`. Inside that
image `localhost` resolves to the IPv6 address `::1` first, and the Next.js server listens on IPv4
only, so the check failed against a container that was serving correctly.

**Security here.** Visitors reach the application through Caddy. The database's published port
is bound to the host's loopback address, so it provides local administrative access.

**Cards:** "Docker Compose Networking & Ports" · "Port Fowarding and Mapping on VSCode/ Docker
Compose".

### Check

A new database container is started with `ports: "6000:5432"`, and UFW has no rule for port 6000.
Can a machine on the internet connect to it?

<details><summary>Answer</summary>

UFW does not stop it, because Docker's forwarding rules are checked first. Whether the connection
arrives depends only on the cloud security list. Writing `"127.0.0.1:6000:5432"` removes the
question: the port then accepts connections only from the machine itself.
</details>

## 2.5 The host firewall

**What it does.** The Linux kernel filters packets by rules in **iptables**. **UFW** is a simpler
command for writing those rules. The rules are grouped into lists called **chains**. The INPUT
chain is applied to packets addressed to the machine itself. The FORWARD chain is applied to
packets that the machine passes on to another address, such as a container's. The firewall is **stateful**: a reply to a connection
the machine opened is always allowed back in, so outgoing calls need no incoming rule.

**In my setup.** The default for incoming connections is to drop them. Rules allow port 22 for
SSH, ports 80 and 443 for the web, and several ports I opened for other projects.

**Security here.** A process that listens on the machine directly, outside Docker, is reachable
from outside only if a rule allows its port.

**Cards:** "IPTables" · "Port Forwarding for Docker and UFW".

## 2.6 Caddy: the reverse proxy

**What it does.** A **reverse proxy** accepts every web request for the machine and forwards each
one to the application that should answer it. It ends the encrypted connection, reads the HTTP
request, and chooses a destination by hostname and path. This is why many sites can share one
address and one port 443.

The proxy opens its own connection to the application. So the application sees the proxy as the
client, and the visitor's address is known only from headers that proxies add
(`X-Forwarded-For`, and `CF-Connecting-IP` from Cloudflare).

**In my setup.** One Caddy container, in its own project, serves every site. For
`wolf.liuhaochen.com` it has three rules:

| Request | Goes to | Changed on the way |
|---|---|---|
| `/api/games/{id}/events` (the event stream) | `wolf-server:8000` | `/api` removed; each event sent on at once instead of being buffered; the header for Cloudflare from 2.2 added |
| Any other `/api/*` | `wolf-server:8000` | `/api` removed; response compressed |
| Everything else | `wolf-frontend:3000` | Nothing |

Caddy connects to the containers over plain HTTP. That traffic stays inside the machine.

Serving the pages and the API under one hostname gives them the **same origin**: the same
scheme, hostname and port, as the browser compares them. (This is a different use of the word
from Cloudflare's "origin server".) A page may call an API of its own origin without any
cross-origin permission (CORS), so the browser's calls to `/api` need none.

The seat cookie relies on the same arrangement. It is set without a `Domain` attribute, so the
browser sends it only to `wolf.liuhaochen.com`. `SameSite=Lax` also withholds it from requests
that a page on another site triggers. `HttpOnly` hides it from page scripts, and `Secure` limits
it to HTTPS.

Caddy removes `/api` before the server sees the path. The server is therefore configured to put
`/api` in front of the cookie's path, so that the path matches the address the browser uses.

**Security here.** Caddy is the only container through which Werewolf can be reached from
outside. A container that Caddy has no rule for receives no web traffic.

**Cards:** "Reverse proxy service" · "Caddyfile Concepts" · "Streaming Configuration for Caddy" ·
"Troubleshooting Day 1" and "Day 2".

## 2.7 Docker networks: which containers can reach each other

**What it does.** A Docker network is a private network on the machine. Containers on the same
network reach each other by container name and the container's own port, for example
`wolf-server:8000`. Docker runs a small DNS server that answers those names. Containers on
different networks cannot reach each other. The names do not exist outside Docker.

**In my setup.** The Werewolf server is on three networks:

| Network | Members | What it is for |
|---|---|---|
| `shared-caddy-network` | Caddy, and the web-facing containers of every project | Caddy reaches each application by name |
| `werewolf` | Server, frontend, the Werewolf database | The application's private traffic |
| The Compose default network | Server, and the Langfuse containers | The server sends traces to `langfuse-web:3000` |

Caddy and the database share no network, so Caddy cannot connect to the database. The machine
itself cannot resolve the database's name either, which is why a migration is run from a
container attached to the `werewolf` network (U14).

**Security here.** Network membership lets the Werewolf server connect to PostgreSQL by name.
Caddy shares a network with the server and frontend. The database sits on a separate network.

**Cards:** "Docker Compose Networking & Ports" · "Docker DNS Resolution and Management".

## 2.8 The process that answers

When Caddy forwards `GET /` to `wolf-frontend:3000`, Next.js serves the page. When a visitor
opens a game's event stream, Caddy forwards `GET /games/{id}/events` to `wolf-server:8000`.
There uvicorn parses the HTTP request and passes it to FastAPI. The stream handler uses the
visitor's seat to decide which events to send (U7). The server never reads the visitor's
address, so nothing in it limits requests per visitor.

## 2.9 Two paths that are not a visitor's request

**Outgoing calls.** The server calls model providers, Sentry and Google's embedding service. These
connections start from my machine, and both firewalls are stateful by default, so the replies are
allowed without any incoming rule.

**SSH.** I administer the machine over SSH on port 22, with a key; password login is turned off.
An SSH tunnel can forward a port on my laptop to a port on the machine, which is how a service
published on `127.0.0.1` is opened from my laptop without opening it to the internet.

---

# Part 3 — Across the path

## 3.1 Security, by goal

| Goal | Where it is handled | In my setup |
|---|---|---|
| Nobody reads traffic between visitor and site | TLS, twice (2.2, 2.6) | Browser to Cloudflare, and Cloudflare to Caddy |
| The visitor reaches the real site | Certificate trusted by browsers (2.2) | Issued and renewed by Cloudflare |
| Attack traffic does not reach the machine | Cloudflare (2.2) | On, with Cloudflare's defaults |
| Only intended ports accept connections | Security list (2.3), host firewall (2.5) | Both in place; see gap 1 |
| Visitors reach only the web entry point | Port bindings and private networks (2.4, 2.7) | Caddy publishes web ports. PostgreSQL publishes on loopback only |
| Only I administer the machine | SSH with a key (2.9) | Password login off |
| A visitor sees only what their seat may see | Application code (2.8) | U7 |
| Keys and passwords do not leak | Environment file on the machine | U10 |

## 3.2 When a request fails: which step to suspect

| What is seen | Step | Usual cause |
|---|---|---|
| The browser cannot find the site | 1 | No DNS record for the name, or the record is new and not yet visible everywhere |
| Cloudflare error 521 or 522 | 3–5 | Cloudflare cannot connect: Caddy is down, or a firewall drops port 443 |
| Cloudflare error 525 or 526 | 2, 6 | The origin certificate in Caddy is missing, expired or not accepted by Cloudflare |
| Cloudflare error 524 | 2 | Cloudflare connected to the origin but timed out waiting for its response |
| 502 from Caddy | 6–7 | The container is stopped, or Caddy's rule names a container or network it cannot reach |
| 404 from my server on a path that exists | 6 | The `/api` prefix was removed, or not removed, differently from what the route expects |
| A stream connects but no events arrive | 2, 6 | A proxy is buffering the response |
| "Connection refused" between containers | 8 | The process listens on `127.0.0.1`, or the wrong port is used |
| A name does not resolve between containers | 7 | The two containers share no network |
| The cookie is not sent | 6 | The page and the API are not the same origin, or the cookie's path does not match |

A connection that is **refused** usually reached a machine where nothing accepts that port. A
connection that **times out** was dropped on the way, usually by a firewall.

## 3.3 Open gaps

1. **Docker's published ports are outside UFW's control.** Containers of my other projects
   publish ports without the `127.0.0.1` prefix. Whether those ports can be reached from the
   internet depends only on the cloud security list, which I have not rechecked. The fix is the
   prefix, or no published port, for every service that only other containers use.
2. **The machine accepts port 443 from any address, not only from Cloudflare.** Someone who
   learns the machine's address can connect to Caddy directly and skip Cloudflare's filtering.
   The usual fix is a firewall rule that allows ports 80 and 443 only from Cloudflare's published
   address ranges.
3. **Nothing limits requests per visitor.** The server does not read the visitor's address. The
   existing limit is on games whose model calls I pay for: a fixed number per day (U14).

---

# Part 4 — Summary

1. **Each address answers a different question.** Public DNS tells the browser where to reach
   Cloudflare. On my machine, Docker maps port 443 to Caddy. After Caddy chooses a destination,
   Docker DNS tells it where to reach the frontend or server.

2. **There are two encrypted connections, not one.** The browser's ends at Cloudflare; a second
   one runs from Cloudflare to the reverse proxy. *My system:* a Cloudflare origin certificate in
   Caddy, valid to 2039; plain HTTP only between Caddy and the containers, inside the machine.
3. **Forwarding by port and routing by request are different jobs.** Firewalls and published
   ports see addresses and port numbers. A reverse proxy reads the HTTP request, which is why one
   port serves many sites. *My system:* one Caddy for every project; for Werewolf, `/api/*` goes
   to the server and the rest to the frontend, which also makes the cookie and the API same-origin.
4. **Port bindings determine who can use a host port.** My frontend and server publish no host
   ports. PostgreSQL publishes on host loopback for administration. The server uses the database's
   own port on their private network.

### My system in one paragraph

My browser resolves the name and opens HTTPS to Cloudflare. Cloudflare connects over HTTPS to
my Oracle machine. Once Oracle admits the connection, Docker maps host port 443 to Caddy and
the host forwards the traffic under Docker's rules. Caddy decrypts both requests. It sends the
home page request to Next.js and the game stream request to FastAPI, stripping `/api` from the
latter. Both containers are reachable by name on Caddy's shared Docker network.

---

# Appendix — Implementation and evidence reference

*Each claim carries its support: **code** (the file was read), **host** (read from the running
machine), **doc** (a vendor's documentation, not measured here), **none**. Read on 2026-11-24.*

- Caddy's three rules for the site, the stream headers, the buffering measurement: **code**,
  comments in the production Caddyfile (separate `caddy` project, not in this repository).
- Caddy publishes ports 80 and 443 and creates `shared-caddy-network`: **code**, that project's
  `docker-compose.yml`.
- Network membership, no published ports for server and frontend, the health
  check on `127.0.0.1`: **code** [`docker-compose.yml`](../../../docker-compose.yml); confirmed
  against the running containers (**host**).
- uvicorn on `0.0.0.0:8000`: **code** [`Dockerfile`](../../../Dockerfile). Next.js `HOSTNAME`:
  **code** [`frontend/Dockerfile`](../../../frontend/Dockerfile).
- Cookie flags and the path prefix: **code** [`server/routes/_shared.py`](../../../server/routes/_shared.py),
  [`server/config.py`](../../../server/config.py); production values **host**.
- Ping every 15 seconds: **code** [`server/routes/games.py`](../../../server/routes/games.py) (`_HEARTBEAT_SECONDS`).
- The server never reads the visitor's address: **code**, no use of `request.client` or a
  forwarded header under `server/` or `Agents/`.
- Host firewall defaults and rules; Docker's chain placed before UFW's on the forwarding chain;
  private interface address; password login off: **host**.
- Origin certificate issuer, names and dates: **host** (the certificate file).
- Migration run from a container because the machine cannot resolve the database's name: **code**
  [`docs/deploy.md`](../../../docs/deploy.md), step 5b.
- Cloudflare documents a default proxy read timeout of 125 seconds. **Doc**. [Connection limits](https://developers.cloudflare.com/fundamentals/reference/connection-limits/) · [Error 524](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-5xx-errors/error-524/).

**Not established**

- Which ports the Oracle security list allows today.
- Cloudflare's current encryption mode and which records are proxied (taken from 2024 setup notes
  and the Caddyfile's comments, not from the dashboard).
- Whether any published port of another project is reachable from the internet.
- Whether the registrar account and the Cloudflare account have two-factor authentication on.
