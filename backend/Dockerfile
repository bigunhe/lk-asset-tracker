# Step 1: Boot from a lightweight, secure Linux image pre-loaded with Python 3.11
FROM python:3.11-alpine

# Step 2: Create and switch to the isolated workspace folder
WORKDIR /app

# Step 3: Install system-level dependencies required for compiling database drivers
RUN apk add --no-cache gcc musl-dev postgresql-dev

# Step 4: Copy ONLY the package manifest to lock down the caching layer
COPY requirements.txt .

# Step 5: Execute the installation inside the container's isolated filesystem
RUN pip install --no-cache-dir -r requirements.txt

# Step 6: Copy the rest of the application source code files from your Mac
COPY . .

# Step 7: Expose the network port the container will listen on internally
EXPOSE 8000

# Step 8: Define the runtime execution command to boot the asynchronous server
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]