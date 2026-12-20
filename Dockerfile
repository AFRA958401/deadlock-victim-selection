# Container for reproduce_all.py. NOTE: this file was written for v2.0.0 but was not built in the
# authors' validation environment (no container runtime was available); the pinned Python
# environment in requirements.txt is the tested route.
FROM python:3.13-slim
WORKDIR /work
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "reproduce_all.py"]
