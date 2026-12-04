# Project rules

Read other agent memory only when authorized and relevant; write only own namespace. Shared changes require authorized review. Never store secrets, sensitive records or internal infrastructure details. Deduplicate, check UTF-8 limits (index 4096 bytes, rollover 6144, chunk cap 8192), preserve history, verify branch/blob SHAs and committed revision. No background or guaranteed session-end sync; no automatic GitHub Actions without approval. Repository rules are not enforced ACLs.
