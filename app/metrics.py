from collections import defaultdict


http_requests_total = defaultdict(int)
webhook_requests_total = defaultdict(int)


def inc_http_request(method: str, path: str, status: int):
    key = (method, path, str(status))
    http_requests_total[key] += 1


def inc_webhook_result(result: str):
    webhook_requests_total[result] += 1


def render_metrics() -> str:
    lines = []

    lines.append("# TYPE http_requests_total counter")
    for (method, path, status), count in http_requests_total.items():
        lines.append(
            f'http_requests_total{{method="{method}",path="{path}",status="{status}"}} {count}'
        )

    lines.append("# TYPE webhook_requests_total counter")
    for result, count in webhook_requests_total.items():
        lines.append(
            f'webhook_requests_total{{result="{result}"}} {count}'
        )

    return "\n".join(lines) + "\n"
