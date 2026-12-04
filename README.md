# DataVision – AI-Powered Data Analytics Dashboard

**Turn your data into insights.**

DataVision is a web-based data analysis platform designed to transform uploaded datasets into interactive dashboards and visualizations. Upload an Excel or CSV file and explore your data through a clean, user-friendly interface.

---

## Overview

DataVision aims to simplify data analysis by helping users move from raw datasets to meaningful visual representations without manually building every chart.

The project includes a React frontend, a Python backend, and a Docker-based deployment setup.

## Key Features

- **Data Upload:** Upload Excel and CSV datasets.
- **Interactive Dashboards:** Explore data through visual dashboards.
- **Data Visualization:** Present data using interactive charts.
- **Modern Interface:** Clean and responsive user experience.
- **Backend API:** Python-based backend for data processing.
- **Database Integration:** PostgreSQL database support.
- **Containerized Deployment:** Run the application using Docker Compose.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI & Styling | Tailwind CSS, Lucide React |
| Data Visualization | Apache ECharts |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Deployment | Docker, Docker Compose |

## Project Structure

```text
AI-Data-Dashboard/
│
├── backend/
│   ├── app/
│   └── tests/
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── Dockerfile
│   └── package.json
│
├── docs/
│   └── DEPLOYMENT.md
│
├── infrastructure/
│
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

Make sure you have installed:

- Python 3.10+
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/om01158946425-bit/AI-Data-Dashboard.git
cd AI-Data-Dashboard
```

### 2. Run the Backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment:

**Windows:**

```powershell
venv\Scripts\activate
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

Install dependencies and start the server:

```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

### 3. Run the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL displayed by Vite in your browser.

## Running with Docker

DataVision also supports Docker Compose deployment.

1. Copy `.env.example` to `.env`.
2. Set the required environment variables:
   - `POSTGRES_PASSWORD`
   - `JWT_SECRET`
3. Build and start the services:

```bash
docker compose up -d --build
```

Open:

```text
http://localhost:8080
```

For production deployment, HTTPS configuration, and database backups, see [Deployment Guide](docs/DEPLOYMENT.md).

## Running Tests

To run backend tests:

```bash
cd backend
python -m unittest discover -s tests -v
```

To run frontend tests:

```bash
cd frontend
npm test
```

## Roadmap

Planned improvements include:

- Advanced data analysis capabilities.
- More visualization options.
- AI-assisted insights and recommendations.
- Enhanced dashboard customization.
- Improved data processing and performance.

## Contributing

Contributions, suggestions, and bug reports are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Commit your changes.
4. Open a Pull Request.

## Author

**Omar Mohamed**

GitHub: [@om01158946425-bit](https://github.com/om01158946425-bit)

---

*DataVision – Making data easier to understand.*
