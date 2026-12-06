import json

from httpx import Response


def parse_sse(body: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    event_name: str | None = None
    data_lines: list[str] = []
    for line in body.splitlines():
        if not line:
            if event_name is not None and data_lines:
                events.append((event_name, json.loads("\n".join(data_lines))))
            event_name = None
            data_lines = []
        elif line.startswith("event:"):
            event_name = line[6:].strip()
        elif line.startswith("data:"):
            data_lines.append(line[5:].lstrip())
    if event_name is not None and data_lines:
        events.append((event_name, json.loads("\n".join(data_lines))))
    return events


def final_response(response: Response, error_statuses: dict[str, int]) -> Response:
    if response.status_code >= 400:
        return response
    for event, data in parse_sse(response.text):
        if event == "error":
            status = error_statuses.get(data.get("code", ""), 502)
            request_id = response.headers.get("X-Request-ID", "test-request")
            body = {
                "status": status,
                "code": data.get("code", "stream_failed"),
                "message": data.get("message", "Stream failed."),
                "request_id": request_id,
            }
            return Response(
                status,
                json=body,
                headers={
                    "content-type": "application/problem+json",
                    "X-Request-ID": request_id,
                },
            )
        if event == "final":
            return Response(200, json=data)
    raise AssertionError(f"Stream ended without a final event: {response.text!r}")
