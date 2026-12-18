# ADR 0001: Use Moto S3 for local object storage instead of MinIO

- Status: accepted
- Date: 2026-12-18

## Context

`docs/04-ENVIRONMENT-SETUP.md` specifies MinIO for local S3-compatible storage.
On the development machine used for this build, the `minio/minio` and `minio/mc`
images can no longer be pulled (Docker Hub reports the repository as unavailable,
and MinIO's Quay registry rejects anonymous pulls). The stack must still come up
locally without requiring private registry credentials.

## Decision

Run **Moto** (S3 service only) as the local object store, exposed on
`localhost:4566`, with a one-shot `aws-cli` container that creates the documents
bucket. The application continues to speak plain S3 through `aioboto3`, so no
application code depends on which emulator is running.

## Consequences

- `docker-compose.yml` defines `objectstore` (Moto) + `s3-init` instead of
  `minio` + `minio-init`.
- `S3_ENDPOINT` is `http://localhost:4566` on the host and
  `http://objectstore:4566` inside the compose network.
- Production remains unchanged: any S3-compatible store (real S3, MinIO, ...)
  works by changing configuration only.
- Moto is a development-only emulator; if MinIO images become available again,
  swapping back is a compose-only change.
