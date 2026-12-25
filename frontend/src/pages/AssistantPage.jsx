import React, { useEffect, useState } from 'react';
import { api } from '../services/api.js';
import { PlusIcon, RefreshIcon, SendIcon, SparklesIcon } from '../components/Icons.jsx';

const STARTER_PROMPTS = [
  'What should I complete today?',
  'Which tasks are most important?',
  'What tasks are overdue?',
  'How am I progressing toward my goals?',
  'How can I improve my productivity?',
];

export function AssistantPage() {
  const [message, setMessage] = useState('');
  const [rows, setRows] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [conversations, setConversations] = useState([]);
  const [aiStatus, setAiStatus] = useState(null);
  const [loading, setLoading] = useState(false);

  async function checkStatusAndConvs() {
    try {
      const [status, convs] = await Promise.all([api.aiStatus(), api.conversations()]);
      setAiStatus(status);
      setConversations(Array.isArray(convs) ? convs : []);
    } catch {
      setAiStatus({ is_available: false, model_available: false, message: 'Could not reach AI status endpoint.' });
    }
  }

  useEffect(() => {
    checkStatusAndConvs();
  }, []);

  async function loadConversation(id) {
    setLoading(true);
    try {
      const detail = await api.conversation(id);
      setSessionId(id);
      setRows(
        (detail.messages || []).map((m) => ({
          role: m.role,
          content: m.content,
          meta: m.context_summary || m.model_used || '',
        })),
      );
    } catch (err) {
      setRows([{ role: 'assistant', content: err.message, isError: true }]);
    } finally {
      setLoading(false);
    }
  }

  function startNewChat() {
    setSessionId(null);
    setRows([]);
    setMessage('');
  }

  async function sendPrompt(text) {
    const clean = text.trim();
    if (!clean || loading) return;
    setRows((r) => [...r, { role: 'user', content: clean }]);
    setMessage('');
    setLoading(true);
    try {
      const result = await api.chat({ message: clean, session_id: sessionId || undefined });
      setSessionId(result.session_id);
      setRows((r) => [
        ...r,
        {
          role: 'assistant',
          content: result.assistant_message,
          meta: `${result.model_used || 'llama3.2:3b'} - ${result.context_summary || 'Grounded context'}`,
        },
      ]);
      const convs = await api.conversations();
      setConversations(Array.isArray(convs) ? convs : []);
    } catch (err) {
      setRows((r) => [...r, { role: 'assistant', content: err.message, isError: true }]);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    sendPrompt(message);
  }

  const online = Boolean(aiStatus?.model_available);

  return (
    <div className="chat-layout">
      <aside className="card chat-sidebar">
        <button type="button" className="btn btn-primary btn-block" onClick={startNewChat}>
          <PlusIcon size={15} />
          <span>New conversation</span>
        </button>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span className="eyebrow">Recent chats</span>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={checkStatusAndConvs}
            aria-label="Refresh AI status"
          >
            <RefreshIcon size={13} />
          </button>
        </div>

        <div className="conv-list">
          {conversations.length ? (
            conversations.map((c) => (
              <button
                key={c.id}
                type="button"
                className={`conv-item${sessionId === c.id ? ' active' : ''}`}
                onClick={() => loadConversation(c.id)}
              >
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {c.title || `Chat #${c.id}`}
                </span>
              </button>
            ))
          ) : (
            <small style={{ color: 'var(--text-muted)', padding: '8px 4px', fontSize: 12 }}>
              No saved chats yet.
            </small>
          )}
        </div>
      </aside>

      <section className="card chat-panel">
        <div className="chat-header">
          <div>
            <h3 className="card__title">AI Personal Assistant</h3>
            <p className="card__subtitle">
              {aiStatus?.message || 'Checking local Ollama connection...'}
            </p>
          </div>
          <span className={`badge badge--${online ? 'success' : 'warning'}`}>
            <span className="status-dot" />
            {online ? aiStatus?.configured_model || 'Ready' : 'Ollama Offline'}
          </span>
        </div>

        <div className="chat-messages">
          {rows.length === 0 ? (
            <div className="chat-welcome">
              <div className="chat-welcome__icon">
                <SparklesIcon size={24} />
              </div>
              <h3 style={{ margin: '4px 0 0', fontFamily: 'var(--font-display)', fontSize: 19 }}>
                Think it through.
              </h3>
              <p style={{ margin: 0, maxWidth: 420, color: 'var(--text-muted)', fontSize: 13.5 }}>
                Ask about your tasks, deadlines, or goals. Responses are grounded in your saved LifeOS data.
              </p>
              <div className="starter-chips">
                {STARTER_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    className="chip"
                    onClick={() => sendPrompt(prompt)}
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            rows.map((m, idx) => (
              <div className={`bubble-wrap bubble-wrap--${m.role}`} key={idx}>
                <div className={`bubble bubble--${m.isError ? 'error' : m.role}`}>{m.content}</div>
                {m.meta && <span className="bubble-meta">{m.meta}</span>}
              </div>
            ))
          )}
          {loading && (
            <div className="bubble-wrap bubble-wrap--assistant">
              <div className="bubble bubble--assistant">Thinking...</div>
            </div>
          )}
        </div>

        <form className="chat-input-bar" onSubmit={handleSubmit}>
          <input
            aria-label="Message"
            placeholder="Ask LifeOS anything..."
            value={message}
            onChange={(e) => setMessage(e.target.value)}
          />
          <button type="submit" className="btn btn-primary" disabled={loading || !message.trim()}>
            <SendIcon size={15} />
            <span>Send</span>
          </button>
        </form>
        <small className="chat-footnote">
          AI replies are suggestions only and never modify your saved tasks or goals automatically.
        </small>
      </section>
    </div>
  );
}
