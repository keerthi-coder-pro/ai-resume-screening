import { useCallback, useState } from 'react'
import { Upload, FileText, Loader2 } from 'lucide-react'
import { analyzeScreening } from '../lib/api'

function SkillChips({ title, items, variant }) {
  if (!items?.length) return null
  return (
    <div className="chips-block">
      <div className="chips-title">{title}</div>
      <ul className={`chips ${variant || ''}`}>
        {items.map((s) => (
          <li key={s}>{s}</li>
        ))}
      </ul>
    </div>
  )
}

function ScoreRing({ value, label, sub }) {
  const v = Math.max(0, Math.min(100, Number(value) || 0))
  const deg = (v / 100) * 360
  return (
    <div className="score-ring-wrap">
      <div
        className="score-ring"
        style={{
          background: `conic-gradient(var(--accent) ${deg}deg, var(--ring-track) 0deg)`,
        }}
        aria-label={`${label} ${v} percent`}
      >
        <div className="score-ring-inner">
          <span className="score-ring-value">{Math.round(v)}</span>
          <span className="score-ring-unit">/100</span>
        </div>
      </div>
      <div className="score-ring-caption">
        <strong>{label}</strong>
        {sub ? <span>{sub}</span> : null}
      </div>
    </div>
  )
}

function PipelineStep({ title, value }) {
  return (
    <div className="pipeline-step">
      <span>{title}</span>
      <strong>{value}%</strong>
    </div>
  )
}

