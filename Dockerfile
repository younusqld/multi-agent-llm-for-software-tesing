FROM python:3.12-slim

RUN pip install --no-cache-dir pytest

WORKDIR /workspace

USER 10001:10001

CMD ["python", "--version"]