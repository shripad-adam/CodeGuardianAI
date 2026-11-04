import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';

// Protected Route Guard
const ProtectedRoute = ({ children }) => {
  const { isAuthenticated, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-[#0f111a] text-cyan-400">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-cyan-500/20 border-t-cyan-400 rounded-full animate-spin"></div>
          <span className="text-sm font-medium text-slate-400">Authenticating CodeGuardian AI...</span>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return children;
};

// Placeholder view component for initial routing
const PlaceholderView = ({ title, description }) => (
  <div className="p-8 text-center text-slate-300">
    <h2 className="text-2xl font-bold text-white mb-2">{title}</h2>
    <p className="text-slate-400">{description}</p>
  </div>
);

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<PlaceholderView title="Login" description="Sign in to your developer workspace" />} />
      <Route path="/register" element={<PlaceholderView title="Register" description="Create an account to start reviewing code" />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <PlaceholderView title="Dashboard" description="Welcome to CodeGuardian AI Dashboard" />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
