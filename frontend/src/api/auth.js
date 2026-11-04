
import api from './axios';

export async function loginUser(username, password) {
  const response = await api.post('/auth/login', {
    username,
    password,
  });

  return response.data;
}

export async function registerUser(username, password, name) {
  const response = await api.post('/auth/register', {
    username,
    password,
    name,
  });

  return response.data;
}

export function saveSession(data) {
  sessionStorage.setItem('token', data.token);
  sessionStorage.setItem('userId', data.userId);
  sessionStorage.setItem('username', data.username);
  sessionStorage.setItem('role', data.role);
}

export function logoutUser() {
  sessionStorage.removeItem('token');
  sessionStorage.removeItem('userId');
  sessionStorage.removeItem('username');
  sessionStorage.removeItem('role');
}
