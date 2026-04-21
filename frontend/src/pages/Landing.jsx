import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BarChart3,
  Building2,
  Lock,
  Sparkles,
  Users,
} from 'lucide-react'
import BrandLogo from '../components/BrandLogo'

export default function Landing() {
  return (
    <div className="landing">
      <header className="landing-header">
        <div className="brand-mark">
          <BrandLogo />
          <span className="brand-name">HireAtlas</span>
        </div>
        <nav className="landing-nav">
          <a href="#platform">Platform</a>
          <a href="#trust">Trust</a>
          <Link to="/workspace" className="btn btn-ghost">
            Sign in to console
          </Link>
          <Link to="/workspace/screen" className="btn btn-primary">
            Run a screening
            <ArrowRight size={18} aria-hidden />
          </Link>
        </nav>
      </header>

      <main>
        <section className="hero">
          <p className="eyebrow">Talent intelligence for software teams</p>
          <h1>
            The command center for
            <span className="hero-accent"> technical hiring</span>
          </h1>
          <p className="hero-lead">
            One workspace for job definitions, resume intake, skill alignment, and
            AI-assisted decisions—backed by MongoDB and Gemini, built for scale.
          </p>
          <div className="hero-actions">
            <Link to="/workspace/screen" className="btn btn-primary btn-lg">
              Start screening
              <ArrowRight size={20} aria-hidden />
            </Link>
            <Link to="/workspace" className="btn btn-outline btn-lg">
              Open operations console
            </Link>
          </div>
          <ul className="hero-metrics" aria-label="Platform highlights">
            <li>
              <strong>Hybrid AI</strong>
              <span>Resume parsing + TF-IDF + embeddings + Gemini insights</span>
            </li>
            <li>
              <strong>MongoDB</strong>
              <span>Full audit trail &amp; hiring pipeline history</span>
            </li>
            <li>
              <strong>FastAPI</strong>
              <span>Low-latency document processing</span>
            </li>
          </ul>
        </section>

        <section id="platform" className="section features">
          <h2 className="section-title">Built like an enterprise product</h2>
          <p className="section-sub">
            Everything your HRBPs and hiring managers need—without stitching spreadsheets
            and ad-hoc tools together.
          </p>
          <div className="feature-grid">
            <article className="feature-card">
              <Sparkles className="feature-icon" size={28} strokeWidth={1.5} />
              <h3>AI briefings</h3>
              <p>
                Gemini turns dense resumes and JDs into executive summaries, strengths,
                gaps, and calibrated recommendations.
              </p>
            </article>
            <article className="feature-card">
              <BarChart3 className="feature-icon" size={28} strokeWidth={1.5} />
              <h3>Operational analytics</h3>
              <p>
                Live stats on screenings, roles, and organizations—so leadership sees
                throughput, not just individual files.
              </p>
            </article>
            <article className="feature-card">
              <Users className="feature-icon" size={28} strokeWidth={1.5} />
              <h3>Built for software roles</h3>
              <p>
                Skill lexicon tuned for engineering, data, platform, security, and product
                adjacent hiring.
              </p>
            </article>
            <article className="feature-card">
              <Building2 className="feature-icon" size={28} strokeWidth={1.5} />
              <h3>Multi-org ready</h3>
              <p>
                Each screening ties to a company profile and role record—ready for SSO,
                RBAC, and billing when you flip those switches.
              </p>
            </article>
            <article className="feature-card">
              <Lock className="feature-icon" size={28} strokeWidth={1.5} />
              <h3>Data residency path</h3>
              <p>
                Own your database. Run MongoDB beside the API—on-prem, VPC, or Atlas—so
                retention policies stay yours.
              </p>
            </article>
            <article className="feature-card">
              <span className="feature-icon-text" aria-hidden>
                MERN+
              </span>
              <h3>React + document store</h3>
              <p>
                Familiar MERN-style persistence (MongoDB) with a Python AI tier for
                heavier ML and Gemini integrations as you grow.
              </p>
            </article>
          </div>
        </section>

        <section id="trust" className="section trust">
          <div className="trust-inner">
            <h2 className="section-title">Why teams standardize here</h2>
            <ul className="trust-list">
              <li>Single intake path: JD + PDF + outcome stored together</li>
              <li>Repeatable scoring: keyword signals plus model judgment</li>
              <li>API-first: automate from ATS or internal tools when you are ready</li>
            </ul>
          </div>
        </section>
      </main>

      <footer className="landing-footer">
        <span>HireAtlas — Resume intelligence layer for software employers.</span>
        <Link to="/workspace">Console</Link>
      </footer>
    </div>
  )
}
