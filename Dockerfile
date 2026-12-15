FROM ubuntu:22.04

RUN mkdir terraform
WORKDIR /home/terraform

ARG DEBIAN_FRONTEND=noninteractive
ENV TZ=America\Mexico_City
RUN apt-get -y update
RUN apt-get -y upgrade
RUN apt-get install -y tzdata gpg gnupg2 wget lsb-release curl nano unzip

# Terraform: the official zip from releases.hashicorp.com, verified against the checksums
# committed in terraform_SHA256SUMS. The build fails if the hash does not match.
# Supply-chain freeze: never install it from the HashiCorp apt repository or without a
# pinned checksum (AGENTS.md section 7.1, docs/SECURITY.md).
ARG TERRAFORM_VERSION=1.17.2
ARG TARGETARCH
COPY terraform_SHA256SUMS /tmp/terraform_SHA256SUMS
RUN set -eu; \
    arch="${TARGETARCH:-amd64}"; \
    zip="terraform_${TERRAFORM_VERSION}_linux_${arch}.zip"; \
    cd /tmp; \
    curl -fsSLo "$zip" "https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}/${zip}"; \
    grep " ${zip}\$" terraform_SHA256SUMS | sha256sum -c -; \
    unzip -o "$zip" terraform -d /usr/local/bin; \
    rm -f "$zip" terraform_SHA256SUMS; \
    terraform version

# instalar cli AWS
# RUN snap install aws-cli --classic
RUN curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
RUN unzip awscliv2.zip
RUN ./aws/install
