// =============================================================================
// Pipeline de livraison continue (CD) d'AIPM — Jenkins (Docker Desktop) -> Docker Hub -> K3s (VPS)
//
//   develop : qualité -> SonarQube -> build -> scans -> env. éphémère -> tests -> push -> STAGING (Helm, auto)
//   main    : idem -> push -> Terraform (plan) -> validation humaine -> PRODUCTION (Helm) -> smoke tests
//
// Règles d'or appliquées :
//   * aucun secret dans le dépôt, l'image ou les logs : tout vient de Vault à l'exécution
//     (withVault / identifiants « Vault » de Jenkins, masqués dans la console) ;
//   * on publie EXACTEMENT l'image testée (même ID), puis on déploie par digest (immuable) ;
//   * chaque échec arrête la chaîne (fail fast) ; un déploiement raté est annulé par Helm
//     (--rollback-on-failure), et des smoke tests ratés déclenchent un helm rollback.
//
// Outils exécutés en conteneurs jetables dans le démon Docker « dind » de Jenkins : rien à
// installer sur le poste. Versions épinglées ci-dessous, mises à jour par PR (Dependabot ne lit pas ce fichier).
// =============================================================================

// --- Versions des outils (une seule source de vérité) --------------------------
// (variable de « binding », sans def : visible dans les fonctions et dans le pipeline)
OUTILS = [
  uv        : 'ghcr.io/astral-sh/uv:0.11-python3.12-trixie-slim',
  trivy     : 'aquasec/trivy:0.69.3',              // version saine connue (cf. CVE-2026-33634)
  gitleaks  : 'zricethezav/gitleaks:v8.30.1',
  hadolint  : 'hadolint/hadolint:v2.16.1',
  sonar     : 'sonarsource/sonar-scanner-cli:11',
  zap       : 'ghcr.io/zaproxy/zaproxy:stable',
  kubeconform: 'ghcr.io/yannh/kubeconform:v0.8.0',
]
CLUSTER = null   // chargé à l'étape Préparation (infra/jenkins/cluster.groovy)

// Lance une commande dans un conteneur jetable, avec le workspace monté sur /work.
// L'utilisateur Jenkins (uid 1000) est conservé : pas de fichiers root dans le workspace.
def enConteneur(Map a) {
  def reseau = a.reseau ?: 'none'
  def envs = (a.env ?: []).collect { "-e ${it}" }.join(' ')
  def volumes = (a.volumes ?: []).collect { "-v ${it}" }.join(' ')
  sh """
    docker run --rm --init --network ${reseau} --user 1000:1000 \\
      -e HOME=/tmp ${envs} ${volumes} \\
      -v "\$WORKSPACE:/work" -w /work \\
      ${a.entrypoint ? "--entrypoint ${a.entrypoint}" : ''} ${a.image} ${a.cmd}
  """
}

