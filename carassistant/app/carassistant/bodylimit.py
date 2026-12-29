"""A ceiling for the size of a request body, counted while the body arrives.

Until now every request that came through Home Assistant (ingress) had an unplanned ceiling of 16 MiB: the Supervisor reads such a body into memory first and
refuses a larger one ("Maximum request body size 16777216 exceeded") - a backup of 300 MB or a manual of 40 MB could not come in at all. The add-on asks for
streaming now (``ingress_stream: true`` in config.yaml), and the ceiling is ours to set.

A streamed body has no ``Content-Length`` either (it arrives in chunks), so a limit that only reads that header sees nothing: this counts the bytes that come.
Three sizes, by what the body is:

* a form or a JSON call (the plugin API, the MCP door, every ordinary form) - small by nature: ``MAX_PLAIN``,
* a photo or a PDF sent as the whole body (the receipt, odometer and certificate scans) - ``MAX_RAW``,
* a form with files (the backup, the manual, a video, the documents) - the largest of the limits the pages set themselves, plus a margin: ``MAX_MULTIPART``.

The pages keep their own, finer limits (a photo of 40 MB, a document of 25 MB ...); this only keeps an absurd body from filling the disk or the memory."""

from starlette.exceptions import HTTPException
from starlette.responses import PlainTextResponse

MAX_PLAIN = 8 * 1024 * 1024
MAX_RAW = 16 * 1024 * 1024
MAX_MULTIPART = 520 * 1024 * 1024  # a test keeps it above every limit a page sets (tests/test_bodylimit.py)
BODY_METHODS = frozenset({"POST", "PUT", "PATCH"})
PLAIN_TYPES = ("application/json", "application/x-www-form-urlencoded", "text/plain")
MAX_SIGN_IN = 64 * 1024  # what somebody who is not signed in may send: a name and a password, or the answer of a passkey
SIGN_IN_PATHS = ("/login", "/logout", "/unlock", "/password")


def too_large(accept_language: str = "") -> str:
    """The refusal in the language of the browser (this layer has no login and no setting yet, only what the browser said it reads)."""
    first = (accept_language or "").split(",")[0].strip().lower()
    return "Die Anfrage ist zu groß." if first.startswith("de") else "The request body is too large."


def limit_for(content_type: str) -> int:
    kind = (content_type or "").split(";")[0].strip().lower()
    if kind == "multipart/form-data":
        return MAX_MULTIPART
    if kind in PLAIN_TYPES or not kind:
        return MAX_PLAIN
    return MAX_RAW


class BodyLimit:
    """Pure ASGI middleware: a body that is announced larger than its ceiling is refused at once, a body that grows past it while it arrives is cut off."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in BODY_METHODS:
            await self.app(scope, receive, send)
            return
        headers = {name: value for name, value in scope.get("headers", [])}
        limit = limit_for(headers.get(b"content-type", b"").decode("latin-1"))
        path = scope.get("path", "")
        if path in SIGN_IN_PATHS or path.startswith("/login/"):
            limit = min(limit, MAX_SIGN_IN)
        announced = headers.get(b"content-length", b"")
        if announced.isdigit() and int(announced) > limit:  # (this layer is outside the app's own error handling: it answers itself)
            await PlainTextResponse(too_large(headers.get(b"accept-language", b"").decode("latin-1")), status_code=413)(
                scope, receive, send
            )
            return
        seen = 0

        async def counted():
            nonlocal seen
            message = await receive()
            if message["type"] == "http.request":
                seen += len(message.get("body", b""))
                if seen > limit:
                    raise HTTPException(413, too_large(headers.get(b"accept-language", b"").decode("latin-1")))
            return message

        await self.app(scope, counted, send)


async def read_limited(request, limit: int) -> bytes:
    """The whole body of ``request`` as bytes, at most ``limit`` of them - counted while it arrives, so that a body without ``Content-Length`` (a chunked one)
    cannot slip past. Raises ``HTTPException(413)`` when it is larger."""
    announced = request.headers.get("content-length", "")
    refusal = too_large(request.headers.get("accept-language", ""))
    if announced.isdigit() and int(announced) > limit:
        raise HTTPException(413, refusal)
    chunks: list[bytes] = []
    seen = 0
    async for chunk in request.stream():
        seen += len(chunk)
        if seen > limit:
            raise HTTPException(413, refusal)
        chunks.append(chunk)
    return b"".join(chunks)
