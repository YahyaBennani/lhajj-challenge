#to test and play the challenge localy
FROM python:3.11-slim
WORKDIR /app
EXPOSE 4444
RUN pip install --no-cache-dir pycryptodomex
COPY server.py .
CMD ["python", "server.py"]
