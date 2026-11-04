
import { useState } from 'react';
import { Pencil, X } from 'lucide-react';
import { updateUserByAdmin } from '../api/users';

export default function EditUserForm({ user, onUpdated }) {

  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const [form, setForm] = useState({
    username: user.username,
    name: user.name || ''
  });

  function handleOpen() {
    setForm({
      username: user.username,
      name: user.name || ''
    });

    setError('');
    setOpen(true);
  }

  function handleChange(e) {
    setForm(prev => ({
      ...prev,
      [e.target.name]: e.target.value
    }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await updateUserByAdmin(user.id, {
        username: form.username.trim(),
        name: form.name.trim()
      });

      setOpen(false);
      await onUpdated();

    } catch (err) {
      setError(
        err.response?.status === 409
          ? 'Username already exists.'
          : 'Could not update user.'
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <button
        type="button"
        className="action-btn edit-btn"
        onClick={handleOpen}
      >
        <Pencil size={15} />
        Edit
      </button>

      {open && (
        <div className="modal-overlay">
          <div className="modal-card">

            <div className="modal-header">
              <h2>Edit User</h2>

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

              <label htmlFor={`edit-username-${user.id}`}>
                Username
              </label>

              <input
                id={`edit-username-${user.id}`}
                name="username"
                value={form.username}
                onChange={handleChange}
                minLength={3}
                maxLength={50}
                required
              />

              <label htmlFor={`edit-name-${user.id}`}>
                Full Name
              </label>

              <input
                id={`edit-name-${user.id}`}
                name="name"
                value={form.name}
                onChange={handleChange}
                required
              />

              <p className="subtitle">
                Password and role will remain unchanged.
              </p>

              {error && (
                <p className="error" role="alert">
                  {error}
                </p>
              )}

              <button
                type="submit"
                className="primary-btn"
                disabled={loading}
              >
                {loading ? 'Saving...' : 'Save Changes'}
              </button>

            </form>
          </div>
        </div>
      )}
    </>
  );
}
