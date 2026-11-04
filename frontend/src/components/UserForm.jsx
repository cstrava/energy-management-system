
import { useState } from 'react';
import { Plus, X } from 'lucide-react';
import { createUserByAdmin } from '../api/users';

export default function UserForm({ onCreated }) {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const [form, setForm] = useState({
    name: '',
    username: '',
    password: '',
  });

  function handleChange(e) {
    setForm(prev => ({
      ...prev,
      [e.target.name]: e.target.value,
    }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await createUserByAdmin({
        name: form.name.trim(),
        username: form.username.trim(),
        password: form.password,
      });

      setForm({
        name: '',
        username: '',
        password: '',
      });

      setOpen(false);
      await onCreated();
    } catch (err) {
      setError(
        err.response?.status === 409
          ? 'Username already exists.'
          : 'Could not create user.'
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <button
        type="button"
        className="primary-btn add-device-btn"
        onClick={() => setOpen(true)}
      >
        <Plus size={17} />
        Add User
      </button>

      {open && (
        <div className="modal-overlay">
          <div className="modal-card">
            <div className="modal-header">
              <h2>Add New User</h2>
              <button
                type="button"
                className="icon-btn"
                onClick={() => setOpen(false)}
                disabled={loading}
                aria-label="Close"
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSubmit}>
              <label htmlFor="new-user-name">Full Name</label>
              <input
                id="new-user-name"
                name="name"
                value={form.name}
                onChange={handleChange}
                required
              />

              <label htmlFor="new-user-username">Username</label>
              <input
                id="new-user-username"
                name="username"
                value={form.username}
                onChange={handleChange}
                minLength={3}
                maxLength={50}
                required
              />

              <label htmlFor="new-user-password">
                Initial Password
              </label>
              <input
                id="new-user-password"
                name="password"
                type="password"
                value={form.password}
                onChange={handleChange}
                minLength={8}
                maxLength={100}
                required
              />

              <p className="subtitle">
                New users are created with the CLIENT role.
              </p>

              {error && <p className="error">{error}</p>}

              <button
                className="primary-btn"
                type="submit"
                disabled={loading}
              >
                {loading ? 'Creating...' : 'Create User'}
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
