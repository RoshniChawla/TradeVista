<div align="center">

# 📈 TradeVista

### A Full Stack MERN Stock Trading Platform Inspired by Zerodha

[![React](https://img.shields.io/badge/React-19-blue?logo=react)](https://react.dev/)
[![Node.js](https://img.shields.io/badge/Node.js-Express-green?logo=node.js)](https://nodejs.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-brightgreen?logo=mongodb)](https://mongodb.com/)
[![JWT](https://img.shields.io/badge/Auth-JWT-orange)]()
[![Vercel](https://img.shields.io/badge/Frontend-Vercel-black?logo=vercel)](https://vercel.com/)
[![Render](https://img.shields.io/badge/Backend-Render-46E3B7?logo=render)](https://render.com/)

A modern cloud-hosted stock trading platform built using the **MERN Stack**, featuring secure authentication, portfolio management, real-time dashboard interactions, and cloud deployment.

</div>

---

# 🚀 Live Demo

### 🌐 Landing Website

**https://trade-vista-jet.vercel.app**

### 📊 Trading Dashboard

**https://trade-vista-1qv9.vercel.app**

### ⚙ Backend API

**https://tradevista-backend-mdw0.onrender.com**

---

# 📖 Overview

TradeVista is a full-stack stock trading platform inspired by modern brokerage applications like **Zerodha**.

The application provides users with a seamless experience to:

- Create an account
- Securely log in using JWT Authentication
- View their investment portfolio
- Monitor holdings and positions
- Place buy orders
- Manage investments through an interactive dashboard

The project demonstrates end-to-end full-stack development, secure authentication, RESTful API design, cloud deployment, and database integration.

---

# ✨ Features

## 🔐 Authentication

- User Registration
- Secure Login
- JWT Authentication
- Protected API Routes
- Persistent User Sessions

---

## 📊 Portfolio Dashboard

- Portfolio Overview
- Holdings Management
- Positions
- Orders
- Interactive Watchlist
- Portfolio Charts

---

## 💹 Trading

- Buy Stocks
- Store Orders in MongoDB
- Persistent Holdings
- Secure Transaction APIs

---

## ☁ Cloud Deployment

- Frontend hosted on **Vercel**
- Dashboard hosted on **Vercel**
- Backend hosted on **Render**
- Database hosted on **MongoDB Atlas**

---

# 🏗 System Architecture

```text
                   React Landing Page
              (Frontend - Vercel)
                        │
                        │
                REST API Requests
                        │
                        ▼
             Express + Node.js Backend
                  (Render Cloud)
                        │
                        │
             JWT Authentication
                        │
                        ▼
                 MongoDB Atlas
                        │
                        ▼
              React Trading Dashboard
                 (Vercel Deployment)
```

---

# 🛠 Tech Stack

## Frontend

- React.js
- React Router
- Axios
- Bootstrap
- CSS

---

## Dashboard

- React.js
- Material UI
- Chart.js
- Axios

---

## Backend

- Node.js
- Express.js
- JWT Authentication
- bcrypt
- Mongoose

---

## Database

- MongoDB Atlas

---

## Deployment

- Vercel
- Render
- MongoDB Atlas

---

# 📂 Project Structure

```text
TradeVista
│
├── frontend
│   ├── Landing Page
│   ├── Login
│   ├── Signup
│   └── React Components
│
├── dashboard
│   ├── Holdings
│   ├── Orders
│   ├── Positions
│   ├── Watchlist
│   ├── Charts
│   └── Trading Components
│
├── backend
│   ├── Models
│   ├── Routes
│   ├── Middleware
│   ├── Authentication
│   └── REST APIs
│
└── README.md
```

---

# 🔐 Authentication Flow

```text
User Login
      │
      ▼
Backend verifies credentials
      │
      ▼
JWT Token Generated
      │
      ▼
Frontend stores JWT
      │
      ▼
Dashboard receives JWT
      │
      ▼
Protected APIs accessed securely
```

---

# 📡 API Endpoints

## Authentication

| Method | Endpoint |
|---------|----------|
| POST | `/register` |
| POST | `/login` |

---

## Portfolio

| Method | Endpoint |
|---------|----------|
| GET | `/allHoldings` |
| GET | `/allOrders` |
| GET | `/allPositions` |

---

## Trading

| Method | Endpoint |
|---------|----------|
| POST | `/newOrder` |

---

# 🚀 Getting Started

## Clone Repository

```bash
git clone https://github.com/RoshniChawla/TradeVista.git
```

---

## Install Dependencies

### Backend

```bash
cd backend
npm install
```

### Frontend

```bash
cd frontend
npm install
```

### Dashboard

```bash
cd dashboard
npm install
```

---

## Run Locally

### Backend

```bash
npm start
```

### Frontend

```bash
npm start
```

### Dashboard

```bash
npm start
```

---

# 🔑 Environment Variables

### Backend

```env
PORT=3002

MONGO_URL=YOUR_MONGODB_CONNECTION_STRING

JWT_SECRET=YOUR_SECRET_KEY
```

### Frontend

```env
REACT_APP_API_URL=https://tradevista-backend-mdw0.onrender.com
```

### Dashboard

```env
REACT_APP_API_URL=https://tradevista-backend-mdw0.onrender.com
```

---

# 📌 Key Highlights

- Full Stack MERN Application
- JWT Authentication
- RESTful APIs
- MongoDB Atlas Integration
- Secure User Authentication
- Portfolio Management
- Buy Order Workflow
- Interactive Dashboard
- Cloud Deployment
- Responsive User Interface

---

# 🚀 Future Enhancements (TradeVista 2.0)

- Sell Stocks
- Live Stock Market API Integration
- Real-Time Stock Prices
- Candlestick Charts
- User-specific Portfolio Analytics
- Watchlist Persistence
- Portfolio Performance Metrics
- Price Alerts & Notifications
- Responsive Mobile UI
- Docker Deployment
- CI/CD with GitHub Actions
- Unit & Integration Testing

---

# 👩‍💻 Author

## Roshni Chawla

GitHub: **https://github.com/RoshniChawla**

---

<div align="center">

### ⭐ If you found this project interesting, consider giving it a Star!

**Thank you for visiting TradeVista!**

</div>