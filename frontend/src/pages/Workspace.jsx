import { NavLink, Outlet } from 'react-router-dom'
import { LayoutDashboard, ScanSearch, Trophy, Sparkles } from 'lucide-react'
import BrandLogo from '../components/BrandLogo'
import HRChatAssistant from '../components/HRChatAssistant'

export default function Workspace() {
  return (
    <div className="workspace">
      <aside className="workspace-sidebar" aria-label="Workspace navigation">
        <div className="sidebar-brand">
          <BrandLogo small />
          <div>
            <div className="sidebar-brand-name">HireAtlas</div>
            <div className="sidebar-brand-sub">Operations console</div>
          </div>
        </div>
        <nav className="sidebar-nav">
          <NavLink to="/workspace" end className="sidebar-link">
            <LayoutDashboard size={20} strokeWidth={1.75} aria-hidden />
            Overview
          </NavLink>
          <NavLink to="/workspace/ranking" className="sidebar-link">
            <Trophy size={20} strokeWidth={1.75} aria-hidden />
            Candidate Ranking
          </NavLink>
          <NavLink to="/workspace/recommend" className="sidebar-link">
            <Sparkles size={20} strokeWidth={1.75} aria-hidden />
            Job Matcher
          </NavLink>
          <NavLink to="/workspace/screen" className="sidebar-link">
            <ScanSearch size={20} strokeWidth={1.75} aria-hidden />
            New screening
          </NavLink>
        </nav>
        <div className="sidebar-foot">
          <NavLink to="/" className="sidebar-muted">
            ← Marketing site
          </NavLink>
        </div>
      </aside>
      <div className="workspace-main">
        <Outlet />
      </div>
      <HRChatAssistant />
    </div>
  )
}
