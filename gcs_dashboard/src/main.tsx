import React from "react";
import ReactDOM from "react-dom/client";

import App from "./App";

import "@gideon-jacob/react-drone-hud/style.css";
import "./index.css";

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker
      .register("/map-service-worker.js")
      .then(() => {
        console.log("Map cache enabled");
      })
      .catch((error) => {
        console.error("Service worker failed:", error);
      });
  });
}

ReactDOM.createRoot(
  document.getElementById("root")!
).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);