# Deploy on free Vercel + Supabase (first version)

One Vercel project runs everything: the web app and the Python backend. Supabase holds the database and the files.
Files are limited to 25 MB each (`MAX_UPLOAD_BYTES`); Supabase's free plan allows at most 50 MB per file and 1 GB in total.

**Not yet tried on the real services.** The code and tests are done; the steps below are the first real run.
Expect to fix small things (see "If something fails").

## 1. Supabase (about 10 minutes)
1. Create a project. Save the database password.
2. **Database:** Project Settings → Database → Connection string → *Transaction pooler*. Copy it (port 6543). This is `DATABASE_URL`.
   Also copy the *Direct connection* string for step 4.
3. **Files:** Storage → New bucket named `files`, **private**. Set its file size limit to 25 MB.
4. Storage → S3 Connection: copy the **endpoint** and **region**, then create an access key. You get an access key ID and a secret.

## 2. Vercel
1. Put this folder in a GitHub repository, then Add New → Project → import it. Leave the framework as detected.
2. Settings → Environment Variables (Production):

| Name | Value |
|---|---|
| `APP_ENV` | `production` |
| `SECRET_KEY` | a long random string (`python -c "import secrets;print(secrets.token_urlsafe(48))"`) |
| `DATABASE_URL` | the *transaction pooler* string from step 1 |
| `STORAGE_BACKEND` | `s3` |
| `S3_BUCKET` | `files` |
| `S3_ENDPOINT` | the S3 endpoint from Supabase |
| `S3_REGION` | the region from Supabase |
| `AWS_ACCESS_KEY_ID` | the access key ID |
| `AWS_SECRET_ACCESS_KEY` | the secret |
| `CRON_SECRET` | another long random string |

3. Deploy.

## 3. Make the database (once, from your computer)
```
cd backend
pip install -r requirements.txt
export DATABASE_URL="<the DIRECT connection string>"
alembic upgrade head
python -m app.cli create-team --team-name "Your team" --name "Your Name" --email you@example.com
```
Use the direct string here, not the pooler. Then open your Vercel address and sign in.

## 4. Check it works
Sign in, create a task, upload a small image and a video, download both, mark done, approve.

## If something fails
- **Upload fails in the browser, but the page is fine:** the storage address may not allow uploads from your site. Check the browser console for a CORS message and tell me what it says.
- **Downloads open instead of saving, or show the wrong name:** Supabase may ignore the download-name setting. Tell me; there is a fallback.
- **500 errors right after sign-in:** usually `DATABASE_URL`. It must be the pooler string, with your password.
- **Day's work missing at midnight:** it is created when the dashboard opens, and again by a daily job at 03:00 UTC.

## Free plan limits to know
- Vercel free (Hobby) may be restricted to personal, non-commercial use. Read Vercel's Terms before the team depends on it.
- Supabase free pauses a project after a week with no use, and the first visit after a pause is slow.
- The first request after a quiet period on Vercel is slower (a cold start).