pipeline {
  agent any

  options {
    timestamps()
    ansiColor('xterm')
    timeout(time: 75, unit: 'MINUTES')
    buildDiscarder(logRotator(numToKeepStr: '30', artifactNumToKeepStr: '10'))
    disableConcurrentBuilds()
    skipStagesAfterUnstable()
  }

  parameters {
    booleanParam(name: 'TERRAFORM_APPLY', defaultValue: false,
      description: 'Appliquer le plan Terraform (Vault, Docker Hub) après validation manuelle')
    booleanParam(name: 'SAUTER_DAST', defaultValue: false,
      description: 'Ne pas lancer le scan OWASP ZAP (à justifier dans la description du build)')
  }

  environment {
    // --- À adapter une fois (valeurs NON secrètes) ---
    DOCKERHUB_NAMESPACE = 'dajbinary'
    DOMAINE_PROD        = 'aipm.example.fr'
    DOMAINE_STAGING     = 'staging.aipm.example.fr'
    VAULT_ADDR          = 'https://vault.aipm.example.fr'
    // --- Dérivées ---
    REPO_API       = "docker.io/${DOCKERHUB_NAMESPACE}/aipm-api"
    REPO_INGESTION = "docker.io/${DOCKERHUB_NAMESPACE}/aipm-ingestion"
    REPO_FRONTEND  = "docker.io/${DOCKERHUB_NAMESPACE}/aipm-frontend"
    CI_PROJECT     = "aipm-ci-${BUILD_NUMBER}"
    COMPOSE_CI     = "docker compose -p aipm-ci-${BUILD_NUMBER} --project-directory infra/compose -f infra/compose/compose.yaml"
    DOCKER_BUILDKIT = '1'
  }

  stages {
    // =========================================================================
    stage('Préparation') {
      steps {
        script {
          env.SHORT_SHA = sh(script: 'git rev-parse --short=12 HEAD', returnStdout: true).trim()
          env.IMAGE_TAG = "${env.BRANCH_NAME.replaceAll('[^A-Za-z0-9._-]', '-')}-${env.BUILD_NUMBER}-${env.SHORT_SHA}"
          env.AVEC_FRONTEND = fileExists('frontend/package.json') ? 'true' : 'false'
          CLUSTER = load 'infra/jenkins/cluster.groovy'
          currentBuild.description = "${env.IMAGE_TAG}"
        }
        // Caches partagés entre builds (uv, trivy), possédés par l'uid 1000 de Jenkins.
        sh "docker run --rm --user 0 -v aipm-uv-cache:/c1 -v aipm-trivy-cache:/c2 ${OUTILS.uv} chown 1000:1000 /c1 /c2"
        sh '''
          mkdir -p rapports
          docker version --format 'Docker {{.Server.Version}}'
          docker compose version
          echo "Image : $IMAGE_TAG | frontend présent : $AVEC_FRONTEND"
        '''
      }
    }

    // =========================================================================
    stage('Qualité et sécurité du code') {
      parallel {
        stage('Lint + tests unitaires') {
          steps {
            script {
              enConteneur(image: OUTILS.uv, reseau: 'bridge',
                env: ['UV_FROZEN=1', 'UV_CACHE_DIR=/cache/uv', 'UV_PROJECT_ENVIRONMENT=/tmp/venv'],
                volumes: ['aipm-uv-cache:/cache/uv'],
                cmd: '''sh -ec "
                  uv sync --locked
                  uv run ruff check --output-format=json -o rapports/ruff.json . || true
                  uv run ruff check .
                  uv run ruff format --check .
                  uv run --with pytest-cov pytest -q \
                    --cov=aipm_agents --cov=aipm_backend --cov=aipm_ingestion \
                    --cov-report=xml:rapports/coverage.xml --junitxml=rapports/junit-unitaires.xml
                "''')
            }
          }
          post { always { junit allowEmptyResults: true, testResults: 'rapports/junit-unitaires.xml' } }
        }

        stage('Secrets (gitleaks)') {
          steps {
            script {
              enConteneur(image: OUTILS.gitleaks,
                cmd: 'git --redact --no-banner --exit-code 1 --config .gitleaks.toml --report-format sarif --report-path rapports/gitleaks.sarif .')
            }
          }
        }

        stage('Dépendances (pip-audit) + SAST (bandit)') {
          steps {
            script {
              enConteneur(image: OUTILS.uv, reseau: 'bridge',
                env: ['UV_CACHE_DIR=/cache/uv'], volumes: ['aipm-uv-cache:/cache/uv'],
                cmd: '''sh -ec "
                  uv export --frozen --no-dev --no-emit-workspace --format requirements-txt -o /tmp/req.txt
                  uvx pip-audit -r /tmp/req.txt --disable-pip --require-hashes --progress-spinner off
                  uvx bandit -q -r agents/src backend/src ingestion/src -f json -o rapports/bandit.json || true
                  uvx bandit -q -r agents/src backend/src ingestion/src --severity-level medium --confidence-level medium
                "''')
            }
          }
        }

        stage('Manifestes Kubernetes (helm lint, kubeconform)') {
          steps {
            sh '''
              set -eu
              d="sha256:$(printf '0%.0s' $(seq 64))"
              mkdir -p rapports/k8s
              for e in staging prod; do
                helm lint infra/helm/aipm --strict -f infra/helm/aipm/values-$e.yaml \\
                  --set api.image.digest=$d --set ingestion.image.digest=$d
                helm template aipm infra/helm/aipm --namespace aipm-$e -f infra/helm/aipm/values-$e.yaml \\
                  --set api.image.digest=$d --set ingestion.image.digest=$d \\
                  --set frontend.enabled=true --set frontend.image.digest=$d \\
                  --api-versions monitoring.coreos.com/v1 --api-versions traefik.io/v1alpha1 \\
                  > rapports/k8s/aipm-$e.yaml
              done
            '''
            script {
              // Schémas Kubernetes officiels ; les CRD (Traefik, Prometheus) sont ignorées faute de schéma local.
              enConteneur(image: OUTILS.kubeconform, reseau: 'bridge',
                cmd: '-strict -summary -ignore-missing-schemas -kubernetes-version 1.37.0 rapports/k8s/aipm-staging.yaml rapports/k8s/aipm-prod.yaml')
              enConteneur(image: OUTILS.trivy, reseau: 'bridge',
                env: ['TRIVY_CACHE_DIR=/cache/trivy'], volumes: ['aipm-trivy-cache:/cache/trivy'],
                cmd: 'config --severity HIGH,CRITICAL --exit-code 1 rapports/k8s')
            }
          }
        }

        stage('Dockerfiles + IaC (hadolint, trivy config)') {
          steps {
            script {
              for (f in ['docker/python.Dockerfile', 'docker/frontend.Dockerfile', 'infra/jenkins/Dockerfile']) {
                sh "docker run --rm -i -v \"\$WORKSPACE/.hadolint.yaml:/.config/hadolint.yaml:ro\" ${OUTILS.hadolint} < ${f}"
              }
              enConteneur(image: OUTILS.trivy, reseau: 'bridge',
                env: ['TRIVY_CACHE_DIR=/cache/trivy'], volumes: ['aipm-trivy-cache:/cache/trivy'],
                cmd: 'config --severity HIGH,CRITICAL --exit-code 1 --skip-dirs infra/terraform/.terraform .')
            }
          }
        }
      }
    }

    // =========================================================================
    stage('SonarQube') {
      steps {
        withSonarQubeEnv('sonarqube') {
          script {
            // Sources de sonar-project.properties, plus le front dès qu'il existe.
            env.SONAR_FRONT = env.AVEC_FRONTEND == 'true' ?
              '-Dsonar.sources=agents/src,backend/src,ingestion/src,docker,infra,frontend' : ''
          }
          // --network host : le conteneur partage le réseau du démon dind et résout « sonarqube ».
          sh """
            docker run --rm --network host --user 1000:1000 -e HOME=/tmp \\
              -e SONAR_HOST_URL -e SONAR_TOKEN="\$SONAR_AUTH_TOKEN" \\
              -v "\$WORKSPACE:/work" -w /work ${OUTILS.sonar} \\
              -Dsonar.projectBaseDir=/work ${env.SONAR_FRONT ?: ''} \\
              -Dsonar.projectVersion=${env.IMAGE_TAG} \\
              -Dsonar.scm.revision=\$(git rev-parse HEAD) \\
              -Dsonar.working.directory=/work/.scannerwork
          """
        }
      }
    }

    stage('Quality Gate') {
      steps {
        timeout(time: 10, unit: 'MINUTES') {
          waitForQualityGate abortPipeline: true
        }
      }
    }

    // =========================================================================
    stage('Build des images') {
      steps {
        sh '''
          set -eu
          CREATED=$(date -u +%Y-%m-%dT%H:%M:%SZ)
          commun="--build-arg VERSION=$IMAGE_TAG --build-arg REVISION=$(git rev-parse HEAD) --build-arg CREATED=$CREATED --pull --load"

          docker buildx build $commun -f docker/python.Dockerfile --target api \
            --build-arg PACKAGE=aipm-backend -t "aipm-api:$IMAGE_TAG" .
          docker buildx build $commun -f docker/python.Dockerfile --target ingestion \
            --build-arg PACKAGE=aipm-ingestion -t "aipm-ingestion:$IMAGE_TAG" .
          if [ "$AVEC_FRONTEND" = "true" ]; then
            docker buildx build $commun -f docker/frontend.Dockerfile -t "aipm-frontend:$IMAGE_TAG" frontend
          fi
          docker image ls --filter "reference=aipm-*:$IMAGE_TAG" --format 'table {{.Repository}}\t{{.Tag}}\t{{.Size}}'
        '''
      }
    }

    stage('Hygiène, vulnérabilités et SBOM des images') {
      steps {
        script {
          def services = ['api', 'ingestion'] + (env.AVEC_FRONTEND == 'true' ? ['frontend'] : [])
          for (s in services) {
            sh """
              set -eu
              img="aipm-${s}:\$IMAGE_TAG"
              user=\$(docker image inspect -f '{{.Config.User}}' "\$img")
              case "\$user" in ''|root|0|0:0) echo "ERREUR : \$img tourne en root"; exit 1;; esac
              # GPG_KEY : empreinte PUBLIQUE de signature de Python, héritée de l'image officielle (pas un secret).
              if docker image inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "\$img" | grep -v '^GPG_KEY=' | grep -Eiq '^[^=]*(KEY|SECRET|PASSWORD|TOKEN)='; then
                echo "ERREUR : variable sensible dans l'ENV de \$img"; exit 1
              fi
            """
            // Scan de l'image exacte qui sera publiée (exportée en tar) : vulnérabilités + secrets, puis SBOM.
            sh "docker save -o \"\$WORKSPACE/rapports/${s}.tar\" \"aipm-${s}:\$IMAGE_TAG\""
            try {
              enConteneur(image: OUTILS.trivy, reseau: 'bridge',
                env: ['TRIVY_CACHE_DIR=/cache/trivy'], volumes: ['aipm-trivy-cache:/cache/trivy'],
                cmd: "image --input rapports/${s}.tar --scanners vuln,secret --ignore-unfixed --severity CRITICAL --exit-code 1")
              enConteneur(image: OUTILS.trivy, reseau: 'bridge',
                env: ['TRIVY_CACHE_DIR=/cache/trivy'], volumes: ['aipm-trivy-cache:/cache/trivy'],
                cmd: "image --input rapports/${s}.tar --scanners vuln --format cyclonedx --output rapports/sbom-${s}.cdx.json")
            } finally {
              sh "rm -f \"\$WORKSPACE/rapports/${s}.tar\""
            }
          }
        }
      }
    }

    // =========================================================================
    stage('Environnement éphémère') {
      environment {
        API_IMAGE       = "aipm-api:${env.IMAGE_TAG}"
        INGESTION_IMAGE = "aipm-ingestion:${env.IMAGE_TAG}"
        FRONTEND_IMAGE  = "aipm-frontend:${env.IMAGE_TAG}"
        AIPM_ENV        = 'ci'
        COMPOSE_PROFILES = "${env.AVEC_FRONTEND == 'true' ? 'e2e,web' : 'e2e'}"
      }
      steps {
        sh '$COMPOSE_CI up -d --wait --wait-timeout 240'
        sh '$COMPOSE_CI ps'
      }
    }

    stage('Tests') {
      parallel {
        stage('Tests de services') {
          steps {
            script {
              enConteneur(image: OUTILS.uv, reseau: "${env.CI_PROJECT}_front",
                env: ['UV_FROZEN=1', 'UV_CACHE_DIR=/cache/uv', 'UV_PROJECT_ENVIRONMENT=/tmp/venv',
                      'API_URL=http://api:8000'],
                volumes: ['aipm-uv-cache:/cache/uv'],
                cmd: 'uv run pytest tests/services -q --junitxml=rapports/junit-services.xml')
            }
          }
          post { always { junit allowEmptyResults: true, testResults: 'rapports/junit-services.xml' } }
        }

        stage('Tests E2E (Selenium)') {
          steps {
            script {
              def front = env.AVEC_FRONTEND == 'true' ? 'FRONTEND_URL=http://frontend:3000' : 'FRONTEND_URL='
              enConteneur(image: OUTILS.uv, reseau: "${env.CI_PROJECT}_front",
                env: ['UV_FROZEN=1', 'UV_CACHE_DIR=/cache/uv', 'UV_PROJECT_ENVIRONMENT=/tmp/venv',
                      'SELENIUM_URL=http://selenium:4444/wd/hub', 'API_URL=http://api:8000', front],
                volumes: ['aipm-uv-cache:/cache/uv'],
                cmd: 'uv run --with selenium pytest tests/e2e -q --junitxml=rapports/junit-e2e.xml')
            }
          }
          post {
            always {
              junit allowEmptyResults: true, testResults: 'rapports/junit-e2e.xml'
              archiveArtifacts allowEmptyArchive: true, artifacts: 'rapports/e2e/*.png'
            }
          }
        }

        stage('DAST (OWASP ZAP)') {
          when { expression { !params.SAUTER_DAST } }
          steps {
            sh 'mkdir -p rapports/zap && chmod 777 rapports/zap && cp tests/securite/zap-regles.tsv rapports/zap/'
            script {
              // -I : les avertissements (WARN) figurent dans le rapport sans bloquer. Tout autre code
              // que 0 arrête le pipeline : 1 = règle FAIL déclenchée, 3 = le scan lui-même a échoué.
              def code = sh(returnStatus: true, script: """
                docker run --rm --network ${env.CI_PROJECT}_front -v "\$WORKSPACE/rapports/zap:/zap/wrk:rw" \\
                  ${OUTILS.zap} zap-api-scan.py -t http://api:8000/openapi.json -f openapi \\
                  -c zap-regles.tsv -r zap.html -J zap.json -I
              """)
              if (code != 0) { error(code == 1 ? 'OWASP ZAP : vulnérabilité bloquante détectée' : "OWASP ZAP : scan en erreur (code ${code})") }
            }
          }
          post {
            always {
              publishHTML(target: [reportDir: 'rapports/zap', reportFiles: 'zap.html',
                                   reportName: 'OWASP ZAP', allowMissing: true, keepAll: true,
                                   alwaysLinkToLastBuild: true])
            }
          }
        }
      }
    }

    // =========================================================================
    stage('Publication sur Docker Hub') {
      when { anyOf { branch 'develop'; branch 'main' } }
      steps {
        withVault(vaultSecrets: [[path: 'kv/ci/dockerhub', engineVersion: 2, secretValues: [
          [envVar: 'DOCKERHUB_USER', vaultKey: 'username'],
          [envVar: 'DOCKERHUB_TOKEN', vaultKey: 'token'],
        ]]]) {
          sh '''
            set -eu
            export DOCKER_CONFIG="$WORKSPACE@tmp/docker-config"; mkdir -p "$DOCKER_CONFIG"
            trap 'docker logout >/dev/null 2>&1 || true; rm -rf "$DOCKER_CONFIG"' EXIT
            printf '%s' "$DOCKERHUB_TOKEN" | docker login -u "$DOCKERHUB_USER" --password-stdin

            publier() {  # $1 = image locale testée, $2 = dépôt Docker Hub
              docker tag "$1" "$2:$IMAGE_TAG"
              docker tag "$1" "$2:$BRANCH_NAME"            # étiquette mobile, pour information
              # push -q écrit la référence sur stdout : seul le digest doit sortir de la fonction.
              docker push -q "$2:$IMAGE_TAG" >/dev/null
              docker push -q "$2:$BRANCH_NAME" >/dev/null
              digest=$(docker buildx imagetools inspect "$2:$IMAGE_TAG" --format '{{json .Manifest.Digest}}' | tr -d '"')
              case "$digest" in sha256:*) printf '%s' "$digest" ;; *) echo "digest illisible pour $2" >&2; return 1 ;; esac
            }
            api=$(publier "aipm-api:$IMAGE_TAG" "$REPO_API")
            ing=$(publier "aipm-ingestion:$IMAGE_TAG" "$REPO_INGESTION")
            front=""
            if [ "$AVEC_FRONTEND" = "true" ]; then front=$(publier "aipm-frontend:$IMAGE_TAG" "$REPO_FRONTEND"); fi

            # Fichier de release : trace de ce qui sera déployé, par digest (immuable), archivée.
            cat > rapports/release.json <<EOF
{
  "aipm_release": "$IMAGE_TAG",
  "aipm_api_image": "$REPO_API@$api",
  "aipm_ingestion_image": "$REPO_INGESTION@$ing",
  "aipm_frontend_image": "${front:+$REPO_FRONTEND@$front}",
  "aipm_git_sha": "$(git rev-parse HEAD)"
}
EOF
            cat rapports/release.json

            # Valeurs Helm de la release : images par digest (immuables).
            cat > rapports/release-values.yaml <<EOF
api:
  image: { repository: "$REPO_API", digest: "$api" }
ingestion:
  image: { repository: "$REPO_INGESTION", digest: "$ing" }
frontend:
  enabled: $([ -n "$front" ] && echo true || echo false)
  image: { repository: "$REPO_FRONTEND", digest: "${front:-}" }
EOF
          '''
        }
        archiveArtifacts artifacts: 'rapports/release.json, rapports/release-values.yaml, rapports/sbom-*.cdx.json', fingerprint: true
      }
    }

    // =========================================================================
    stage('Terraform (Vault, Docker Hub)') {
      when { anyOf { branch 'main'; expression { params.TERRAFORM_APPLY } } }
      steps {
        withCredentials([
          string(credentialsId: 'vault-role-id', variable: 'VAULT_ROLE_ID'),
          string(credentialsId: 'vault-secret-id', variable: 'VAULT_SECRET_ID'),
        ]) {
          withVault(vaultSecrets: [[path: 'kv/ci/dockerhub', engineVersion: 2, secretValues: [
            [envVar: 'DOCKER_USERNAME', vaultKey: 'username'],
            [envVar: 'DOCKER_PASSWORD', vaultKey: 'token'],
          ]]]) {
            dir('infra/terraform') {
              sh '''
                set -eu
                export VAULT_TOKEN=$(vault write -field=token auth/approle/login role_id="$VAULT_ROLE_ID" secret_id="$VAULT_SECRET_ID")
                terraform init -input=false -backend-config="path=$JENKINS_HOME/tfstate/aipm/terraform.tfstate"
                code=0
                terraform plan -input=false -lock-timeout=60s -out=tfplan \
                  -var "dockerhub_namespace=$DOCKERHUB_NAMESPACE" -detailed-exitcode || code=$?
                [ "$code" -ne 1 ] || { echo "terraform plan en échec"; exit 1; }
                echo "terraform plan : code $code (0 = rien à faire, 2 = changements à appliquer)"
                terraform show -no-color tfplan > "$WORKSPACE/rapports/terraform-plan.txt"
              '''
            }
          }
        }
        archiveArtifacts artifacts: 'rapports/terraform-plan.txt', allowEmptyArchive: true
        script {
          if (params.TERRAFORM_APPLY) {
            input message: 'Appliquer le plan Terraform (voir artefact terraform-plan.txt) ?',
                  ok: 'Appliquer', submitter: 'owners'
            withCredentials([
              string(credentialsId: 'vault-role-id', variable: 'VAULT_ROLE_ID'),
              string(credentialsId: 'vault-secret-id', variable: 'VAULT_SECRET_ID'),
            ]) {
              withVault(vaultSecrets: [[path: 'kv/ci/dockerhub', engineVersion: 2, secretValues: [
                [envVar: 'DOCKER_USERNAME', vaultKey: 'username'],
                [envVar: 'DOCKER_PASSWORD', vaultKey: 'token'],
              ]]]) {
                dir('infra/terraform') {
                  sh '''
                    export VAULT_TOKEN=$(vault write -field=token auth/approle/login role_id="$VAULT_ROLE_ID" secret_id="$VAULT_SECRET_ID")
                    terraform apply -input=false -lock-timeout=60s tfplan
                  '''
                }
              }
            }
          }
        }
      }
    }

    // =========================================================================
    stage('Déploiement STAGING (Helm)') {
      when { branch 'develop' }
      steps { script { CLUSTER.deployer('staging', env.IMAGE_TAG) } }
    }

    stage('Validation production') {
      when { branch 'main' }
      steps {
        timeout(time: 2, unit: 'HOURS') {
          input message: "Déployer ${env.IMAGE_TAG} en PRODUCTION ?", ok: 'Déployer', submitter: 'owners'
        }
      }
    }

    stage('Déploiement PRODUCTION (Helm)') {
      when { branch 'main' }
      steps { script { CLUSTER.deployer('prod', env.IMAGE_TAG) } }
    }

    stage('Smoke tests après déploiement') {
      when { anyOf { branch 'develop'; branch 'main' } }
      steps {
        script {
          def domaine = env.BRANCH_NAME == 'main' ? env.DOMAINE_PROD : env.DOMAINE_STAGING
          enConteneur(image: OUTILS.uv, reseau: 'bridge',
            env: ['UV_FROZEN=1', 'UV_CACHE_DIR=/cache/uv', 'UV_PROJECT_ENVIRONMENT=/tmp/venv',
                  "API_URL=https://${domaine}/api"],
            volumes: ['aipm-uv-cache:/cache/uv'],
            cmd: 'uv run pytest tests/services -q -k "test_sante or openapi or refuse" --junitxml=rapports/junit-smoke.xml')
        }
      }
      post {
        always { junit allowEmptyResults: true, testResults: 'rapports/junit-smoke.xml' }
        failure {
          echo 'Smoke tests KO : helm rollback vers la révision précédente.'
          script {
            def ns = env.BRANCH_NAME == 'main' ? 'aipm-prod' : 'aipm-staging'
            CLUSTER.avecCluster {
              sh "helm -n ${ns} rollback aipm --wait --timeout 8m && helm -n ${ns} history aipm --max 3"
            }
          }
        }
      }
    }
  }

  // ===========================================================================
  post {
    always {
      sh 'API_IMAGE=x $COMPOSE_CI --profile e2e --profile web down -v --remove-orphans || true'
      sh '''
        docker image rm -f $(docker image ls -q --filter "reference=aipm-*:$IMAGE_TAG") 2>/dev/null || true
        docker builder prune -f --filter until=72h >/dev/null 2>&1 || true
      '''
      archiveArtifacts allowEmptyArchive: true,
        artifacts: 'rapports/*.json, rapports/*.xml, rapports/*.sarif, rapports/zap/zap.json, rapports/k8s/*.yaml'
    }
    success { echo "Livraison ${env.IMAGE_TAG} réussie." }
    failure { echo "Échec du pipeline ${env.IMAGE_TAG} : voir l'étape en rouge." }
    cleanup { cleanWs(deleteDirs: true, notFailBuild: true) }
  }
}
