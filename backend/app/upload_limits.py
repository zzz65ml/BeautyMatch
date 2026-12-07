from __future__ import annotations

from tempfile import SpooledTemporaryFile

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class UploadSizeLimitMiddleware:
    def __init__(
        self,
        app: ASGIApp,
        max_body_bytes: int,
        protected_paths: set[str],
    ) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes
        self.protected_paths = protected_paths

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] not in self.protected_paths:
            await self.app(scope, receive, send)
            return

        raw_length = next(
            (value for name, value in scope["headers"] if name.lower() == b"content-length"),
            None,
        )
        if raw_length is not None:
            try:
                declared_length = int(raw_length)
            except ValueError:
                await JSONResponse(
                    status_code=400,
                    content={
                        "error": {
                            "code": "invalid_content_length",
                            "message": "Invalid upload request size.",
                        }
                    },
                )(scope, receive, send)
                return
            if declared_length > self.max_body_bytes:
                await JSONResponse(
                    status_code=413,
                    content={
                        "error": {
                            "code": "image_too_large",
                            "message": "Image exceeds the configured upload limit.",
                        }
                    },
                )(scope, receive, send)
                return

        body_file = SpooledTemporaryFile(max_size=1024 * 1024, mode="w+b")
        received_bytes = 0
        disconnected = False
        try:
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    disconnected = True
                    break
                if message["type"] != "http.request":
                    continue
                body_chunk = message.get("body", b"")
                received_bytes += len(body_chunk)
                if received_bytes > self.max_body_bytes:
                    response = JSONResponse(
                        status_code=413,
                        content={
                            "error": {
                                "code": "image_too_large",
                                "message": "Image exceeds the configured upload limit.",
                            }
                        },
                    )
                    await response(scope, receive, send)
                    return
                body_file.write(body_chunk)
                if not message.get("more_body", False):
                    break

            body_file.seek(0)
            body_complete = False

            async def replay_body() -> Message:
                nonlocal body_complete
                if disconnected:
                    return {"type": "http.disconnect"}
                if body_complete:
                    return await receive()
                body_chunk = body_file.read(64 * 1024)
                if body_chunk:
                    return {
                        "type": "http.request",
                        "body": body_chunk,
                        "more_body": True,
                    }
                body_complete = True
                return {"type": "http.request", "body": b"", "more_body": False}

            await self.app(scope, replay_body, send)
        finally:
            body_file.close()
