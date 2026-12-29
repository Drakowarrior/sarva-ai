import { useState, useEffect } from "react";
import Navbar from "../../components/Navbar/Navbar";
import Sidebar from "../../components/Sidebar/Sidebar";
import ChatWindow from "../../components/ChatWindow/ChatWindow";
import ChatInput from "../../components/ChatInput/ChatInput";
import Settings from "../../components/Settings/Settings";
import ShareModal from "../../components/ShareModal/ShareModal";
import { useSession } from "../../context/SessionContext";
import useSeo from "../../hooks/useSeo";

function Chat() {
  useSeo({
    title: "SARVA AI - Chat Workspace",
    description: "Private AI Workspace and Chat Interface",
    robots: "noindex, follow"
  });

  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key.toLowerCase() === "s") {
        e.preventDefault();
        setSidebarCollapsed((prev) => !prev);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);
  const [shareOpen, setShareOpen] = useState(false);
  const [shareSessionId, setShareSessionId] = useState(null);

  const { currentSession } = useSession();

  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  const openSettings = () => {
    setSettingsOpen(true);
  };

  const closeSettings = () => {
    setSettingsOpen(false);
  };

  const handleOpenShare = (sessionId) => {
    setShareSessionId(sessionId || currentSession);
    setShareOpen(true);
  };

  const handleCloseShare = () => {
    setShareOpen(false);
    setShareSessionId(null);
  };

  return (
    <div className={`chat-layout ${sidebarCollapsed ? "sidebar-collapsed" : ""}`}>
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onOpenSettings={openSettings}
        onOpenShare={handleOpenShare}
      />

      {/* Mobile sidebar backdrop */}
      <div
        className={`sidebar-backdrop ${sidebarOpen ? "visible" : ""}`}
        onClick={() => setSidebarOpen(false)}
      />

      <main className="chat-main">
        <h1 className="sr-only">SARVA AI Chat Interface</h1>
        <Navbar
          onToggleSidebar={toggleSidebar}
          onToggleDesktopSidebar={() => setSidebarCollapsed((prev) => !prev)}
          sidebarCollapsed={sidebarCollapsed}
          onOpenSettings={openSettings}
          onOpenShare={() => handleOpenShare(currentSession)}
        />

        <ChatWindow />

        <ChatInput />
      </main>

      <Settings
        isOpen={settingsOpen}
        onClose={closeSettings}
      />

      <ShareModal
        isOpen={shareOpen}
        onClose={handleCloseShare}
        sessionId={shareSessionId}
      />
    </div>
  );
}

export default Chat;