# syntax=docker/dockerfile:1.12
# =============================================================================
# Contrôleur Jenkins d'AIPM : image officielle LTS + outils de livraison (Docker, Helm, kubectl,
# Terraform, Vault, Ansible), versions épinglées et vérifiées.
# Les builds Docker s'exécutent dans le démon « dind » voisin (TLS), jamais sur l'hôte.
# Aucun secret dans cette image : JCasC lit les secrets d'amorçage dans /run/secrets.
# =============================================================================
FROM jenkins/jenkins:lts-jdk21

ARG TERRAFORM_VERSION=1.17.3
ARG VAULT_VERSION=2.2.2
ARG ANSIBLE_CORE_SPEC=">=2.18,<3"
ARG HELM_VERSION=4.3.3
ARG KUBECTL_VERSION=1.37.4

USER root
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# Docker CLI + compose + buildx (dépôt officiel Docker), outils système.
# hadolint ignore=DL3008
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl gnupg jq unzip rsync openssh-client python3 python3-venv \
 && install -m 0755 -d /etc/apt/keyrings \
 && curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc \
 && echo "deb [signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
      > /etc/apt/sources.list.d/docker.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends docker-ce-cli docker-buildx-plugin docker-compose-plugin \
 && rm -rf /var/lib/apt/lists/*

# Terraform et Vault CLI : binaires officiels, empreintes SHA-256 vérifiées.
RUN set -eux; arch="$(dpkg --print-architecture)"; \
    for p in "terraform:${TERRAFORM_VERSION}" "vault:${VAULT_VERSION}"; do \
      n="${p%%:*}"; v="${p##*:}"; base="https://releases.hashicorp.com/${n}/${v}"; \
      curl -fsSLO "${base}/${n}_${v}_linux_${arch}.zip"; \
      curl -fsSL "${base}/${n}_${v}_SHA256SUMS" | grep "_linux_${arch}.zip" | sha256sum -c -; \
      unzip -o "${n}_${v}_linux_${arch}.zip" "${n}" -d /usr/local/bin; rm -f "${n}_${v}_linux_${arch}.zip"; \
    done; \
    terraform version; vault version

# Helm et kubectl : binaires officiels, empreintes SHA-256 vérifiées.
RUN set -eux; arch="$(dpkg --print-architecture)"; \
    curl -fsSLO "https://get.helm.sh/helm-v${HELM_VERSION}-linux-${arch}.tar.gz"; \
    echo "$(curl -fsSL "https://get.helm.sh/helm-v${HELM_VERSION}-linux-${arch}.tar.gz.sha256sum" | cut -d' ' -f1)  helm-v${HELM_VERSION}-linux-${arch}.tar.gz" | sha256sum -c -; \
    tar -xzf "helm-v${HELM_VERSION}-linux-${arch}.tar.gz" --strip-components=1 -C /usr/local/bin "linux-${arch}/helm"; \
    rm -f "helm-v${HELM_VERSION}-linux-${arch}.tar.gz"; \
    curl -fsSLo /usr/local/bin/kubectl "https://dl.k8s.io/release/v${KUBECTL_VERSION}/bin/linux/${arch}/kubectl"; \
    echo "$(curl -fsSL "https://dl.k8s.io/release/v${KUBECTL_VERSION}/bin/linux/${arch}/kubectl.sha256")  /usr/local/bin/kubectl" | sha256sum -c -; \
    chmod 0755 /usr/local/bin/kubectl; helm version; kubectl version --client

# Ansible dans un environnement virtuel isolé (action « socle-vps »).
RUN python3 -m venv /opt/ansible \
 && /opt/ansible/bin/pip install --no-cache-dir "ansible-core${ANSIBLE_CORE_SPEC}" \
 && ln -s /opt/ansible/bin/ansible /opt/ansible/bin/ansible-playbook /opt/ansible/bin/ansible-galaxy /usr/local/bin/

USER jenkins

# Plugins figés dans l'image (reproductible, pas d'installation manuelle par l'UI).
COPY --chown=jenkins:jenkins plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt --verbose

ENV JAVA_OPTS="-Djenkins.install.runSetupWizard=false -Dhudson.model.DirectoryBrowserSupport.CSP=\"sandbox allow-scripts; default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'\"" \
    CASC_JENKINS_CONFIG=/var/jenkins_home/casc.yaml
