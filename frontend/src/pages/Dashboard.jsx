import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Activity, ArrowUpRight, Database, Sparkles } from 'lucide-react'
import { getHealth, getStats, listScreenings } from '../lib/api'

function formatTime(iso) {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleString(undefined, {
      dateStyle: 'medium',
      timeStyle: 'short',
    })
  } catch {
    return iso
  }
}

export default function Dashboard() {
  const [health, setHealth] = useState(null)
  const [stats, setStats] = useState(null)
  const [rows, setRows] = useState([])
  const [err, setErr] = useState('')

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      const [hRes, sRes, listRes] = await Promise.allSettled([
        getHealth(),
        getStats(),
        listScreenings(30),
      ])
      if (cancelled) return

      if (hRes.status === 'fulfilled') setHealth(hRes.value)
      if (sRes.status === 'fulfilled') setStats(sRes.value)
      if (listRes.status === 'fulfilled') setRows(listRes.value)

      const allFailed =
        hRes.status === 'rejected' &&
        sRes.status === 'rejected' &&
        listRes.status === 'rejected'
      if (allFailed) {
        const msg =
          (hRes.reason && hRes.reason.message) ||
          (sRes.reason && sRes.reason.message) ||
          (listRes.reason && listRes.reason.message) ||
          'Failed to load dashboard'
        setErr(msg)
      } else {
        setErr('')
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <div className="page dashboard">
      <header className="page-header">
        <div>
          <h1>Overview</h1>
          <p className="page-lead">
            Pipeline health, AI availability, and recent screenings across your
            workspace.
          </p>
        </div>
        <Link to="/workspace/screen" className="btn btn-primary">
          New screening
          <ArrowUpRight size={18} aria-hidden />
        </Link>
      </header>

      {err ? (
        <div className="banner banner-warn" role="alert">
          <strong>Backend unreachable.</strong> Run uvicorn (often port <code>8001</code> if
          8000 is blocked on Windows) and restart <code>npm run dev</code> so the Vite proxy
          matches—set <code>VITE_API_PROXY</code> in <code>frontend/.env</code> if needed.
          {' '}
          {err}
        </div>
      ) : null}

      <section className="stat-row" aria-label="Key metrics">
        <article className="stat-card">
          <div className="stat-icon">
            <Activity size={22} strokeWidth={1.75} aria-hidden />
          </div>
          <div>
            <div className="stat-label">Screenings</div>
            <div className="stat-value">{stats?.total_screenings ?? '—'}</div>
          </div>
        </article>
        <article className="stat-card">
          <div className="stat-icon">
            <Database size={22} strokeWidth={1.75} aria-hidden />
          </div>
          <div>
            <div className="stat-label">Organizations</div>
            <div className="stat-value">{stats?.organizations ?? '—'}</div>
          </div>
        </article>
        <article className="stat-card">
          <div className="stat-icon">
            <Sparkles size={22} strokeWidth={1.75} aria-hidden />
          </div>
          <div>
            <div className="stat-label">AI</div>
            <div className="stat-value">
              {stats?.gemini_enabled ? 'Live' : 'Offline'}
            </div>
            <div className="stat-hint">
              {stats?.gemini_enabled
                ? 'Model scoring & Copilot enabled'
                : 'Set AI_PROVIDER and API credentials in backend .env'}
            </div>
          </div>
        </article>
        <article className="stat-card">
          <div className="stat-icon subtle" aria-hidden>
            API
          </div>
          <div>
            <div className="stat-label">Database</div>
            <div className="stat-value">
              {health?.database === 'connected' || health?.database === 'local_json'
                ? 'OK'
                : '—'}
            </div>
            <div className="stat-hint">
              {health?.ok
                ? health?.database === 'local_json'
                  ? 'Local demo store'
                  : 'Ping successful'
                : 'Check DATABASE_MODE / MongoDB'}
            </div>
          </div>
        </article>
      </section>

      <section className="panel">
        <div className="panel-head">
          <h2>Recent screenings</h2>
          <span className="panel-meta">{rows.length} loaded</span>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>When</th>
                <th>Organization</th>
                <th>Role</th>
                <th>File</th>
                <th>Keyword fit</th>
                <th>TF-IDF</th>
                <th>Semantic</th>
                <th>Hybrid</th>
                <th>AI fit</th>
                <th>Rec.</th>
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 ? (
                <tr>
                  <td colSpan={10} className="empty-cell">
                    No screenings yet.{' '}
                    <Link to="/workspace/screen">Run your first analysis</Link>.
                  </td>
                </tr>
              ) : (
                rows.map((r) => (
                  <tr key={r.id}>
                    <td>{formatTime(r.created_at)}</td>
                    <td>{r.organization_name}</td>
                    <td>{r.role_title}</td>
                    <td className="mono">{r.filename}</td>
                    <td>{r.keyword_match_score}%</td>
                    <td>{r.tfidf_score}%</td>
                    <td>{r.semantic_score}%</td>
                    <td>{r.combined_score}%</td>
                    <td>{r.gemini_fit != null ? `${r.gemini_fit}` : '—'}</td>
                    <td>
                      <span className={`pill rec-${(r.recommendation || '').replace(/[^a-z]/gi, '') || 'na'}`}>
                        {r.recommendation || '—'}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
