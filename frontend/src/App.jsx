import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import Landing from './pages/Landing'
import Workspace from './pages/Workspace'
import Dashboard from './pages/Dashboard'
import Screening from './pages/Screening'
import JobLeaderboard from './pages/JobLeaderboard'
import Recommendations from './pages/Recommendations'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/workspace" element={<Workspace />}>
          <Route index element={<Dashboard />} />
          <Route path="ranking" element={<JobLeaderboard />} />
          <Route path="recommend" element={<Recommendations />} />
          <Route path="screen" element={<Screening />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
