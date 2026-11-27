
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import {
  Users,
  Cpu,
  Zap,
  LogOut,
  RefreshCw,
  Trash2
} from 'lucide-react';

import { getDevices, deleteDevice } from '../api/devices';
import { logoutUser } from '../api/auth';
import SupportPanel from '../components/SupportPanel';

import DeviceForm from '../components/DeviceForm';
import UserForm from '../components/UserForm';
import EditUserForm from '../components/EditUserForm';
import { getUsers, deleteUserByAdmin } from '../api/users';

export default function AdminDashboard() {

  const navigate = useNavigate();

  const [users, setUsers] = useState([]);
  const [devices, setDevices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [deletingId, setDeletingId] = useState(null);
  const [deletingUserId, setDeletingUserId] = useState(null);

  async function loadData() {
    setLoading(true);
    setError('');

    try {
      const [usersData, devicesData] = await Promise.all([
        getUsers(),
        getDevices()
      ]);

      setUsers(usersData);
      setDevices(devicesData);

    } catch (err) {
      console.error('Failed to load dashboard:', err);

      setError(
        'Could not load data from backend. ' +
        'Check your connection and permissions.'
      );

    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  function handleLogout() {
    logoutUser();
    navigate('/login', { replace: true });
  }

  async function handleDeleteDevice(device) {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${device.name}"?`
    );

    if (!confirmed) return;

    setDeletingId(device.id);
    setError('');

    try {
      await deleteDevice(device.id);
      await loadData();

    } catch (err) {
      console.error('Failed to delete device:', err);
      setError('Could not delete device. Please try again.');

    } finally {
      setDeletingId(null);
    }
  }

  function getOwnerName(userId) {
    if (!userId) {
      return 'Unassigned';
    }

    const owner = users.find(user => user.id === userId);

    return owner ? owner.username : 'Unknown user';
  }

  
  async function handleDeleteUser(user) {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${user.username}"?\n\n` +
      'Their account will be deleted and their devices will become unassigned.'
    );

    if (!confirmed) return;

    setDeletingUserId(user.id);
    setError('');

    try {
      await deleteUserByAdmin(user.id);
      await loadData();
    } catch (err) {
      console.error('Failed to delete user:', err);

      setError(
        'Could not complete user deletion. ' +
        'Please retry or check the backend status.'
      );
    } finally {
      setDeletingUserId(null);
    }
  }

  return (
    <div className="dashboard">

      <header className="dashboard-header">
        <div className="header-brand">
          <Zap size={25} color="#2563eb" />
          <h2>Energy Management</h2>
        </div>

        <div className="header-actions">
          <span className="role-badge">ADMIN</span>

          <button
            type="button"
            onClick={handleLogout}
          >
            <LogOut size={16} />
            Logout
          </button>
        </div>
      </header>

      <main className="admin-main">

        <div className="page-title">
          <div>
            <h1>Admin Dashboard</h1>
            <p>Manage users and energy devices</p>
          </div>

          <button
            type="button"
            className="refresh-btn"
            onClick={loadData}
            disabled={loading}
          >
            <RefreshCw size={17} />
            Refresh
          </button>
        </div>

        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}

        <div className="stats-grid">

          <div className="stat-card">
            <div className="stat-icon">
              <Users size={23} />
            </div>

            <div>
              <p>Total Users</p>
              <h2>{users.length}</h2>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon">
              <Cpu size={23} />
            </div>

            <div>
              <p>Total Devices</p>
              <h2>{devices.length}</h2>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon">
              <Zap size={23} />
            </div>

            <div>
              <p>Assigned Devices</p>
              <h2>
                {devices.filter(device => device.userId != null).length}
              </h2>
            </div>
          </div>

        </div>

        {loading ? (
          <p className="loading-text">
            Loading dashboard...
          </p>
        ) : (
          <>

            <section className="data-section">

              <div className="section-header">
                <div>
                  <h2>Users</h2>
                  <span>{users.length} users</span>
                </div>

                <UserForm onCreated={loadData} />
              </div>

              <div className="table-wrapper">
                <table>
                  <thead>
                    <tr>
                      <th>Username</th>
                      <th>Name</th>
                      <th>Role</th>
                      <th>User ID</th>
                      <th>Actions</th>
                    </tr>
                  </thead>

                  <tbody>
                    {users.map(user => (
                      <tr key={user.id}>

                        <td>
                          <strong>{user.username}</strong>
                        </td>

                        <td>{user.name}</td>

                        <td>
                          <span className="table-badge">
                            {user.role}
                          </span>
                        </td>

                        <td className="uuid-cell">
                          {user.id}
                        </td>

                        <td>
                          <div className="table-actions">
                            {user.role === 'CLIENT' ? (
                              <>
                                <EditUserForm
                                  user={user}
                                  onUpdated={loadData}
                                />

                                <button
                                  type="button"
                                  className="action-btn delete-btn"
                                  onClick={() => handleDeleteUser(user)}
                                  disabled={deletingUserId === user.id}
                                >
                                  <Trash2 size={15} />
                                  {deletingUserId === user.id ? 'Deleting...' : 'Delete'}
                                </button>
                              </>
                            ) : (
                              <span className="protected-label">Protected</span>
                            )}
                          </div>
                        </td>

                      </tr>
                    ))}

                    {users.length === 0 && (
                      <tr>
                        <td colSpan={5}>
                          No users found.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>

            </section>

            <section className="data-section">

              <div className="section-header">
                <div>
                  <h2>Devices</h2>
                  <span>{devices.length} devices</span>
                </div>

                <DeviceForm
                  users={users}
                  onCreated={loadData}
                />
              </div>

              <div className="table-wrapper">
                <table>
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Description</th>
                      <th>Hourly Limit (kWh)</th>
                      <th>Owner</th>
                      <th>Actions</th>
                    </tr>
                  </thead>

                  <tbody>
                    {devices.map(device => (
                      <tr key={device.id}>

                        <td>
                          <strong>{device.name}</strong>
                        </td>

                        <td>
                          {device.description || '-'}
                        </td>

                        <td>
                          {device.maximumConsumption}
                        </td>

                        <td>
                          {getOwnerName(device.userId)}
                        </td>

                        <td>
                          <div className="table-actions">

                            <DeviceForm
                              users={users}
                              device={device}
                              onCreated={loadData}
                            />

                            <button
                              type="button"
                              className="action-btn delete-btn"
                              onClick={() => handleDeleteDevice(device)}
                              disabled={deletingId === device.id}
                            >
                              <Trash2 size={15} />

                              {deletingId === device.id
                                ? 'Deleting...'
                                : 'Delete'}
                            </button>

                          </div>
                        </td>

                      </tr>
                    ))}

                    {devices.length === 0 && (
                      <tr>
                        <td colSpan={5}>
                          No devices found.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>

            </section>

          </>
        )}

        <SupportPanel admin />
      </main>
    </div>
  );
}
