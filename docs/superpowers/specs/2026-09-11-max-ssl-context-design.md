# MAX TLS Configuration Design

## Goal

Allow applications using maxogram to configure trusted certificate authorities for
outgoing MAX API requests and, when desired, terminate HTTPS directly in the
embedded webhook server.

## Public API

`AiohttpSession` gains two keyword-only options:

- `ssl_context: ssl.SSLContext | None` — a convenience option that creates an
  `aiohttp.TCPConnector(ssl=ssl_context)` lazily;
- `connector: aiohttp.BaseConnector | None` — a preconfigured aiohttp connector
  for callers that need transport options beyond an SSL context.

The options are mutually exclusive. Passing both raises `ValueError`, avoiding a
silent choice between two potentially different TLS configurations. With neither
option, `AiohttpSession` keeps its current default `ClientSession` behavior, which
performs normal certificate and hostname verification.

`WebhookManager` gains `ssl_context: ssl.SSLContext | None`. It is passed to
`aiohttp.web.TCPSite`; when omitted, the manager continues serving plain HTTP on
the internal listener, suitable for TLS termination by Nginx or Caddy. The public
webhook URL remains the caller's responsibility and must be an HTTPS URL on port
443 for MAX.

## Resource ownership

The client session passes a configured connector to `aiohttp.ClientSession` using
aiohttp's default connector ownership. Closing `AiohttpSession` therefore closes
the session and its connector. A custom connector is intended to live for the
session's lifetime; applications that need to share a connector should follow
aiohttp's connector ownership rules and manage that shared resource explicitly.

## Error handling

Configuration errors are reported at construction time for the mutually exclusive
client options. SSL handshake and certificate errors continue through the existing
aiohttp network-error path; no insecure fallback or verification disabling is
introduced.

## Testing and documentation

Tests cover default construction, custom connector forwarding, SSL context
conversion, mutual exclusion, and forwarding the server context to `TCPSite`.
Documentation shows both trusted-CA client setup and direct HTTPS server setup,
while retaining the reverse-proxy-on-port-8080 deployment path.
