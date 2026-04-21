import { useEffect, useState } from 'react'
import { Trophy, Users } from 'lucide-react'
import { listJobs, listScreenings } from '../lib/api'

export default function JobLeaderboard() {
  const [jobs, setJobs] = useState([])
  const [selectedJob, setSelectedJob] = useState(null)
  const [candidates, setCandidates] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadingCandidates, setLoadingCandidates] = useState(false)
  const [error, setError] = useState('')
  const [candidateError, setCandidateError] = useState('')

  useEffect(() => {
    let active = true
    listJobs().then(res => {
      if (active) {
        setJobs(res || [])
        setLoading(false)
      }
    }).catch(e => {
      if (active) {
        setError(e.message)
        setLoading(false)
      }
    })
    return () => { active = false }
  }, [])

  useEffect(() => {
    if (!selectedJob) {
      setCandidates([])
      return
    }
    
    let active = true
    setLoadingCandidates(true)
    setCandidateError('')
    listScreenings(100, selectedJob).then(res => {
      if(active) {
        setCandidates(res || [])
        setLoadingCandidates(false)
      }
    }).catch(e => {
        if(active) {
          setCandidateError(e.message || 'Failed to load candidates')
          setLoadingCandidates(false)
        }
    })
    return () => { active = false }
  }, [selectedJob])

  return (
    <div className="page dashboard">
      <header className="page-header">
        <div>
          <h1>Candidate Leaderboard</h1>
          <p className="page-lead">
            Select a job to view top-ranked candidates based on AI matching scores.
          </p>
        </div>
      </header>

      {error ? (
        <div className="banner banner-warn" role="alert">
          <strong>Backend error:</strong> {error}
        </div>
      ) : null}

      <div style={{ display: 'flex', gap: '2rem', marginTop: '2rem' }}>
        <section className="panel" style={{ flex: '1' }}>
          <div className="panel-head">
            <h2>Active Jobs</h2>
          </div>
          <div className="panel-body" style={{ padding: '0' }}>
            {loading ? (
              <div style={{ padding: '1.5rem', opacity: 0.6 }}>Loading jobs...</div>
            ) : jobs.length === 0 ? (
              <div style={{ padding: '1.5rem', opacity: 0.6 }}>No jobs found.</div>
            ) : (
              <ul style={{ listStyle: 'none', margin: 0, padding: 0 }}>
                {jobs.map(job => (
                  <li key={job.id} 
                    onClick={() => setSelectedJob(job.id)}
                    style={{ 
                      padding: '1rem 1.5rem', 
                      cursor: 'pointer',
                      borderBottom: '1px solid var(--border)',
                      backgroundColor: selectedJob === job.id ? 'var(--input-bg)' : 'transparent'
                    }}
                  >
                    <div style={{ fontWeight: '500', marginBottom: '0.25rem' }}>{job.title}</div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-sub)' }}>
                      {new Date(job.created_at).toLocaleDateString()}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>

        <section className="panel" style={{ flex: '2' }}>
          <div className="panel-head">
            <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Trophy size={18} /> Rankings
            </h2>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Candidate (File)</th>
                  <th>Hybrid Score</th>
                  <th>Keyword</th>
                  <th>AI Fit</th>
                  <th>Recommendation</th>
                </tr>
              </thead>
              <tbody>
                {candidateError ? (
                  <tr>
                    <td colSpan={6} className="empty-cell">
                      Failed to load candidates: {candidateError}
                    </td>
                  </tr>
                ) : null}
                {!selectedJob ? (
                  <tr>
                    <td colSpan={6} className="empty-cell">
                      Select a job from the list to view candidates.
                    </td>
                  </tr>
                ) : loadingCandidates ? (
                  <tr>
                    <td colSpan={6} className="empty-cell">
                      Loading candidates...
                    </td>
                  </tr>
                ) : candidates.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="empty-cell">
                      No candidates screened for this job yet.
                    </td>
                  </tr>
                ) : (
                  candidates.map((c, i) => (
                    <tr key={c.id}>
                      <td style={{ fontWeight: '600', color: i < 3 ? 'var(--brand)' : 'inherit' }}>
                        #{i + 1}
                      </td>
                      <td className="mono">{c.filename}</td>
                      <td>{c.combined_score ?? c.keyword_match_score}%</td>
                      <td>{c.keyword_match_score}%</td>
                      <td style={{ fontWeight: 'bold' }}>{c.gemini_fit != null ? `${c.gemini_fit}` : '—'}</td>
                      <td>
                         <span className={`pill rec-${(c.recommendation || '').replace(/[^a-z]/gi, '') || 'na'}`}>
                            {c.recommendation || '—'}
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
    </div>
  )
}
