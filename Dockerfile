FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt /app/
RUN mkdir -p /app/files_tenders
RUN python -m pip install --upgrade pip
RUN python -m pip install -r /app/requirements.txt

COPY core /app/core/
COPY database /app/database/
COPY main /app/main/
COPY routes /app/routes/
COPY schemas /app/schemas/
COPY src /app/src/

EXPOSE 8001

CMD ["uvicorn", "main.main_file:app", "--host", "0.0.0.0", "--port", "8001"]