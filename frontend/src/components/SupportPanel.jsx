import { useEffect, useRef, useState } from 'react';
import { MessageCircle } from 'lucide-react';
import '../support.css';

const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 4 });

function mergeMessages(previous, incoming) {
  const byId = new Map(previous.map(message => [message.id, message]));
  incoming.forEach(message => byId.set(message.id, message));
  return [...byId.values()].sort((left, right) => left.id - right.id).slice(-100);
}

export default function SupportPanel({ admin = false }) {
  const clientId = sessionStorage.getItem('userId');
  const [connected, setConnected] = useState(false);
  const [conversations, setConversations] = useState({});
  const [active, setActive] = useState('');
  const [messages, setMessages] = useState({});
  const [alerts, setAlerts] = useState([]);
  const [draft, setDraft] = useState('');
  const [error, setError] = useState('');
  const socket = useRef(null);
  const bottom = useRef(null);
  const selected = admin ? active : clientId;

  useEffect(() => {
    let stopped = false;
    let retry;

    function updateMessages(id, list) {
      setMessages(previous => ({
        ...previous, [id]: mergeMessages(previous[id] ?? [], list),
      }));
    }

    function connect() {
      const token = sessionStorage.getItem('token');
      if (!token) return;

      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const connection = new WebSocket(`${protocol}//${window.location.host}/api/support/ws`);
      socket.current = connection;
      connection.onopen = () => connection.send(JSON.stringify({ type: 'authenticate', token }));
      connection.onmessage = ({ data }) => {
        if (stopped) return;
        const event = JSON.parse(data);
        switch (event.type) {
          case 'ready':
            setConnected(true);
            setError('');
            break;
          case 'conversations':
            setConversations(previous => ({
              ...Object.fromEntries(event.conversations.map(item => [item.clientId, item.username])),
              ...previous,
            }));
            break;
          case 'history':
            updateMessages(event.clientId, event.messages);
            break;
          case 'message': {
            const message = event.message;
            if (admin) {
              setConversations(previous => ({ ...previous, [message.clientId]: message.username }));
            }
            updateMessages(message.clientId, [message]);
            break;
          }
          case 'alert':
            setAlerts(previous => previous.some(alert => alert.id === event.alert.id)
              ? previous : [event.alert, ...previous].slice(0, 20));
            break;
          case 'error':
            setError(event.message);
            break;
        }
      };
      connection.onclose = ({ code }) => {
        if (stopped) return;
        setConnected(false);
        if (code === 1008) {
          setError('Sign in again to reconnect to support.');
        } else {
          retry = window.setTimeout(connect, 2000);
        }
      };
    }

    connect();
    return () => {
      stopped = true;
      window.clearTimeout(retry);
      socket.current?.close();
      socket.current = null;
    };
  }, [admin]);

  useEffect(() => {
    if (admin && selected && connected && socket.current?.readyState === WebSocket.OPEN) {
      socket.current.send(JSON.stringify({ type: 'history', clientId: selected }));
    }
  }, [admin, selected, connected]);

  const visibleMessages = messages[selected];

  useEffect(() => {
    if (bottom.current) bottom.current.scrollTop = bottom.current.scrollHeight;
  }, [visibleMessages]);

  function send(event) {
    event.preventDefault();
    if (!selected || !draft.trim() || !connected || socket.current?.readyState !== WebSocket.OPEN) return;
    socket.current.send(JSON.stringify({ type: 'message', clientId: selected, text: draft }));
    setDraft('');
    setError('');
  }

  return (
    <>
      {!admin && (
        <div className="consumption-alerts" aria-live="polite">
          {alerts.map(alert => (
            <article className="consumption-alert" key={alert.id}>
              <div>
                <strong>Hourly limit exceeded for {alert.deviceName}</strong>
                <p>{alert.hour.slice(0, 10)} at {alert.hour.slice(11, 16)} UTC.
                  {' '}{number.format(alert.kwh)} kWh used (limit {number.format(alert.limitKwh)} kWh).</p>
              </div>
              <button type="button" onClick={() => setAlerts(current => current.filter(item => item.id !== alert.id))}>
                Dismiss
              </button>
            </article>
          ))}
        </div>
      )}
      <section className="data-section support-section">
        <div className="section-header">
          <h2><MessageCircle size={19} /> {admin ? 'Support Inbox' : 'Customer Support'}</h2>
          <span role="status">{connected ? 'Connected' : 'Disconnected'}</span>
        </div>
        {admin && (
          <div className="consumption-controls">
            <label>
              Client conversation
              <select value={selected} onChange={event => {
                setActive(event.target.value);
                setDraft('');
                setError('');
              }}>
                <option value="">Select a client</option>
                {Object.entries(conversations).map(([id, username]) => (
                  <option key={id} value={id}>{username} ({id})</option>
                ))}
              </select>
            </label>
          </div>
        )}
        {selected && (
          <>
            <div className="support-messages" role="log" aria-label="Support messages" ref={bottom}>
              {visibleMessages?.map(message => (
                <p key={message.id} className="support-message">
                  <strong>{message.sender}</strong>
                  <span>{message.text}</span>
                </p>
              ))}
            </div>
            <form className="support-form" onSubmit={send}>
              <label>
                Message
                <textarea value={draft} onChange={event => setDraft(event.target.value)}
                  required maxLength={2000} rows={2} />
              </label>
              <button className="primary-btn" disabled={!connected || !draft.trim()}>Send</button>
            </form>
          </>
        )}
        {error && <p className="error support-error" role="alert">{error}</p>}
      </section>
    </>
  );
}
