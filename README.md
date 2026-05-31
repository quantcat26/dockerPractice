# Introduction

A simple Docker practice project that now runs as a small interactive web microservice.

It lets you add, delete, and clear guestbook-style messages from the browser. Data is stored in a JSON file, so if you mount a Docker volume it will survive container restarts.

## Core concepts

### Dockerfile

Dockerfile is a text file(like script) that contains a set of instructions to build a Docker image. It specifies the base image, the commands to run, and the files to include in the image. The Dockerfile is used by the Docker engine to create an image that can be run as a container.

### Image

snapshot, just like a virtual machine image, but much smaller and more efficient. It contains everything needed to run an application, including the code, runtime, libraries, and dependencies.

### Container

A container is a runtime instance of an image. It is a lightweight, standalone, and executable package that includes everything needed to run a piece of software, including the code, runtime, system tools, libraries, and settings. Containers are isolated from each other and the host system, allowing them to run consistently across different environments.

Image
|
|-> Container 1
|
|-> Container 2
| ...

### Volume

Since deleting a container will lose the data inside the container, volumes can save the data. (Like disks, save data even if the PC shuts down.)

```
container1  container2  container3  ...
	|----------------|---------------|----------|
			 |
		 Volume1     Volume2     ...
```

### Commands

#### Run locally

```bash
python3 -m pip install -r requirements.txt
python3 app.py
```

Open http://127.0.0.1:5000 in your browser.

#### Build

```bash
docker build -t my_docker .
```

`-t my_docker`: tag and the name of image

`.`: tell the docker it should find the Dockerfile from current folder

> Note: Need to launch Docker Desktop App

#### Run

```bash
docker run -p 80:5000 -d my_docker
```

`-p 80:5000`: map port `80` on the host machine to port `5000` in the container.

`-d` detach : run container in background

#### Volume

```bash
docker volume create my_docker_data
or
docker run -p 80:5000 -v my_docker_data:/data -d my_docker
```

`-v my_docker_data:/data` : Data volume name: container path [: options]

> If `Data volume name` is absolute path, it will saved on local host.(Bind Mount)

#### Other cmds

```bash
docker ps                                 # list all containers
docker stop <containerID>
docker restart <containerID>
docker rm <containerID>
docker exec -it <containerID> /bin/bash   # launch a romote shell
```

#### Docker compose

For manage multiple containers, like web server, db server

```bash
docker compose up -d          # launch all containers according docker-compose.yml
docker compose donw           # stop and delete all containers
docker compose donw --volume  # stop and delete all containers AND volume
```

## References

https://docs.docker.com/desktop/

https://yeasy.gitbook.io/docker_practice
