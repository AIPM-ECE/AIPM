# Owners (Jalil, Elfried) : administration courante des secrets, sans le jeton root.
path "kv/*"                  { capabilities = ["create", "read", "update", "delete", "list", "patch"] }
path "auth/approle/role/*"   { capabilities = ["read", "list", "update"] }
path "sys/policies/acl/*"    { capabilities = ["read", "list"] }
path "sys/storage/raft/snapshot" { capabilities = ["read"] }
path "sys/audit"             { capabilities = ["read", "sudo"] }
path "auth/token/lookup-self" { capabilities = ["read"] }
