# Deploying TheFinSkool on cPanel (Python App / Phusion Passenger)

## 1. Prerequisites in cPanel
1. Open **Setup Python App** in cPanel and click **Create Application**:
   - **Python version**: `3.11` (or `3.12` / `3.10`+)
   - **Application root**: `finskool` (folder in your home directory, e.g. `/home/<cpanel_user>/finskool`)
   - **Application URL**: Select your domain (`yourdomain.com`, URI `/`)
   - **Application startup file**: `passenger_wsgi.py`
   - **Application Entry point**: `application`
2. Ensure **AutoSSL / Let's Encrypt** is enabled for your domain so `https://yourdomain.com` is active.

## 2. Upload Project Files
Upload your project files (excluding your local Windows `venv/` and `db.sqlite3`) into `/home/<cpanel_user>/finskool/` via **File Manager** (upload a `.zip` and Extract) or **Git / SFTP / SSH**.

## 3. Configure `.env` (or cPanel Environment Variables)
Create `/home/<cpanel_user>/finskool/.env` from `.env.example`:
```ini
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<generate-a-long-random-key>
DJANGO_ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
DJANGO_SECURE_COOKIES=True
```

## 4. Install Dependencies, Migrate, Seed & Collect Static
In cPanel **Terminal** (or SSH), activate the cPanel Python virtualenv shown at the top of the **Setup Python App** page, then run:
```bash
cd ~/finskool
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_catalog
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

## 5. Restart the App
Back in **Setup Python App**, click **Restart**.
- Storefront: `https://yourdomain.com/`
- Admin panel: `https://yourdomain.com/admin/`
