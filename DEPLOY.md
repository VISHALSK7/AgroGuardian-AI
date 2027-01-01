# Deploying AgroGuardian AI with Automatic Git-Push Updates

Because the backend runs TensorFlow 2.19 + 6 EfficientNet-B0 Keras models (~161 MB), it requires a Docker host with at least 2 GB RAM (Vercel's serverless Python limit is 250 MB). The cleanest free production architecture is:

1. **Database**: **MongoDB Atlas** (Free M0 cluster)
2. **Backend**: **Hugging Face Spaces (Docker SDK — Free 16 GB RAM)** or **Railway / Render**
3. **Frontend**: **Vercel** (Free — connected to GitHub `VISHALSK7/AgroGuardian-AI`)

Once connected, **every `git push origin main` automatically updates both the live frontend and live backend.**

---

## Step 1: Create a Free Cloud Database (MongoDB Atlas)
1. Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas/register) and create a free **M0** cluster.
2. Create a database user (username + password) and under **Network Access**, allow access from anywhere (`0.0.0.0/0`).
3. Click **Connect -> Drivers** and copy your connection string:
   ```
   mongodb+srv://<user>:<password>@<cluster>.mongodb.net/agroguardian?retryWrites=true&w=majority
   ```

---

## Step 2: Deploy the Backend (Hugging Face Spaces — Free 16 GB RAM)
1. Create a free account/token on [Hugging Face](https://huggingface.co/settings/tokens) (with **Write** permission).
2. Create a new Space: **Space Name** = `agroguardian-backend`, **SDK** = `Docker` -> `Blank`.
3. In your Hugging Face Space **Settings -> Variables and secrets**, add:
   - **Secrets**: `MONGO_URI`, `SECRET_KEY`, `JWT_SECRET`, `GEMINI_API_KEY`, `OPENWEATHER_API_KEY`, `GOOGLE_TRANSLATE_API_KEY`, `OPENAI_API_KEY` (optional), `FAST2SMS_API_KEY` (optional)
   - **Variables**: `FLASK_ENV=production`, `GEMINI_MODEL=gemini-2.0-flash`, `GOOGLE_CLIENT_ID=<your-google-client-id>`, `CORS_ORIGINS=*` (or your Vercel URL once created)
4. Enable automatic deploys on every `git push`:
   - In GitHub (`VISHALSK7/AgroGuardian-AI` -> **Settings -> Secrets and variables -> Actions**):
     - Add **Variable**: `HF_SPACE_REPO` = `<your-hf-username>/agroguardian-backend`
     - Add **Secret**: `HF_TOKEN` = `<your-hf-write-token>`
   - Every push to `main` touching `backend/` will automatically rebuild and redeploy your Hugging Face Space!
   - Your backend URL will be: `https://<your-hf-username>-agroguardian-backend.hf.space`

*(Alternative: Connect `VISHALSK7/AgroGuardian-AI` to **Railway** or **Render** using `render.yaml` — they also auto-deploy on every `git push`.)*

---

## Step 3: Deploy the Frontend (Vercel)
1. Go to [Vercel](https://vercel.com/new) and import `VISHALSK7/AgroGuardian-AI`.
2. Vercel will automatically detect `vercel.json` (builds `frontend/dist`).
3. Under **Environment Variables**, add:
   - `VITE_API_URL` = `https://<your-hf-username>-agroguardian-backend.hf.space/api`
   - `VITE_GOOGLE_CLIENT_ID` = `140515608547-n7ktudrvpo08o08ilesp2lpf6nn6ff8m.apps.googleusercontent.com`
4. Click **Deploy**.
5. Copy your live Vercel URL (e.g., `https://agro-guardian-ai.vercel.app`) and:
   - Add it to **Google Cloud Console -> OAuth 2.0 Client ID -> Authorized JavaScript origins** so Google Sign-In works on your live URL.
   - Set `CORS_ORIGINS` on your backend to include that exact URL (note: `*.vercel.app` is already allowed by default in `backend/app.py`).

---

## Daily Workflow After Setup
Whenever you make any change locally:
```bash
git add .
git commit -m "Describe your change"
git push origin main
```
- **Vercel** immediately rebuilds & deploys the frontend in ~20 seconds.
- **GitHub Actions** automatically pushes & rebuilds the backend on Hugging Face Spaces whenever `backend/` changes.
