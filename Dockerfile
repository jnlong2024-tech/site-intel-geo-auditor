# Official Apify Python base image (lightweight, no headless browser overhead)
FROM apify/actor-python:3.12

COPY requirements.txt ./
RUN echo "Python version:" && python --version \
    && pip install --no-cache-dir -r requirements.txt

COPY . ./

# Run the Actor as a module
CMD ["python3", "-m", "src"]
