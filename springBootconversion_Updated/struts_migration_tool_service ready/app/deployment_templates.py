"""Deterministic deployment files for generated Spring Boot applications."""


def deployment_files(provider: str) -> dict[str, str]:
    provider = provider.lower().strip()
    if provider == "aws":
        return {
            "Procfile": "web: java -jar application.jar\n",
            ".ebextensions/01-healthcheck.config": """option_settings:
  aws:elasticbeanstalk:application:environment:
    SERVER_PORT: 5000
  aws:elasticbeanstalk:environment:process:default:
    HealthCheckPath: /actuator/health
""",
            ".github/workflows/deploy.yml": """name: Build and Deploy to AWS Elastic Beanstalk

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

env:
  AWS_REGION: ${{ vars.AWS_REGION }}
  EB_APPLICATION_NAME: ${{ vars.EB_APPLICATION_NAME }}
  EB_ENVIRONMENT_NAME: ${{ vars.EB_ENVIRONMENT_NAME }}
  EB_S3_BUCKET: ${{ vars.EB_S3_BUCKET }}

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      - name: Set up Java
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '17'
          cache: maven
      - name: Build and test
        run: mvn --batch-mode clean verify
      - name: Configure AWS credentials (OIDC)
        uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-region: ${{ env.AWS_REGION }}
          role-to-assume: ${{ secrets.AWS_DEPLOY_ROLE_ARN }}
      - name: Package Elastic Beanstalk application
        run: |
          mkdir eb-package
          JAR="$(find target -maxdepth 1 -type f -name '*.jar' ! -name 'original-*' | head -n 1)"
          test -n "$JAR"
          cp "$JAR" eb-package/application.jar
          cp Procfile eb-package/Procfile
          cd eb-package
          zip -r ../eb-deployment.zip .
      - name: Upload deployment bundle
        run: |
          VERSION_LABEL="github-${GITHUB_SHA::12}-${GITHUB_RUN_NUMBER}"
          echo "VERSION_LABEL=$VERSION_LABEL" >> "$GITHUB_ENV"
          aws s3 cp eb-deployment.zip "s3://${EB_S3_BUCKET}/${VERSION_LABEL}.zip"
      - name: Create application version
        run: |
          aws elasticbeanstalk create-application-version \
            --application-name "$EB_APPLICATION_NAME" \
            --version-label "$VERSION_LABEL" \
            --source-bundle S3Bucket="$EB_S3_BUCKET",S3Key="$VERSION_LABEL.zip"
      - name: Deploy
        run: |
          aws elasticbeanstalk update-environment \
            --environment-name "$EB_ENVIRONMENT_NAME" \
            --version-label "$VERSION_LABEL"
          aws elasticbeanstalk wait environment-updated --environment-names "$EB_ENVIRONMENT_NAME"
""",
            "DEPLOYMENT.md": """# AWS Elastic Beanstalk deployment

This generated configuration targets an existing AWS Elastic Beanstalk Java SE environment. The GitHub workflow builds/tests the app, packages the executable JAR with a `Procfile`, uploads it to S3, creates an application version, and updates the environment.

## GitHub repository variables
- `AWS_REGION` — for example `ap-south-1`
- `EB_APPLICATION_NAME` — existing Elastic Beanstalk application name
- `EB_ENVIRONMENT_NAME` — existing Elastic Beanstalk environment name
- `EB_S3_BUCKET` — existing S3 bucket in the same region

## GitHub repository secret
- `AWS_DEPLOY_ROLE_ARN` — IAM role ARN trusted for GitHub Actions OIDC

Configure AWS IAM OIDC trust for this repository and least-privilege permissions for S3 upload and Elastic Beanstalk application-version/environment updates. Do not use long-lived AWS access keys. The environment must use a compatible Java SE platform. Generating these files does not mean a cloud deployment has occurred.
""",
        }
    if provider == "gcp":
        return {
            "Dockerfile": """FROM eclipse-temurin:17-jre
WORKDIR /app
COPY target/application.jar app.jar
ENV PORT=8080
EXPOSE 8080
ENTRYPOINT ["sh", "-c", "java -Dserver.port=${PORT:-8080} -jar /app/app.jar"]
""",
            "cloudbuild.yaml": """steps:
  - name: maven:3.9-eclipse-temurin-17
    entrypoint: mvn
    args: ['--batch-mode', 'clean', 'verify']
  - name: gcr.io/cloud-builders/docker
    args: ['build', '-t', '${_REGION}-docker.pkg.dev/$PROJECT_ID/${_AR_REPOSITORY}/${_SERVICE}:$COMMIT_SHA', '.']
  - name: gcr.io/cloud-builders/docker
    args: ['push', '${_REGION}-docker.pkg.dev/$PROJECT_ID/${_AR_REPOSITORY}/${_SERVICE}:$COMMIT_SHA']
images:
  - '${_REGION}-docker.pkg.dev/$PROJECT_ID/${_AR_REPOSITORY}/${_SERVICE}:$COMMIT_SHA'
substitutions:
  _REGION: asia-south1
  _AR_REPOSITORY: migrated-apps
  _SERVICE: struts-migrated-app
""",
            ".github/workflows/deploy.yml": """name: Build and Deploy to Google Cloud Run

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  id-token: write

env:
  GCP_PROJECT_ID: ${{ vars.GCP_PROJECT_ID }}
  GCP_REGION: ${{ vars.GCP_REGION }}
  GCP_AR_REPOSITORY: ${{ vars.GCP_AR_REPOSITORY }}
  GCP_SERVICE: ${{ vars.GCP_SERVICE }}

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      - name: Set up Java
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '17'
          cache: maven
      - name: Build and test
        run: mvn --batch-mode clean verify
      - name: Authenticate to Google Cloud with Workload Identity Federation
        uses: google-github-actions/auth@v2
        with:
          workload_identity_provider: ${{ secrets.GCP_WORKLOAD_IDENTITY_PROVIDER }}
          service_account: ${{ secrets.GCP_SERVICE_ACCOUNT }}
      - name: Set up gcloud
        uses: google-github-actions/setup-gcloud@v2
      - name: Configure Docker
        run: gcloud auth configure-docker "${GCP_REGION}-docker.pkg.dev" --quiet
      - name: Build and push image
        run: |
          IMAGE="${GCP_REGION}-docker.pkg.dev/${GCP_PROJECT_ID}/${GCP_AR_REPOSITORY}/${GCP_SERVICE}:${GITHUB_SHA}"
          docker build -t "$IMAGE" .
          docker push "$IMAGE"
          echo "IMAGE=$IMAGE" >> "$GITHUB_ENV"
      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy "$GCP_SERVICE" \
            --image "$IMAGE" \
            --project "$GCP_PROJECT_ID" \
            --region "$GCP_REGION" \
            --platform managed \
            --quiet
""",
            "DEPLOYMENT.md": """# Google Cloud Run deployment

This configuration deploys the Spring Boot container to Cloud Run. The workflow runs Maven tests, builds/pushes a container to Artifact Registry, and deploys the image to Cloud Run.

## GitHub repository variables
- `GCP_PROJECT_ID` — target Google Cloud project ID
- `GCP_REGION` — for example `asia-south1`
- `GCP_AR_REPOSITORY` — existing Artifact Registry Docker repository
- `GCP_SERVICE` — Cloud Run service name

## GitHub repository secrets
- `GCP_WORKLOAD_IDENTITY_PROVIDER` — full Workload Identity Provider resource name
- `GCP_SERVICE_ACCOUNT` — service account email

Configure Workload Identity Federation for this GitHub repository and grant the service account least-privilege Artifact Registry and Cloud Run permissions. Enable Cloud Run, Artifact Registry, and IAM Credentials APIs. Do not store service-account JSON keys in GitHub. Generating these files does not mean a cloud deployment has occurred.
""",
        }
    raise ValueError("cloud_provider must be either 'aws' or 'gcp'.")
