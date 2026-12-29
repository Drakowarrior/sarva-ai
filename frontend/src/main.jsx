import React from "react";
import ReactDOM from "react-dom/client";

import App from "./App.jsx";
import "./index.css";

import { ThemeProvider } from "./context/ThemeContext.jsx";
import { AuthProvider } from "./context/AuthContext.jsx";
import { SessionProvider } from "./context/SessionContext.jsx";
import { ChatProvider } from "./context/ChatContext";

if (window.location.search.includes("mock_confirm")) {
  window.confirm = () => true;
}

// Auto-recover if a lazy-loaded chunk hash changed after a new deployment
window.addEventListener("vite:preloadError", () => {
  window.location.reload();
});

// Poll /version.json to auto-refresh when a new deployment is live
let currentAppVersion = null;
const checkForAppUpdate = async () => {
  try {
    const res = await fetch(`/version.json?t=${Date.now()}`, { cache: "no-store" });
    if (!res.ok) return;
    const data = await res.json();
    if (!data?.version) return;
    if (currentAppVersion === null) {
      currentAppVersion = data.version;
    } else if (currentAppVersion !== data.version) {
      window.location.reload();
    }
  } catch {
    // ignore network errors
  }
};

checkForAppUpdate();
setInterval(checkForAppUpdate, 60000);
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible") {
    checkForAppUpdate();
  }
});

ReactDOM.createRoot(
  document.getElementById("root")
).render(
  <React.StrictMode>
    <ThemeProvider>
      <AuthProvider>
        <SessionProvider>
          <ChatProvider>
            <App />
          </ChatProvider>
        </SessionProvider>
      </AuthProvider>
    </ThemeProvider>
  </React.StrictMode>
);
