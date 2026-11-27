
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Zap,
  Cpu,
  Activity,
  LogOut,
  RefreshCw
} from 'lucide-react';

import DailyConsumption from '../components/DailyConsumption';
import { getDevices } from '../api/devices';
import { logoutUser } from '../api/auth';
import SupportPanel from '../components/SupportPanel';

export default function ClientDashboard() {
  const navigate = useNavigate();

  const [devices, setDevices] = useState([]);
  const [refreshKey, setRefreshKey] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const username = sessionStorage.getItem('username');

  async function loadDevices() {
    setLoading(true);
    setError('');

    try {
      const data = await getDevices();
      setDevices(data);
      setRefreshKey(key => key + 1);
    } catch (err) {
      console.error('Failed to load devices:', err);
      setError('Could not load your devices.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDevices();
  }, []);

  function handleLogout() {
    logoutUser();
    navigate('/login', { replace: true });
  }

  const assignedCount = devices.length;

  const totalConsumption = devices.reduce(
    (sum, device) => sum + Number(device.maximumConsumption || 0),
    0
  );

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <div className="header-brand">
          <Zap size={25} color="#2563eb" />
          <h2>Energy Management</h2>
        </div>

        <div className="header-actions">
          <span className="role-badge">CLIENT</span>
          <button type="button" onClick={handleLogout}>
            <LogOut size={16} />
            Logout
          </button>
        </div>
      </header>

      <main className="admin-main">
        <div className="page-title">
          <div>
            <h1>My Dashboard</h1>
            <p>Welcome back, {username}!</p>
          </div>

          <button
            type="button"
            className="refresh-btn"
            onClick={loadDevices}
            disabled={loading}
          >
            <RefreshCw size={17} />
            Refresh
          </button>
        </div>

        {error && <p className="error">{error}</p>}

        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon">
              <Cpu size={23} />
            </div>
            <div>
              <p>My Devices</p>
              <h2>{assignedCount}</h2>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon">
              <Zap size={23} />
            </div>
            <div>
              <p>Combined Hourly Limit (kWh)</p>
              <h2>{totalConsumption.toLocaleString()}</h2>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon">
              <Activity size={23} />
            </div>
            <div>
              <p>Account Role</p>
              <h2 style={{ fontSize: '22px' }}>CLIENT</h2>
            </div>
          </div>
        </div>

        {loading ? (
          <p className="loading-text">Loading your devices...</p>
        ) : (
          <section className="data-section">
            <div className="section-header">
              <h2>My Assigned Devices</h2>
              <span>{devices.length} devices</span>
            </div>

            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>Device Name</th>
                    <th>Description</th>
                    <th>Hourly Limit (kWh)</th>
                  </tr>
                </thead>

                <tbody>
                  {devices.map(device => (
                    <tr key={device.id}>
                      <td><strong>{device.name}</strong></td>
                      <td>{device.description || '-'}</td>
                      <td>{device.maximumConsumption}</td>
                    </tr>
                  ))}

                  {devices.length === 0 && (
                    <tr>
                      <td colSpan={3}>
                        No devices assigned to your account yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        )}
        <DailyConsumption devices={devices} refreshKey={refreshKey} />
        <SupportPanel />
      </main>
    </div>
  );
}
