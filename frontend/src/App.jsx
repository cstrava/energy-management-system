
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import Login from './pages/Login';
import Register from './pages/Register';
import { logoutUser } from './api/auth';
import AdminDashboard from './pages/AdminDashboard';
import ClientDashboard from './pages/ClientDashboard';

function Dashboard({ role }) {
  const navigate = useNavigate();

  function handleLogout() {
    logoutUser();
    navigate('/login', { replace: true });
  }

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h2>Energy Management System</h2>
        <button onClick={handleLogout}>Logout</button>
      </div>

      <div className="dashboard-content">
        <h1>{role} Dashboard</h1>
        <p>Welcome, {sessionStorage.getItem('username')}!</p>
        <p>
          {role === 'ADMIN'
            ? 'Here you will manage users and devices.'
            : 'Here you will see your assigned devices.'}
        </p>
      </div>
    </div>
  );
}

function ProtectedRoute({ role, children }) {
  const token = sessionStorage.getItem('token');
  const userRole = sessionStorage.getItem('role');

  if (!token) return <Navigate to="/login" replace />;
  if (userRole !== role) {
    return <Navigate to={userRole === 'ADMIN' ? '/admin' : '/client'} replace />;
  }

  return children;
}

function HomeRedirect() {
  const token = sessionStorage.getItem('token');
  const role = sessionStorage.getItem('role');

  if (!token) return <Navigate to="/login" replace />;

  return (
    <Navigate
      to={role === 'ADMIN' ? '/admin' : '/client'}
      replace
    />
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomeRedirect />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        <Route
          path="/admin"
          element={
            <ProtectedRoute role="ADMIN">
              <AdminDashboard />
            </ProtectedRoute>
          }
        />

        
        <Route
          path="/client"
          element={
            <ProtectedRoute role="CLIENT">
              <ClientDashboard />
            </ProtectedRoute>
          }
        />


        <Route path="*" element={<HomeRedirect />} />
      </Routes>
    </BrowserRouter>
  );
}
