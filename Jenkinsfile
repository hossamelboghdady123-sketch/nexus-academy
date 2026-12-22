pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build Docker Image') {
            steps {
                sh 'docker build -t nexus-academy:${BUILD_NUMBER} .'
            }
        }

        stage('Django System Check') {
            steps {
                sh '''
                    docker run --rm \
                      --network host \
                      -e DJANGO_SECRET_KEY=ci-only-test-secret \
                      -e DJANGO_DEBUG=False \
                      -e DB_NAME=nexus_academy \
                      -e DB_USER=ci_user \
                      -e DB_PASSWORD=ci-only-password \
                      -e DB_HOST=127.0.0.1 \
                      -e DB_PORT=5432 \
                      nexus-academy:${BUILD_NUMBER} \
                      python manage.py check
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
