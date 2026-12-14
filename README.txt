MAPLE & CO. - RAILWAY DEPLOYMENT

FILES
- app.py: Flask website
- requirements.txt: Python packages
- Procfile: Railway production start command

DEPLOY WITH GITHUB
1. Create a GitHub repository.
2. Upload app.py, requirements.txt, and Procfile to the repository root.
3. In Railway, create a project and choose Deploy from GitHub Repo.
4. Select the repository and wait for the first deployment.
5. In the Railway service Settings, set the Start Command to:
   gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120
6. In Variables, add:
   ADMIN_USERNAME = choose-your-admin-name
   ADMIN_PASSWORD = choose-a-long-unique-password
   SECRET_KEY = a-long-random-secret-value
   COOKIE_SECURE = true
7. Generate a public domain from the service Networking settings.

PERSISTENT STORAGE (IMPORTANT)
The website stores its SQLite database and uploaded photos in DATA_DIR.
On Railway, DATA_DIR uses RAILWAY_VOLUME_MOUNT_PATH automatically.

To keep shop edits and uploaded photos after redeployments:
1. Open your Railway project.
2. Add a Volume to the Flask service.
3. Set its Mount Path to /data.
4. Redeploy the service.

Without a persistent Volume, local SQLite data and uploaded photos may be lost
when Railway replaces the container.

DEFAULT LOCAL DEMO LOGIN
admin / 1234
Do not keep these demo credentials on a public deployment. Set ADMIN_USERNAME
and ADMIN_PASSWORD in Railway Variables before sharing the website.

LOCAL RUN
pip install -r requirements.txt
python app.py
