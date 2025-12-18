# Genesis Complex Hostel Management System

A Flask-based web application for managing hostel residents, rooms, and fee payments.

## Features
- 👥 Student Management (Add, Edit, Delete, View)
- 🚪 Room Allocation & Tracking
- 💰 Monthly Rent Fee Management
- 📊 Monthly Payment Reports
- 🔐 Admin Authentication

## Default Login
- **Username:** admin
- **Password:** admin123

## Local Development
```bash
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Deploy to Render
1. Push this code to GitHub
2. Go to [render.com](https://render.com) and sign up
3. Click "New" → "Web Service"
4. Connect your GitHub repository
5. Render will auto-detect settings from `render.yaml`
6. Click "Create Web Service"

Your app will be live at `https://your-app-name.onrender.com`

## Tech Stack
- **Backend:** Flask (Python)
- **Database:** SQLite
- **Frontend:** Bootstrap 5
- **PWA:** Installable on mobile/desktop
