import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import "./index.css";
import Home from "./components/Home";
import { GeneralContextProvider } from "./components/GeneralContext";

const root = ReactDOM.createRoot(document.getElementById("root"));

// const token = localStorage.getItem("token");

// if (!token) {
//   window.location.href = "http://localhost:3000/login";
// }

// STEP 1: Check if token is present in URL
const params = new URLSearchParams(window.location.search);
const urlToken = params.get("token");

// STEP 2: If token exists in URL, save it
if (urlToken) {
  localStorage.setItem("token", urlToken);

  // Remove token from URL
  window.history.replaceState({}, "", "/");
}

// STEP 3: Check localStorage
const token = localStorage.getItem("token");

// STEP 4: If still no token, go to login
if (!token) {
  //window.location.href = "http://localhost:3000/login";
  window.location.href = "https://trade-vista-jet.vercel.app/login";
}

root.render(
  <React.StrictMode>
    <BrowserRouter>
      <GeneralContextProvider>
        <Routes>
          <Route path="/*" element={<Home />} />
        </Routes>
      </GeneralContextProvider>
    </BrowserRouter>
  </React.StrictMode>
);