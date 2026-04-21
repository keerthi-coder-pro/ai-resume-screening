import { useCallback, useEffect, useRef, useState } from 'react'
import { MessageCircle, Send, X, Loader2, Sparkles } from 'lucide-react'
import { sendHrChat } from '../lib/api'

export default function HRChatAssistant() {
  const [open, setOpen] = useState(false)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [messages, setMessages] = useState([])
  const listRef = useRef(null)

  useEffect(() => {
    if (!open) return
    const el = listRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [messages, open, loading])

  const onSend = useCallback(async () => {
    const text = input.trim()
    if (!text || loading) return
    setError('')
    setInput('')
    const nextUser = { role: 'user', content: text }
    setMessages((m) => [...m, nextUser])
    setLoading(true)
    try {
      const prior = messages.filter((x) => x.role === 'user' || x.role === 'assistant').slice(-20)
      const res = await sendHrChat({
        message: text,
        history: prior.map((x) => ({ role: x.role, content: x.content })),
      })
      setMessages((m) => [...m, { role: 'assistant', content: res.reply || '' }])
    } catch (e) {
      setError(e.message || 'Could not reach the assistant')
    } finally {
      setLoading(false)
    }
  }, [input, loading, messages])

  return (
    <div className="hr-chat-root" aria-live="polite">
      {open ? (
        <div className="hr-chat-panel" role="dialog" aria-label="HireAtlas Copilot">
          <div className="hr-chat-head">
            <div className="hr-chat-title">
              <Sparkles size={18} aria-hidden />
              <span>HireAtlas Copilot</span>
            </div>
            <button
              type="button"
              className="hr-chat-icon-btn"
              onClick={() => setOpen(false)}
              aria-label="Close assistant"
            >
              <X size={20} />
            </button>
          </div>
          <div className="hr-chat-messages" ref={listRef}>
            {messages.length === 0 && !loading ? (
              <div className="hr-chat-bubble hr-chat-assistant">
                Hi — I am HireAtlas Copilot. Ask about screening scores, fair interview practice, or how to use
                this workspace.
              </div>
            ) : null}
            {messages.map((msg, i) => (
              <div key={i} className={`hr-chat-bubble hr-chat-${msg.role}`}>
                {msg.content}
              </div>
            ))}
            {loading ? (
              <div className="hr-chat-bubble hr-chat-assistant hr-chat-typing">
                <Loader2 className="spin" size={18} aria-hidden />
                Thinking…
              </div>
            ) : null}
          </div>
          {error ? (
            <div className="hr-chat-error" role="alert">
              {error}
            </div>
          ) : null}
          <form
            className="hr-chat-form"
            onSubmit={(e) => {
              e.preventDefault()
              onSend()
            }}
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about scores, interviews, or the product…"
              autoComplete="off"
              maxLength={4000}
              disabled={loading}
            />
            <button type="submit" className="btn btn-primary hr-chat-send" disabled={loading || !input.trim()}>
              {loading ? <Loader2 className="spin" size={18} /> : <Send size={18} />}
              <span className="sr-only">Send</span>
            </button>
          </form>
        </div>
      ) : null}
      <button
        type="button"
        className="hr-chat-fab"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-label={open ? 'Close Copilot' : 'Open HireAtlas Copilot'}
      >
        <MessageCircle size={26} strokeWidth={1.75} aria-hidden />
      </button>
    </div>
  )
}
