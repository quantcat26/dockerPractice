# get offical image from DockerHub
#  image name: version (can found in tags)
FROM python:3.11-slim-bookworm

# work directory
WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV DATA_FILE=/data/entries.json

# copy all file from local to image
# . means current workDir
COPY . .

# create container instance
RUN pip3 install --no-cache-dir -r requirements.txt

EXPOSE 5000

# the cmd that to be run after the container created
CMD [ "python3", "app.py" ]