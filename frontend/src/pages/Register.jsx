
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Zap, UserPlus } from 'lucide-react';
import { registerUser } from '../api/auth';

export default function Register() {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: '',
    username: '',
    password: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  function handleChange(e) {
    setForm({
      ...form,
      [e.target.name]: e.target.value,
    });
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await registerUser(
        form.username,
        form.password,
        form.name
      );

      navigate('/login', {
        replace: true,
        state: { registered: true },
      });
    } catch (err) {
      if (err.response?.status === 409) {
        setError('Username already exists.');
      } else {
        setError('Registration failed. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="brand-icon"><Zap size={28} /></div>
        <h1>Create account</h1>
        <p className="subtitle">Join Energy Management System</p>

        <form onSubmit={handleSubmit}>
          <label htmlFor="name">Full name</label>
          <input
            id="name"
            name="name"
            value={form.name}
            onChange={handleChange}
            placeholder="Your full name"
            required
          />

          <label htmlFor="username">Username</label>
          <input
            id="username"
            name="username"
            minLength={3}
            maxLength={50}
            value={form.username}
            onChange={handleChange}
            placeholder="Choose a username"
            required
          />

          <label htmlFor="password">Password</label>
          <input
            id="password"
            name="password"
            type="password"
            minLength={8}
            maxLength={100}
            value={form.password}
            onChange={handleChange}
            placeholder="Minimum 8 characters"
            required
          />

          {error && <p className="error">{error}</p>}

          <button className="primary-btn" disabled={loading}>
            <UserPlus size={18} />
            {loading ? 'Creating account...' : 'Create account'}
          </button>
        </form>

        <p className="auth-footer">
          Already have an account? <Link to="/login">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
