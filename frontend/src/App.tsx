import { Routes, Route, Navigate } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import OverviewPage from './pages/OverviewPage'
import InterviewPage from './pages/InterviewPage'
import SessionsPage from './pages/SessionsPage'
import StepsPage from './pages/StepsPage'
import GapsPage from './pages/GapsPage'
import CoveragePage from './pages/CoveragePage'
import MapsPage from './pages/MapsPage'
import BricksPage from './pages/BricksPage'
import ProcessMapPage from './pages/ProcessMapPage'
import RiskPage from './pages/RiskPage'
import SmeMapPage from './pages/SmeMapPage'
import ComparePage from './pages/ComparePage'

export default function App() {
  return (
    <div className="min-h-screen bg-background">
      <Sidebar />
      <main className="ml-60 min-h-screen">
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/interview" element={<InterviewPage />} />
          <Route path="/sessions" element={<SessionsPage />} />
          <Route path="/steps" element={<StepsPage />} />
          <Route path="/gaps" element={<GapsPage />} />
          <Route path="/coverage" element={<CoveragePage />} />
          <Route path="/maps" element={<MapsPage />} />
          <Route path="/bricks" element={<BricksPage />} />
          <Route path="/process-map/:processName" element={<ProcessMapPage />} />
          <Route path="/risk" element={<RiskPage />} />
          <Route path="/sme-map" element={<SmeMapPage />} />
          <Route path="/compare" element={<ComparePage />} />
          <Route path="/dashboard" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  )
}
