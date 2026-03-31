import os
import time
from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter

OTEL_EXPORTER_OTLP_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://otel-collector:4317")
OTEL_SERVICE_NAME = os.getenv("OTEL_SERVICE_NAME", "support-automation-service")
ENVIRONMENT = os.getenv("ENVIRONMENT", "dev")

resource = Resource.create({
    "service.name": OTEL_SERVICE_NAME,
    "deployment.environment": ENVIRONMENT
})

reader = PeriodicExportingMetricReader(
    OTLPMetricExporter(endpoint=OTEL_EXPORTER_OTLP_ENDPOINT, insecure=True),
    export_interval_millis=5000,
)

provider = MeterProvider(resource=resource, metric_readers=[reader])
metrics.set_meter_provider(provider)
meter = metrics.get_meter("global-ops.business-metrics")

transactions_total = meter.create_counter(
    "transactions_total",
    description="Total business transactions",
    unit="1"
)

transaction_errors_total = meter.create_counter(
    "transaction_errors_total",
    description="Total failed business transactions",
    unit="1"
)

transaction_amount = meter.create_histogram(
    "transaction_amount",
    description="Transaction amount distribution",
    unit="usd"
)

transaction_duration_seconds = meter.create_histogram(
    "transaction_duration_seconds",
    description="Business transaction duration",
    unit="s"
)

cache_operations_total = meter.create_counter(
    "cache_operations_total",
    description="Cache operations by result",
    unit="1"
)

db_connections_active = meter.create_up_down_counter(
    "db_connections_active",
    description="Active DB connections",
    unit="1"
)

def record_transaction(status: str, user_tier: str, amount: float, duration_s: float):
    attrs = {
        "status": status,
        "user_tier": user_tier,
    }
    transactions_total.add(1, attrs)
    transaction_amount.record(amount, attrs)
    transaction_duration_seconds.record(duration_s, attrs)
    if status != "success":
        transaction_errors_total.add(1, attrs)

def record_cache_op(operation: str, result: str):
    cache_operations_total.add(1, {
        "operation": operation,
        "result": result,
    })

def set_db_connections(delta: int, pool: str = "primary"):
    db_connections_active.add(delta, {"pool": pool})

def timed_transaction(status: str, user_tier: str, amount: float):
    start = time.time()
    def finish():
        duration = time.time() - start
        record_transaction(status=status, user_tier=user_tier, amount=amount, duration_s=duration)
    return finish
