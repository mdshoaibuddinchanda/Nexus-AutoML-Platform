# ADR 006: Artifact storage

**Status:** Accepted for the small deployment

Models and metrics are written to a private local volume, addressed by a
database record containing type, hash, filename, and experiment ownership. The
download route verifies both ownership and path containment.

S3/GCS is a future adapter for a larger deployment, not a capability claimed by
the current release.
