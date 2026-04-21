import { useState } from 'react'
import { Sparkles, UploadCloud } from 'lucide-react'
import { getJobRecommendations } from '../lib/api'

export default function Recommendations() {
  const [file, setFile] = useState(null)
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState(null)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  const handleFile = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0])
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setFile(e.dataTransfer.files[0])
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!file) {
      setError('Please select a resume file first.')
      return
    }

    setLoading(true)
    setError('')
    setResults(null)
    setNotice('')

    try {
      const res = await getJobRecommendations(file)
      setResults(res.recommendations || [])
      setNotice(res.notice || '')
    } catch (err) {
      setError(err.message || 'Failed to get recommendations')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page screening">
      <header className="page-header">
        <div>
          <h1>Job Recommendations</h1>
          <p className="page-lead">
            Upload a candidate's resume and let AI suggest the best fitting active jobs.
          </p>
        </div>
      </header>

      <form className="screen-layout" onSubmit={handleSubmit}>
        <div className="screen-form panel">
          <div
            className={`file-drop ${file ? 'has-file' : ''}`}
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDrop}
          >
            <input
              type="file"
              accept=".pdf"
              id="resume-upload"
              onChange={handleFile}
              className="sr-only"
            />
            <label htmlFor="resume-upload" className="file-drop-label">
              <UploadCloud size={32} opacity={0.5} aria-hidden />
              {file ? (
                <span>
                  Selected: <strong>{file.name}</strong> • Click to change
                </span>
              ) : (
                <span>
                  <strong>Upload a resume PDF</strong> or drag and drop
                </span>
              )}
            </label>
          </div>

          {error ? (
            <div className="banner banner-warn" role="alert">
              {error}
            </div>
          ) : null}
          {notice ? (
            <div className="banner" style={{ marginTop: '1rem' }} role="status">
              {notice}
            </div>
          ) : null}

          <div style={{ marginTop: '2rem' }}>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading || !file}
              style={{ width: '100%', justifyContent: 'center' }}
            >
              {loading ? 'Analyzing Profile...' : 'Get Recommendations'}
            </button>
          </div>
        </div>

        <div className="screen-results panel">
          <div className="panel-head">
            <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Sparkles size={18} /> Matches
            </h2>
          </div>
          
          <div className="panel-body">
            {loading ? (
              <div className="empty-state">
                Evaluating candidate profile against current openings...
              </div>
            ) : results ? (
              results.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                  {results.map((rec, i) => (
                    <div key={i} style={{ padding: '1rem', border: '1px solid var(--border)', borderRadius: '8px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                        <h3 style={{ margin: 0 }}>{rec.job_title}</h3>
                        <div className="stat-value" style={{ fontSize: '1.25rem', color: 'var(--brand)' }}>
                          {rec.match_score}%
                        </div>
                      </div>
                      <div className="rec-score-breakdown">
                        <span className="pill ghost">TF-IDF: {Number(rec.tfidf_score || 0).toFixed(1)}%</span>
                        <span className="pill ghost">Semantic: {Number(rec.semantic_score || 0).toFixed(1)}%</span>
                        <span className="pill">{rec.method || 'hybrid'}</span>
                      </div>
                      <p style={{ margin: 0, fontSize: '0.9rem', color: 'var(--text-sub)' }}>
                        {rec.reasoning}
                      </p>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="empty-state">
                  {notice || 'No matching jobs found for this resume against current openings.'}
                </div>
              )
            ) : (
              <div className="empty-state">
                Upload a resume to see matching jobs from your organization.
              </div>
            )}
          </div>
        </div>
      </form>
    </div>
  )
}
