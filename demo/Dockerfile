FROM python:3.12-slim
WORKDIR /service
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt PyJWT==2.12.1 ruff==0.14.10
COPY app app
COPY tests tests
COPY validate_gateway.py .
COPY demo/*.py demo/
ENV RUFF_NO_CACHE=true
USER 65534
CMD ["uvicorn", "demo.service:app", "--host", "0.0.0.0", "--no-access-log"]
