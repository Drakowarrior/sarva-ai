import { lazy, Suspense } from "react";
import { createBrowserRouter, RouterProvider, Navigate, Outlet, useRouteError, Link } from "react-router-dom";
import Home from "./pages/Home/Home";
const Chat = lazy(() => import("./pages/Chat/Chat"));
import Auth from "./pages/Auth/Auth";
const OrgDashboard = lazy(() => import("./pages/OrgDashboard/OrgDashboard"));
import PendingApproval from "./pages/PendingApproval/PendingApproval";
import NotFound from "./pages/NotFound/NotFound";
import About from "./pages/SeoPages/About";
import Features from "./pages/SeoPages/Features";
import AiChatbot from "./pages/SeoPages/AiChatbot";
import EnterpriseAi from "./pages/SeoPages/EnterpriseAi";
import FileAnalysis from "./pages/SeoPages/FileAnalysis";
import Security from "./pages/SeoPages/Security";
import Technology from "./pages/SeoPages/Technology";
import Contact from "./pages/SeoPages/Contact";
import CaseStudy from "./pages/SeoPages/CaseStudy";

import BlogHub from "./pages/Blog/BlogHub";
import ArticleReactFastApi from "./pages/Blog/ArticleReactFastApi";
import ArticleFastApiGroq from "./pages/Blog/ArticleFastApiGroq";
import ArticleChatWithPdf from "./pages/Blog/ArticleChatWithPdf";
import ArticleDocumentAnalysis from "./pages/Blog/ArticleDocumentAnalysis";
import ArticleArchitectureDeployment from "./pages/Blog/ArticleArchitectureDeployment";
import ArticleJwtSecurity from "./pages/Blog/ArticleJwtSecurity";
import ArticleMongodbMemory from "./pages/Blog/ArticleMongodbMemory";

import { useAuth } from "./context/AuthContext";
import Loader from "./components/Loader/Loader";
import FeedbackModal from "./components/FeedbackModal/FeedbackModal";
import { Toaster } from "react-hot-toast";

const ProtectedRoute = ({ children }) => {
  const { isAuthenticated, checkingAuth, user } = useAuth();

  if (checkingAuth) {
    return <Loader fullScreen={true} />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/auth" replace />;
  }

  if (user && user.accountType === "organization" && user.approvalStatus !== "active") {
    return <Navigate to="/pending-approval" replace />;
  }

  return children;
};

const RootErrorBoundary = () => {
  const error = useRouteError();
  console.error("Router Boundary Caught Error:", error);

  return (
    <div style={{
      minHeight: "100vh",
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      background: "var(--bg-primary, #090d16)",
      color: "var(--text-primary, #f8fafc)",
      padding: "24px",
      textAlign: "center"
    }}>
      <h1 style={{ fontSize: "2.5rem", marginBottom: "16px" }}>Something went wrong</h1>
      <p style={{ color: "var(--text-secondary, #94a3b8)", maxWidth: "500px", marginBottom: "24px" }}>
        {error?.message || "An unexpected error occurred while loading this page."}
      </p>
      <Link
        to="/"
        style={{
          padding: "10px 24px",
          borderRadius: "9999px",
          background: "linear-gradient(135deg, #0ea5e9, #8b5cf6)",
          color: "#ffffff",
          textDecoration: "none",
          fontWeight: "600"
        }}
      >
        Return to Home
      </Link>
    </div>
  );
};

const RootLayout = () => {
  return (
    <>
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: "var(--bg-secondary)",
            color: "var(--text-primary)",
            border: "1px solid var(--border)",
            fontSize: "0.9rem"
          }
        }}
      />
      <Outlet />
      <FeedbackModal />
    </>
  );
};

const router = createBrowserRouter([
  {
    path: "/",
    element: <RootLayout />,
    errorElement: <RootErrorBoundary />,
    children: [
      {
        path: "",
        element: <Home />,
      },
      {
        path: "about",
        element: <About />,
      },
      {
        path: "features",
        element: <Features />,
      },
      {
        path: "ai-chatbot",
        element: <AiChatbot />,
      },
      {
        path: "enterprise-ai",
        element: <EnterpriseAi />,
      },
      {
        path: "file-analysis",
        element: <FileAnalysis />,
      },
      {
        path: "security",
        element: <Security />,
      },
      {
        path: "technology",
        element: <Technology />,
      },
      {
        path: "contact",
        element: <Contact />,
      },
      {
        path: "case-study",
        element: <CaseStudy />,
      },
      {
        path: "blog",
        element: <BlogHub />,
      },
      // 7 Technical Articles
      {
        path: "blog/react-fastapi-ai-chatbot",
        element: <ArticleReactFastApi />,
      },
      {
        path: "blog/fastapi-groq-chatbot",
        element: <ArticleFastApiGroq />,
      },
      {
        path: "blog/fastapi-groq-ai-chatbot",
        element: <Navigate to="/blog/fastapi-groq-chatbot" replace />,
      },
      {
        path: "blog/chat-with-pdf",
        element: <ArticleChatWithPdf />,
      },
      {
        path: "blog/ai-document-analysis",
        element: <ArticleDocumentAnalysis />,
      },
      {
        path: "blog/full-stack-ai-architecture",
        element: <ArticleArchitectureDeployment />,
      },
      {
        path: "blog/jwt-ai-chatbot",
        element: <ArticleJwtSecurity />,
      },
      {
        path: "blog/jwt-ai-chatbot-security",
        element: <Navigate to="/blog/jwt-ai-chatbot" replace />,
      },
      {
        path: "blog/chat-history-memory",
        element: <ArticleMongodbMemory />,
      },
      {
        path: "blog/mongodb-chat-memory",
        element: <Navigate to="/blog/chat-history-memory" replace />,
      },
      {
        path: "auth",
        element: <Auth />,
      },
      {
        path: "pending-approval",
        element: <PendingApproval />,
      },
      {
        path: "chat",
        element: (
          <ProtectedRoute>
            <Chat />
          </ProtectedRoute>
        ),
      },
      {
        path: "org-dashboard",
        element: (
          <ProtectedRoute>
            <OrgDashboard />
          </ProtectedRoute>
        ),
      },
      {
        path: "*",
        element: <NotFound />,
      },
    ],
  },
]);

function App() {
  return <RouterProvider router={router} />;
}

export default App;