export default function Screening() {
  const [companyName, setCompanyName] = useState('')
  const [roleTitle, setRoleTitle] = useState('')
  const [jobDescription, setJobDescription] = useState('')
  const [file, setFile] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  const onDrop = useCallback((e) => {
    e.preventDefault()
    const f = e.dataTransfer?.files?.[0]
    if (f && f.type === 'application/pdf') setFile(f)
  }, [])

  const onSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setResult(null)
    if (!file) {
      setError('Upload a PDF resume.')
      return
    }
    if (!jobDescription.trim() || jobDescription.trim().length < 20) {
      setError('Paste a substantive job description (20+ characters).')
      return
    }
    setLoading(true)
    try {
      const data = await analyzeScreening({
        file,
        companyName: companyName.trim() || 'My organization',
        roleTitle: roleTitle.trim() || 'Open role',
        jobDescription: jobDescription.trim(),
      })
      setResult(data)
    } catch (err) {
      setError(err.message || 'Request failed')
    } finally {
      setLoading(false)
    }
  }

  const gemini = result?.gemini

  return (
    <div className="page screening-page">
      <header className="page-header">
        <div>
          <h1>New screening</h1>
          <p className="page-lead">
            Attach a PDF, align it to a live job description, and persist a structured
            record with optional Gemini intelligence.
          </p>
        </div>
      </header>

      <div className="screening-grid">
        <form className="panel form-panel" onSubmit={onSubmit}>
          <h2 className="panel-title">Role context</h2>
          <label className="field">
            <span>Organization</span>
            <input
              type="text"
              autoComplete="organization"
              placeholder="e.g. Northwind Software"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
            />
          </label>
          <label className="field">
            <span>Role title</span>
            <input
              type="text"
              placeholder="e.g. Senior Backend Engineer"
              value={roleTitle}
              onChange={(e) => setRoleTitle(e.target.value)}
            />
          </label>
          <label className="field">
            <span>Job description</span>
            <textarea
              rows={10}
              placeholder="Paste the full JD: stack, seniority, responsibilities, and must-haves."
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
            />
          </label>

          <h2 className="panel-title">Resume</h2>
          <div
            className={`dropzone ${file ? 'has-file' : ''}`}
            onDragOver={(e) => e.preventDefault()}
            onDrop={onDrop}
          >
            <input
              type="file"
              accept="application/pdf"
              className="file-input"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
            <div className="dropzone-inner">
              {file ? (
                <>
                  <FileText size={32} strokeWidth={1.5} aria-hidden />
                  <p>
                    <strong>{file.name}</strong>
                  </p>
                  <p className="muted">Click or drop to replace</p>
                </>
              ) : (
                <>
                  <Upload size={32} strokeWidth={1.5} aria-hidden />
                  <p>
                    <strong>Drop PDF here</strong> or click to browse
                  </p>
                  <p className="muted">PDF only · processed server-side</p>
                </>
              )}
            </div>
          </div>

          {error ? (
            <p className="form-error" role="alert">
              {error}
            </p>
          ) : null}

          <button type="submit" className="btn btn-primary btn-block" disabled={loading}>
            {loading ? (
              <>
                <Loader2 className="spin" size={20} aria-hidden />
                Analyzing…
              </>
            ) : (
              'Run screening & save to database'
            )}
          </button>
        </form>

        <section className="panel results-panel">
          <div className="panel-head">
            <h2>Results</h2>
            {!result && !loading ? (
              <span className="panel-meta">Awaiting submission</span>
            ) : null}
          </div>

          {!result && !loading ? (
            <p className="muted pad">
              Outcomes appear here: keyword alignment, skill maps, and Gemini briefing
              when configured.
            </p>
          ) : null}

          {loading ? (
            <div className="results-loading">
              <Loader2 className="spin lg" size={40} aria-hidden />
              <p>Parsing document, scoring skills, calling Gemini…</p>
            </div>
          ) : null}

          {result ? (
            <div className="results-body">
              <div className="result-meta">
                <span className="pill">{result.organization_name}</span>
                <span className="pill ghost">{result.role_title}</span>
                <span className="mono muted">{result.filename}</span>
              </div>

              <div className="scores-row">
                <ScoreRing
                  value={result.keyword_match_score}
                  label="Keyword alignment"
                  sub="Resume skills vs JD text"
                />
                {gemini?.fit_score != null ? (
                  <ScoreRing
                    value={gemini.fit_score}
                    label="Gemini fit score"
                    sub="Holistic model judgment"
                  />
                ) : (
                  <div className="score-placeholder">
                    <strong>AI provider offline</strong>
                    <p className="muted">
                      Set <code>AI_PROVIDER</code> and API key in backend <code>.env</code>{' '}
                      (for example OpenRouter free models, or local Ollama) to unlock AI summaries.
                    </p>
                  </div>
                )}
              </div>

              <div className="pipeline-grid" aria-label="Matching pipeline scores">
                <PipelineStep title="Keyword parsing" value={result.keyword_match_score} />
                <PipelineStep title="TF-IDF cosine" value={result.tfidf_score} />
                <PipelineStep title="Semantic embeddings" value={result.semantic_score} />
                <PipelineStep title="Hybrid final score" value={result.combined_score} />
              </div>

              {gemini?.executive_summary ? (
                <div className="brief">
                  <h3>Executive summary</h3>
                  <p>{gemini.executive_summary}</p>
                </div>
              ) : null}

              <div className="skill-maps">
                <SkillChips title="Resume skills" items={result.resume_skills} />
                <SkillChips title="JD skills (lexicon)" items={result.jd_skills} />
                <SkillChips
                  title="Matched"
                  items={result.matched_skills}
                  variant="match"
                />
              </div>

              {gemini ? (
                <div className="gemini-grid">
                  <div>
                    <h3>Strengths</h3>
                    <ul className="bullet-list">
                      {(gemini.strengths || []).map((x) => (
                        <li key={x}>{x}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <h3>Gaps / risks</h3>
                    <ul className="bullet-list warn">
                      {(gemini.gaps || []).map((x) => (
                        <li key={x}>{x}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="full-width">
                    <h3>Interview focus</h3>
                    <ul className="bullet-list">
                      {(gemini.interview_focus || []).map((x) => (
                        <li key={x}>{x}</li>
                      ))}
                    </ul>
                  </div>
                  {gemini.recommendation ? (
                    <div className="full-width rec-banner">
                      <span className="label">Recommendation</span>
                      <span className="value">{gemini.recommendation}</span>
                    </div>
                  ) : null}
                </div>
              ) : null}
            </div>
          ) : null}
        </section>
      </div>
    </div>
  )
}
