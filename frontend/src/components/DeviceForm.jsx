
import { useEffect, useState } from 'react';
import { Plus, Pencil, X } from 'lucide-react';
import { createDevice, updateDevice } from '../api/devices';

const emptyForm = {
  name: '',
  description: '',
  maximumConsumption: '',
  userId: '',
};

export default function DeviceForm({ users, device = null, onCreated }) {
  const isEditing = device !== null;

  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [form, setForm] = useState(emptyForm);

  useEffect(() => {
    if (open) {
      setForm(device ? {
        name: device.name ?? '',
        description: device.description ?? '',
        maximumConsumption: device.maximumConsumption ?? '',
        userId: device.userId ?? '',
      } : { ...emptyForm });

      setError('');
    }
  }, [open, device]);

  function handleChange(e) {
    setForm(prev => ({
      ...prev,
      [e.target.name]: e.target.value,
    }));
  }

  async function handleSubmit(e) {
    e.preventDefault();

    const consumption = Number(form.maximumConsumption);

    if (!Number.isFinite(consumption) || consumption <= 0) {
      setError('Maximum consumption must be greater than 0.');
      return;
    }

    setError('');
    setLoading(true);

    const payload = {
      name: form.name.trim(),
      description: form.description.trim(),
      maximumConsumption: consumption,
      userId: form.userId || null,
    };

    try {
      if (isEditing) {
        await updateDevice(device.id, payload);
      } else {
        await createDevice(payload);
      }

      setOpen(false);
      await onCreated();
    } catch (err) {
      setError(
        err.response?.data?.message ||
        `Could not ${isEditing ? 'update' : 'create'} device.`
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <button
        type="button"
        className={isEditing ? 'action-btn edit-btn' : 'primary-btn add-device-btn'}
        onClick={() => setOpen(true)}
      >
        {isEditing ? <Pencil size={15} /> : <Plus size={17} />}
        {isEditing ? 'Edit' : 'Add Device'}
      </button>

      {open && (
        <div className="modal-overlay">
          <div className="modal-card">
            <div className="modal-header">
              <h2>{isEditing ? 'Edit Device' : 'Add New Device'}</h2>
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
              <label htmlFor="device-name">Device Name</label>
              <input
                id="device-name"
                name="name"
                value={form.name}
                onChange={handleChange}
                required
              />

              <label htmlFor="device-description">Description</label>
              <input
                id="device-description"
                name="description"
                value={form.description}
                onChange={handleChange}
              />

              <label htmlFor="device-consumption">Maximum Consumption</label>
              <input
                id="device-consumption"
                type="number"
                name="maximumConsumption"
                value={form.maximumConsumption}
                onChange={handleChange}
                min="0.01"
                step="any"
                required
              />

              <label htmlFor="device-owner">Assign to User</label>
              <select
                id="device-owner"
                name="userId"
                value={form.userId}
                onChange={handleChange}
              >
                <option value="">Unassigned</option>
                {users.map(user => (
                  <option key={user.id} value={user.id}>
                    {user.username} ({user.name})
                  </option>
                ))}
              </select>

              {error && <p className="error">{error}</p>}

              <button
                className="primary-btn"
                type="submit"
                disabled={loading}
              >
                {loading
                  ? 'Saving...'
                  : isEditing ? 'Save Changes' : 'Create Device'}
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
