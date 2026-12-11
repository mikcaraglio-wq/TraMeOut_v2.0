# Deploying to Google Cloud Run

This guide puts the backend and the frontend on [Cloud Run](https://cloud.google.com/run) (containers that run only while they handle requests) with the data in a managed PostgreSQL such as [Neon](https://neon.tech). Everything is done with the `gcloud` command-line tool and Docker.

```
Browser --> Cloud Run "tmo-frontend" (nginx, static pages)
Browser --> Cloud Run "tmo-backend"  (API + login) --> PostgreSQL (Neon)
Your laptop (Garmin sync, run locally) -------------> PostgreSQL (same database)
```

**What stays on your own computer:** the Garmin login and the sync. Cloud Run gives CPU only while a request is being served and has no permanent disk, so it suits neither a long background download nor stored Garmin tokens. Run the app locally against the same cloud database (`DATABASE_URL` in `.env`) whenever you want to sync.

> **Costs:** an idle Cloud Run service costs nothing, and the free tier is large for a personal app, but a billing account with a payment method is required. Budget alerts only **email** you; they do not stop anything. The real protection is `--max-instances` (below). Check **Billing, Reports** after the first week.

## 0. Prerequisites

- A Google Cloud account with a billing account (use 2-step verification), the [`gcloud` CLI](https://cloud.google.com/sdk/docs/install) and Docker (running without `sudo`).
- A cloud PostgreSQL and its **direct** (non-pooled) connection string.
- The login secrets from the README (`python3 -m app.auth_setup`).

Nothing in this repository contains a project ID. Variables below are yours:

```bash
gcloud auth login
PROJECT_ID=tmo-$(openssl rand -hex 3)     # must be globally unique
REGION=europe-west3                       # pick one near your database
gcloud projects create $PROJECT_ID --name="TraMeOut"
gcloud config set project $PROJECT_ID
gcloud config set run/region $REGION
gcloud billing accounts list
gcloud billing projects link $PROJECT_ID --billing-account=XXXXXX-XXXXXX-XXXXXX
gcloud services enable run.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com
```

## 1. Registry for the images

```bash
gcloud artifacts repositories create tmo --repository-format=docker --location=$REGION
gcloud auth configure-docker $REGION-docker.pkg.dev
```

## 2. Secrets and an identity for the backend

A *service account* is an identity for a program. This one may read only the three secrets.

```bash
gcloud iam service-accounts create tmo-backend --display-name="TraMeOut backend"
SA=tmo-backend@$PROJECT_ID.iam.gserviceaccount.com

read -rs V; printf %s "$V" | sed -E 's#^postgres(ql)?://#postgresql+psycopg://#' \
  | gcloud secrets create tmo-database-url --data-file=-          # paste the Neon URL, Enter
read -rs V; printf %s "$V" | gcloud secrets create tmo-app-secret-key --data-file=-     # APP_SECRET_KEY value
read -rs V; printf %s "$V" | gcloud secrets create tmo-app-password-hash --data-file=-  # APP_PASSWORD_HASH value
unset V

for s in tmo-database-url tmo-app-secret-key tmo-app-password-hash; do
  gcloud secrets add-iam-policy-binding $s --member="serviceAccount:$SA" --role="roles/secretmanager.secretAccessor"
done
```


## 3. First deployment of the backend

```bash
IMG=$REGION-docker.pkg.dev/$PROJECT_ID/tmo/backend:v1
docker build --platform linux/amd64 -t $IMG ./backend && docker push $IMG

gcloud run deploy tmo-backend --image=$IMG --service-account=$SA \
  --port=8000 --allow-unauthenticated \
  --min-instances=0 --max-instances=2 --cpu=1 --memory=512Mi \
  --set-secrets=DATABASE_URL=tmo-database-url:latest,APP_SECRET_KEY=tmo-app-secret-key:latest,APP_PASSWORD_HASH=tmo-app-password-hash:latest \
  --set-env-vars=CORS_ORIGINS=http://localhost:8080

BACKEND_URL=$(gcloud run services describe tmo-backend --format='value(status.url)')
curl -s $BACKEND_URL/health                                   # {"status":"ok"}
curl -s -o /dev/null -w "%{http_code}\n" $BACKEND_URL/athletes   # 401 = login protection works
```

`--allow-unauthenticated` only lets browsers reach the service; the application's own login protects the data. `--max-instances` limits how much can run, and so how much can be billed.

## 4. First deployment of the frontend

The backend address is baked into the frontend when it is built, so the backend comes first.

```bash
gcloud iam service-accounts create tmo-frontend --display-name="TraMeOut frontend"
FIMG=$REGION-docker.pkg.dev/$PROJECT_ID/tmo/frontend:v1
docker build --platform linux/amd64 --build-arg VITE_API_URL=$BACKEND_URL -t $FIMG ./frontend
docker push $FIMG

gcloud run deploy tmo-frontend --image=$FIMG \
  --service-account=tmo-frontend@$PROJECT_ID.iam.gserviceaccount.com \
  --port=80 --allow-unauthenticated \
  --min-instances=0 --max-instances=2 --cpu=1 --memory=512Mi

# Allow the new website to call the API (CORS):
FRONT_URL=$(gcloud run services describe tmo-frontend --format='value(status.url)')
gcloud run services update tmo-backend --update-env-vars=CORS_ORIGINS=$FRONT_URL
echo $FRONT_URL
```

Open the printed address and log in. The first request after a pause takes a few seconds (a "cold start"), because a container and the database wake up.

## 5. Updating

After the first deployment, new versions need one command:

```bash
scripts/deploy-cloud-run.sh            # or: backend | frontend
```

It tags each image with the git commit, so you always know which code is running.

The script only runs where you run it, and nothing in the cloud triggers it. Pushing to GitHub does not deploy anything.

It works on any computer that has:

- a clone of the repository (the script uses git for the image tag),
- Docker, running without sudo,
- gcloud, logged in with gcloud auth login to the same Google account, with the project set (gcloud config set project <id>),
- Docker authorised for the registry (gcloud auth configure-docker europe-west3-docker.pkg.dev).

So on a second computer, such as your HPZ8G5 machine, you set up those four things once and then it works the same way. Nothing from the script or the guide contains a secret. Your passwords stay in Secret Manager and in your local .env, which the script never reads.

Two things to remember:

- Deploying is manual. If you change the code and push to GitHub, the cloud version stays on the old image until you run scripts/deploy-cloud-run.sh. The commit tag shows which version is live.
Commit before you deploy. The tag comes from the current commit, and -dirty means there were uncommitted changes in that build. It still works, but you can't trace it back exactly.

- Automatic deployment on every push (CI/CD with GitHub Actions) is possible later, and it's the natural next learning step. It needs a service account key or keyless authentication set up, so we'd do it carefully.



Variables are saved (project ID and region aren't secrets):

cat > ~/.tmo-gcloud.sh <<EOF
export PROJECT_ID=$(gcloud config get-value project)
export REGION=europe-west3
EOF
source ~/.tmo-gcloud.sh

when opening a new terminal:

source ~/.tmo-gcloud.sh 

restores them





## 6. Rolling back

```bash
gcloud run revisions list --service=tmo-backend
gcloud run services update-traffic tmo-backend --to-revisions=REVISION_NAME=100
```

## 7. Changing a secret

Secrets are read when an instance starts. Add a new version, then force a new revision:

```bash
read -rs V; printf %s "$V" | gcloud secrets versions add tmo-app-password-hash --data-file=-; unset V
gcloud run services update tmo-backend --update-env-vars=REDEPLOY=$(date +%s)
```

## 8. Checking the deployment is safe

```bash
curl -s -o /dev/null -w "docs: %{http_code}\n" $BACKEND_URL/docs               # expect 404
gcloud run services describe tmo-backend --format=yaml | grep -nE "AUTH_DISABLED|ENABLE_DOCS"   # expect nothing
gcloud run services logs read tmo-backend --limit=30
```

## 9. Known limits

- One shared password and no per-user accounts. Each wrong guess costs about a second, but guesses can run in parallel, so use a long passphrase. Lowering `--concurrency` (for example 20) reduces how many run at once.
- The Sync button in the cloud version reports that the athlete is not connected to Garmin. Sync from your laptop.
- Old images in the registry cost a little storage; delete versions you no longer need.

## 10. Removing everything

```bash
gcloud projects delete $PROJECT_ID
```

This deletes the services, secrets and images, and stops all charges. Your Neon database is separate and unaffected.
