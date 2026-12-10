# Owners (Terraform) : gestion de la STRUCTURE de Vault, sans le jeton root. Rôle à privilège
# élevé, à n'attribuer qu'aux Owners (politiques « owner,iac »).
path "sys/mounts"              { capabilities = ["read"] }
path "sys/mounts/kv"           { capabilities = ["create", "read", "update"] }
path "sys/mounts/kv/tune"      { capabilities = ["read", "update"] }
path "kv/config"               { capabilities = ["read", "update"] }
path "sys/auth"                { capabilities = ["read"] }
path "sys/auth/userpass"       { capabilities = ["create", "read", "update", "sudo"] }
path "sys/auth/userpass/tune"  { capabilities = ["read", "update", "sudo"] }
path "sys/policies/acl/*"      { capabilities = ["create", "read", "update", "delete", "list"] }
path "sys/auth/kubernetes"     { capabilities = ["create", "read", "update", "sudo"] }
path "sys/auth/kubernetes/tune" { capabilities = ["read", "update", "sudo"] }
path "auth/kubernetes/config"  { capabilities = ["create", "read", "update"] }
path "auth/kubernetes/role/*"  { capabilities = ["create", "read", "update", "delete", "list"] }
path "sys/audit"               { capabilities = ["read", "sudo"] }
path "sys/audit/*"             { capabilities = ["create", "read", "update", "sudo"] }
path "auth/token/create"       { capabilities = ["update"] }   # jeton enfant du provider Terraform
path "auth/token/lookup-self"  { capabilities = ["read"] }
# Vault >= 2.1.2 : le réglage (tune) d'une méthode d'authentification via sys/mounts exige sudo.
path "sys/mounts/auth/*"       { capabilities = ["read", "update", "sudo"] }
