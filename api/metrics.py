from prometheus_client import Counter, Histogram


REQUEST_COUNT = Counter(
    "mlops_http_requests_total",
    "Total HTTP requests received by the API.",
    ["method", "endpoint"],
)

REQUEST_LATENCY = Histogram(
    "mlops_http_request_latency_seconds",
    "HTTP request latency in seconds.",
    ["method", "endpoint"],
)

ERROR_COUNT = Counter(
    "mlops_http_errors_total",
    "Total HTTP requests that returned an error response.",
    ["method", "endpoint"],
)

PREDICTION_COUNT = Counter(
    "mlops_predictions_total",
    "Total predictions served, labeled by predicted class.",
    ["prediction"],
)
