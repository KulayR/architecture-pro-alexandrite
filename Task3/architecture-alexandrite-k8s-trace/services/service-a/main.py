import os
import requests
from flask import Flask
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.resources import Resource

# 1. Настройка OpenTelemetry
# Получаем адрес коллектора Jaeger из переменных окружения
otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
service_name = os.getenv("OTEL_SERVICE_NAME", "service-a")

resource = Resource(attributes={
    "service.name": service_name
})

trace.set_tracer_provider(TracerProvider(resource=resource))
tracer = trace.get_tracer(__name__)

# Настраиваем экспортер в Jaeger (через OTLP gRPC)
otlp_exporter = OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True)
span_processor = BatchSpanProcessor(otlp_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

app = Flask(__name__)

# 2. Автоматическая инструментация
# Это автоматически создает спаны для всех входящих HTTP запросов (Flask)
FlaskInstrumentor().instrument_app(app)
# Это автоматически внедряет trace-context (W3C headers) в исходящие запросы (requests)
RequestsInstrumentor().instrument()


@app.route("/calculate")
def calculate():
    # Этот спан будет дочерним к спану входящего запроса Flask
    with tracer.start_as_current_span("calculation-logic"):
        # Эмуляция бизнес-логики
        print("Calculating...")

        # Вызов второго сервиса.
        # RequestsInstrumentor автоматически добавит заголовки traceparent,
        # чтобы Service B продолжил этот трейс, а не начал новый.
        service_b_host = os.getenv("SERVICE_B_HOST", "service-b")
        response = requests.get(f"http://{service_b_host}:8080/order")

        return {
            "result": "Calculation finished",
            "remote_response": response.json()
        }


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)