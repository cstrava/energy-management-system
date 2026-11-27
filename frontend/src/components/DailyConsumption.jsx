import { useEffect, useState } from 'react';
import api from '../api/axios';

const formatKwh = new Intl.NumberFormat(undefined, { maximumFractionDigits: 4 });

export default function DailyConsumption({ devices, refreshKey }) {
  const [selected, setSelected] = useState('');
  const [day, setDay] = useState(() => new Date().toISOString().slice(0, 10));
  const [result, setResult] = useState(null);
  const deviceId = devices.find(device => device.id === selected)?.id ?? devices[0]?.id;

  useEffect(() => {
    if (!deviceId || !day) return;

    const controller = new AbortController();
    api.get(`/monitoring/devices/${deviceId}/daily`, {
      params: { day }, signal: controller.signal,
    }).then(({ data }) => {
      setResult({ deviceId, day, refreshKey, hours: data.hours });
    }).catch(error => {
      if (!controller.signal.aborted) {
        setResult({ deviceId, day, refreshKey, error: error.response?.status });
      }
    });

    return () => controller.abort();
  }, [deviceId, day, refreshKey]);

  if (!deviceId) return null;

  const current = result?.deviceId === deviceId && result?.day === day
    && result?.refreshKey === refreshKey ? result : null;
  const hours = current?.hours;
  const max = hours ? Math.max(0.1, ...hours.map(hour => hour.kwh)) : 1;

  return (
    <section className="data-section consumption-section">
      <div className="section-header">
        <h2>Daily Energy Consumption</h2>
        <span>kWh per hour (UTC)</span>
      </div>
      <div className="consumption-controls">
        <label>
          Device
          <select value={deviceId} onChange={event => setSelected(event.target.value)}>
            {devices.map(device => <option value={device.id} key={device.id}>{device.name}</option>)}
          </select>
        </label>
        <label>
          Day (UTC)
          <input type="date" value={day} onChange={event => setDay(event.target.value)} />
        </label>
      </div>
      {!day && <p className="loading-text">Select a day to view consumption.</p>}
      {day && !current && <p className="loading-text" role="status">Loading consumption...</p>}
      {day && current && !hours && <p className="error" role="alert">
        {current.error === 403 || current.error === 404 ? 'You no longer have access to this device.' : 'Could not load consumption. Refresh to try again.'}
      </p>}
      {hours && (
        <figure className="consumption-chart" aria-label="Hourly energy consumption in kWh">
          <div className="consumption-axis" aria-hidden="true">
            <span>{formatKwh.format(max)}</span>
            <span>{formatKwh.format(max / 2)}</span>
            <span>0</span>
          </div>
          <div className="consumption-bars">
            {hours.map(({ start, kwh }) => {
              const hour = start.slice(11, 13);
              const label = `${hour}:00 UTC, ${formatKwh.format(kwh)} kWh`;
              return (
                <div className="consumption-column" key={start}>
                  <div className="consumption-track">
                    <div className="consumption-bar" role="img" aria-label={label}
                      title={label} style={{ height: `${100 * kwh / max}%` }} />
                  </div>
                  <span aria-hidden="true">{hour}</span>
                </div>
              );
            })}
          </div>
        </figure>
      )}
    </section>
  );
}
