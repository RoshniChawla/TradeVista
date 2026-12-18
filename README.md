# 📈 TradeVista
### A Full-Stack Stock Trading Platform with Multi-Agent AI Stock Research

[![React](https://img.shields.io/badge/React-19-blue?logo=react)](https://react.dev/)
[![Node.js](https://img.shields.io/badge/Node.js-Express-green?logo=node.js)](https://nodejs.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-brightgreen?logo=mongodb)](https://mongodb.com/)
[![Python](https://img.shields.io/badge/Python-3.10-blue?logo=python)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/AI%20Service-Flask-black?logo=flask)](https://flask.palletsprojects.com/)
[![Gemini](https://img.shields.io/badge/LLM-Google%20Gemini-8E75B2)](https://ai.google.dev/)

TradeVista combines a MERN-based stock trading platform with a separate Python-based multi-agent AI research service. It brings together portfolio management, trading interfaces, technical and fundamental stock analysis, market-news sentiment, AI-powered debate, and Telegram notifications.

---

## 🚀 Live Demo

### 🌐 Landing Website
**https://trade-vista-jet.vercel.app**

### 📊 Trading Dashboard
**https://trade-vista-1qv9.vercel.app**

### ⚙ Backend API
**https://tradevista-backend-mdw0.onrender.com**

> The AI research service currently runs locally. Refer to the setup instructions below.

---

## 📖 Overview

TradeVista is a full-stack stock market project inspired by brokerage platforms such as **Zerodha**.

The project consists of two major components:

1. **Trading Platform:** A React-based landing website and trading dashboard backed by a Node.js/Express API and MongoDB.
2. **AI Stock Research System:** A Python Flask application that coordinates multiple specialized agents to analyze stocks and generate research-based verdicts.

The AI research system evaluates stocks using technical indicators, fundamental metrics, market news, and AI-powered Bull-Bear debate.

It is designed for research and decision support and does not execute real stock market trades.

---

## ✨ Features

### 🔐 Authentication and User Management
- User registration and login.
- Password hashing using bcrypt.
- JWT-based authentication.
- Protected API routes.
- User-specific holdings retrieval.

### 📊 Trading Dashboard
- Portfolio overview.
- Holdings management.
- Positions and orders.
- Interactive watchlist.
- Portfolio charts and visualizations.
- Buy-order workflow backed by the Express API.

### 🤖 Multi-Agent AI Stock Research

The AI research system consists of eight specialized agents:

| Agent | Responsibility |
|---|---|
| **Scout** | Screens the configured stock universe and shortlists stocks for analysis. |
| **Technician** | Evaluates price trends and technical indicators. |
| **Fundamentalist** | Reviews financial metrics and available analyst estimates. |
| **Newsdesk** | Collects market headlines and analyzes news sentiment. |
| **Bull** | Develops a bullish investment argument using available evidence. |
| **Bear** | Identifies risks and develops a bearish argument. |
| **Judge** | Evaluates Bull and Bear arguments and generates the final verdict. |
| **Messenger** | Handles Telegram alerts and daily analysis summaries. |

### 🧠 AI-Powered Debate and Verdicts
- Gemini-powered Bull, Bear, and Judge agents.
- Rule-based fallback when the LLM provider is unavailable or disabled.
- Final research verdicts: **BUY, WATCH, and AVOID**.
- Confidence scores and supporting analysis.
- Evidence-based evaluation of bullish and bearish arguments.

### 📈 Demo and Live Data Modes

**Demo Mode**
- Uses locally stored sample stock data.
- Supports repeatable offline analysis.
- Allows multiple stocks to be analyzed in one run.

**Live Mode**
- Retrieves available market data through Yahoo Finance.
- Collects financial news through Google News RSS.
- Analyzes the latest available daily market data.

Technical analysis includes:
- Simple Moving Average (SMA).
- Exponential Moving Average (EMA).
- Relative Strength Index (RSI).
- Moving Average Convergence Divergence (MACD).
- Relative Volume (RVOL).
- Recent price returns.

### 📲 Telegram Notifications
- Automated alerts for qualifying BUY verdicts.
- Confidence-based alert filtering.
- Duplicate alert prevention.
- Daily stock-analysis summaries.
- SQLite-based notification tracking.

### 🗄 Analysis History and Persistence
- SQLite storage for analysis runs and stock verdicts.
- Run status tracking.
- Telegram notification records.
- Recovery handling for unfinished runs after application restarts.

---

## 🏗 System Architecture

TradeVista contains a MERN trading application and a separate Flask-based AI research service.

```text
                     TRADEVISTA
                          |
           +--------------+--------------+
           |                             |
     React Frontend               React Dashboard
      Landing Page               Trading Interface
           |                             |
           +--------------+--------------+
                          |
                 Node.js / Express
                    Backend API
                          |
                      MongoDB
               Users, Holdings, Orders,
                     Positions


                AI RESEARCH SERVICE
                          |
                   Flask Application
                          |
                     Scout Agent
                          |
           +--------------+--------------+
           |              |              |
       Technician    Fundamentalist   Newsdesk
           |              |              |
           +--------------+--------------+
                          |
                   +------+------+
                   |             |
                  Bull          Bear
                   |             |
                   +------+------+
                          |
                        Judge
                          |
                   Final Verdict
                          |
                      Messenger
                          |
                   Telegram Alerts

               SQLite: Runs and Verdicts
```

---

## 🛠 Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React 19, React Router, Axios |
| Trading Dashboard | React 19, Material UI, Bootstrap, Chart.js |
| Backend | Node.js, Express 5 |
| Authentication | JWT, bcrypt |
| Trading Database | MongoDB, Mongoose |
| AI Service | Python 3.10, Flask |
| LLM Integration | Google Gemini API |
| Market Data | Yahoo Finance / yfinance |
| News Data | Google News RSS |
| AI Research Storage | SQLite |
| Notifications | Telegram Bot API |
| Deployment | Vercel, Render, MongoDB Atlas |

---

## 📂 Project Structure

```text
TradeVista/
|
|-- frontend/
|   |-- public/
|   |-- src/
|       |-- landing_page/
|       |-- index.js
|       |-- index.css
|
|-- dashboard/
|   |-- public/
|   |-- src/
|       |-- components/
|       |-- data/
|       |-- index.js
|
|-- backend/
|   |-- middleware/
|   |-- model/
|   |-- schemas/
|   |-- index.js
|
|-- ai-service/
|   |-- agents/
|   |-- demo_data/
|   |-- app.py
|   |-- data_sources.py
|   |-- llm.py
|   |-- scoring.py
|   |-- dashboard.html
|   |-- universe.json
|   |-- requirements.txt
|   |-- .env
|
|-- README.md
```

---

## 🔐 Authentication Flow

```text
User Registration / Login
          |
          v
Express Backend Validates Input
          |
          v
Password Checked / Hashed
          |
          v
JWT Token Generated on Login
          |
          v
Client Uses Token for Protected Requests
          |
          v
Authentication Middleware
          |
          v
Protected API Response
```

---

## 📡 Backend API Endpoints

The following endpoints are defined in the Express backend.

### Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/register` | Register a new user |
| POST | `/login` | Authenticate a user and return a JWT |

### Portfolio and Trading

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/allHoldings` | Retrieve the authenticated user's holdings |
| GET | `/allPositions` | Retrieve positions |
| POST | `/newOrder` | Save a new order |
| GET | `/test` | Check backend availability |

---

## 🚀 Getting Started

### Prerequisites
- Node.js and npm.
- Python 3.10.
- MongoDB connection string.
- Google Gemini API key for Gemini-powered analysis.
- Telegram bot token and chat ID for Telegram notifications.

### 1. Clone the Repository

```bash
git clone https://github.com/RoshniChawla/TradeVista.git
cd TradeVista
```

### 2. Configure and Start the Backend

```bash
cd backend
npm install
```

Create a `.env` file inside the `backend` folder:

```env
PORT=3002
MONGO_URL=YOUR_MONGODB_CONNECTION_STRING
JWT_SECRET=YOUR_JWT_SECRET
```

Start the backend:

```bash
npm start
```

### 3. Start the Frontend

Open a separate terminal from the project root:

```bash
cd frontend
npm install
npm start
```

### 4. Start the Trading Dashboard

Open another terminal from the project root:

```bash
cd dashboard
npm install
npm start
```

### 5. Configure and Start the AI Service

Open another terminal:

```bash
cd ai-service
python -m venv .venv
```

Activate the virtual environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the AI service's `.env` file with the required Gemini and, if used, Telegram credentials.

Start the Flask application:

```bash
python app.py
```

The local AI dashboard is available at:

**http://127.0.0.1:5000**

---

## 🔑 Environment Variables

Keep credentials in local `.env` files. Never commit API keys, database credentials, JWT secrets, or Telegram bot tokens.

### Backend

```env
PORT=3002
MONGO_URL=YOUR_MONGODB_CONNECTION_STRING
JWT_SECRET=YOUR_JWT_SECRET
```

### Frontend and Trading Dashboard

The deployed frontend and dashboard use the backend API URL:

```env
REACT_APP_API_URL=https://tradevista-backend-mdw0.onrender.com
```

### AI Service

Configure the Gemini provider and API key, along with Telegram credentials if notifications are enabled. Refer to the local AI service configuration for the exact variable names.

---

## ✅ Testing and Validation

The AI research service has been exercised with:

- Demo Mode and Live Mode runs.
- Gemini-powered Bull, Bear, and Judge analysis.
- Rule-based fallback with the LLM provider disabled.
- Multi-stock demo analysis.
- Handling of missing optional stock-data fields.
- Telegram alert delivery and duplicate prevention.
- Daily Telegram summary scheduling.
- SQLite run and verdict persistence.
- API input validation.
- Recovery of interrupted analysis runs.

---

## ⚠️ Limitations

- Live market data depends on third-party providers and their availability or rate limits.
- Live analysis uses the latest available daily data; it is not guaranteed to be real-time intraday data.
- Demo Mode uses sample data and illustrative technical indicators.
- Fundamental analysis depends on the financial and analyst data available from the data provider.
- News sentiment uses keyword-based classification and does not provide complete semantic understanding of every article.
- AI-generated research verdicts are informational and are not guaranteed investment outcomes.
- The platform does not execute real stock market trades.
- The AI research service operates as a separate application from the MERN trading components.

---

## 🚀 Future Enhancements

- Retrieval-Augmented Generation (RAG) for deeper financial research.
- More advanced financial news understanding and duplicate-story detection.
- Additional market-data sources and broader stock coverage.
- Stronger integration between AI research results and the trading interface.
- Enhanced portfolio analytics and visualizations.
- Additional automated tests and deployment workflows.

---

## 👩‍💻 Author

**Roshni Chawla**

GitHub: [RoshniChawla](https://github.com/RoshniChawla)

LinkedIn: [roshnichawla25](https://www.linkedin.com/in/roshnichawla25)

---

<div align="center">

### ⭐ If you find TradeVista interesting, consider giving the repository a star!

**Thank you for visiting TradeVista!**

</div>