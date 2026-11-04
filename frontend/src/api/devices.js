
import api from './axios';

export async function getDevices() {
  const response = await api.get('/devices');
  return response.data;
}

export async function createDevice(data) {
  const response = await api.post('/devices', data);
  return response.data;
}

export async function updateDevice(id, data) {
  const response = await api.put(`/devices/${id}`, data);
  return response.data;
}

export async function deleteDevice(id) {
  await api.delete(`/devices/${id}`);
}
