# Start from a small, official Python base image
FROM python:3.11-slim

# Set the working directory inside the container
WORKDIR /app

# ---- Install system dependencies + ODBC Driver 18 for SQL Server ----
RUN apt-get update && apt-get install -y \
    curl \
    gnupg \
    unixodbc \
    unixodbc-dev \
    && mkdir -p /etc/apt/keyrings \
    && curl -sSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /etc/apt/keyrings/microsoft.gpg \
    && curl -sSL https://packages.microsoft.com/config/debian/12/prod.list \
        | sed 's/signed-by=\/usr\/share\/keyrings\/microsoft-prod.gpg/signed-by=\/etc\/apt\/keyrings\/microsoft.gpg/' \
        > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql18 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file first (helps Docker cache this step)
COPY requirements.txt .

# Install all required Python libraries
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of your project files into the container
COPY app.py .
COPY db_helper.py .
COPY vm_failure_model.pkl .

# Tell Docker which port the app will run on
EXPOSE 8000

# Command that runs when the container starts
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]