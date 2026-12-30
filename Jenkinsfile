pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Frontend Build') {
            steps {
                dir('frontend') {
                    sh """docker run --rm -v "$WORKSPACE/frontend:/app" -w /app node:22-alpine sh -c "npm ci && npm run build" """
                }
            }
        }

        stage('Build Docker Image') {
            steps {
                sh 'docker build -t nexus-academy:${BUILD_NUMBER} .'
            }
        }

        stage('Security Scan') {
            steps {
                sh 'trivy image --exit-code 1 --severity HIGH,CRITICAL nexus-academy:${BUILD_NUMBER}'
            }
        }

        stage('Django System Check') {
            steps {
                sh '''
                    docker run --rm \
                      -e DJANGO_SECRET_KEY=ci-only-test-secret \
                      -e DJANGO_DEBUG=False \
                      -e DB_NAME=nexus_academy \
                      -e DB_USER=ci_user \
                      -e DB_PASSWORD=ci-only-password \
                      -e DB_HOST=localhost \
                      nexus-academy:${BUILD_NUMBER} \
                      python manage.py check
                '''
            }
        }

        stage('Automated Tests') {
            steps {
                sh '''
                    set -eu

                    NETWORK="nexus-ci-${BUILD_NUMBER}"
                    DB_CONTAINER="nexus-ci-db-${BUILD_NUMBER}"

                    cleanup() {
                        docker rm -f "$DB_CONTAINER" 2>/dev/null || true
                        docker network rm "$NETWORK" 2>/dev/null || true
                    }

                    trap cleanup EXIT

                    docker network create "$NETWORK"

                    docker run -d \
                      --name "$DB_CONTAINER" \
                      --network "$NETWORK" \
                      -e POSTGRES_DB=nexus_academy \
                      -e POSTGRES_USER=ci_user \
                      -e POSTGRES_PASSWORD=ci-only-password \
                      postgres:13

                    READY=0
                    for i in $(seq 1 30); do
                        if docker exec "$DB_CONTAINER" \
                            pg_isready -U ci_user -d nexus_academy; then
                            READY=1
                            break
                        fi
                        sleep 2
                    done

                    if [ "$READY" -ne 1 ]; then
                        echo "PostgreSQL failed to start"
                        exit 1
                    fi

                    docker run --rm \
                      --network "$NETWORK" \
                      -e DJANGO_SECRET_KEY=ci-only-test-secret \
                      -e DJANGO_DEBUG=False \
                      -e DB_NAME=nexus_academy \
                      -e DB_USER=ci_user \
                      -e DB_PASSWORD=ci-only-password \
                      -e DB_HOST="$DB_CONTAINER" \
                      -e DB_PORT=5432 \
                      nexus-academy:${BUILD_NUMBER} \
                      python manage.py test -v 2
                '''
            }
        }
    }

    post {
        success {
            echo 'NEXUS Academy CI Pipeline completed successfully!'
        }
        failure {
            echo 'NEXUS Academy CI Pipeline failed. Check the logs.'
        }
    }
}
