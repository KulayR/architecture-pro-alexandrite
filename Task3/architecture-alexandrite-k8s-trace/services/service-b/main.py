import os
import time
from flask import Flask
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.sdk.resources import Resource

# 1. Настройка OpenTelemetry (Аналогично сервису А)
otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
service_name = os.getenv("OTEL_SERVICE_NAME", "service-b")

resource = Resource(attributes={"service.name": service_name})
trace.set_tracer_provider(TracerProvider(resource=resource))
tracer = trace.get_tracer(__name__)

otlp_exporter = OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True)
span_processor = BatchSpanProcessor(otlp_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

app = Flask(__name__)

# Инструментируем Flask, чтобы он извлекал заголовки traceparent из входящих запросов
FlaskInstrumentor().instrument_app(app)

@app.route("/order")
def create_order():
    with tracer.start_as_current_span("processing-order"):
        # Эмуляция задержки
        time.sleep(0.1)
        return {"status": "Order created", "id": 12345}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)