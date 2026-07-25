import uuid

from opentelemetry import trace


class DemoRunMiddleware:
    header_name = "X-Demo-Run-ID"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.demo_run_id = self._run_id(request.headers.get(self.header_name))
        span = trace.get_current_span()
        span.set_attribute("demo.run.id", request.demo_run_id)

        response = self.get_response(request)
        response[self.header_name] = request.demo_run_id
        return response

    @staticmethod
    def _run_id(candidate):
        if candidate:
            try:
                return str(uuid.UUID(candidate))
            except ValueError:
                pass
        return str(uuid.uuid4())
