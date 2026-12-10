// =============================================================================
// Accès au cluster K3s depuis Jenkins, partagé par Jenkinsfile et Jenkinsfile.exploitation.
//   def cluster = load 'infra/jenkins/cluster.groovy'
//   cluster.avecCluster { sh 'kubectl -n aipm-prod get pods' }
//
// L'API Kubernetes n'est PAS exposée sur Internet : Jenkins ouvre un tunnel SSH vers le VPS
// (clé et empreinte d'hôte lues dans Vault), puis s'authentifie avec le jeton du
// ServiceAccount « jenkins-deployer », limité aux namespaces aipm-staging et aipm-prod.
// =============================================================================

def avecCluster(Closure corps) {
  withVault(vaultSecrets: [
    [path: 'kv/ci/ssh', engineVersion: 2, secretValues: [
      [envVar: 'SSH_KEY', vaultKey: 'private_key'],
      [envVar: 'SSH_KNOWN_HOSTS', vaultKey: 'known_hosts'],
    ]],
    [path: 'kv/ci/kubernetes', engineVersion: 2, secretValues: [
      [envVar: 'KUBE_TOKEN', vaultKey: 'token'],
      [envVar: 'KUBE_CA', vaultKey: 'ca_crt'],
    ]],
  ]) {
    def dossier = "${env.WORKSPACE}@tmp/k8s-${env.BUILD_NUMBER}"
    withEnv(["KUBECONFIG=${dossier}/kubeconfig", "K8S_DIR=${dossier}"]) {
      try {
        sh '''
          set -eu
          umask 077
          mkdir -p "$K8S_DIR"
          printf '%s\\n' "$SSH_KEY" > "$K8S_DIR/cle"
          printf '%s\\n' "$SSH_KNOWN_HOSTS" > "$K8S_DIR/known_hosts"
          printf '%s\\n' "$KUBE_CA" > "$K8S_DIR/ca.crt"
          # Un port par exécuteur : develop, main et l'exploitation peuvent tourner en même temps.
          port=$((16443 + ${EXECUTOR_NUMBER:-0}))
          ssh -i "$K8S_DIR/cle" -o UserKnownHostsFile="$K8S_DIR/known_hosts" -o StrictHostKeyChecking=yes \
              -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
              -M -S "$K8S_DIR/tunnel.sock" -fN -L "127.0.0.1:$port:127.0.0.1:6443" "deploy@${AIPM_VPS_HOST:?AIPM_VPS_HOST manquant}"
          kubectl config set-cluster aipm --server="https://127.0.0.1:$port" \
              --certificate-authority="$K8S_DIR/ca.crt" --embed-certs=true >/dev/null
          kubectl config set-credentials jenkins-deployer --token="$KUBE_TOKEN" >/dev/null
          kubectl config set-context aipm --cluster=aipm --user=jenkins-deployer >/dev/null
          kubectl config use-context aipm >/dev/null
          kubectl get nodes -o wide
        '''
        corps()
      } finally {
        sh '''
          ssh -S "$K8S_DIR/tunnel.sock" -O exit aipm-vps >/dev/null 2>&1 || true
          rm -rf "$K8S_DIR"
        '''
      }
    }
  }
}

// helm upgrade avec retour automatique à la révision précédente si les pods ne deviennent
// pas prêts (Helm 4 : --rollback-on-failure remplace --atomic).
def deployer(String environnement, String description) {
  avecCluster {
    sh """
      set -eu
      helm upgrade --install aipm infra/helm/aipm \\
        --namespace aipm-${environnement} \\
        -f infra/helm/aipm/values-${environnement}.yaml \\
        -f rapports/release-values.yaml \\
        --rollback-on-failure --wait=watcher --timeout 8m \\
        --history-max 10 --description '${description}'
      kubectl -n aipm-${environnement} rollout status deployment/aipm-api --timeout=180s
      helm -n aipm-${environnement} history aipm --max 5
    """
  }
}

return this
