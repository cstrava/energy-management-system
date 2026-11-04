
import api from './axios';

export async function getUsers() {
  const response = await api.get('/users');
  return response.data;
}

export async function createUser(data) {
  const response = await api.post('/users', data);
  return response.data;
}

export async function updateUser(id, data) {
  const response = await api.put(`/users/${id}`, data);
  return response.data;
}

export async function deleteUser(id) {
  await api.delete(`/users/${id}`);
}

export async function createUserByAdmin(data) {
  const response = await api.post('/auth/admin/users', data);
  return response.data;
}

export async function updateUserByAdmin(id, data) {
  const response = await api.put(`/auth/admin/users/${id}`, data);
  return response.data;
}

export async function deleteUserByAdmin(id) {
  await api.delete(`/auth/admin/users/${id}`);
}