FROM python:3.12-alpine
WORKDIR /source
COPY scripts/check-release.py scripts/prepare-demo.py scripts/
CMD ["python", "scripts/check-release.py"]
