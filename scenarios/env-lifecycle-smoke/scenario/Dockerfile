# The lifecycle scripts call only the AWS CLI.
FROM --platform=linux/amd64 public.ecr.aws/amazonlinux/amazonlinux:2023

RUN dnf install -y awscli-2 && dnf clean all

WORKDIR /app
