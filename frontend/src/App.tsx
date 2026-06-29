import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Sidebar from '@/components/layout/Sidebar'
import Header from '@/components/layout/Header'
import Dashboard from '@/pages/Dashboard'
import Cleanup from '@/pages/Cleanup'
import Homebrew from '@/pages/Homebrew'
import Docker from '@/pages/Docker'
import Health from '@/pages/Health'
import { useMetrics } from '@/hooks/useMetrics'

function AppShell() {
  useMetrics()
  return (
    <div className="flex h-screen bg-forge-bg text-forge-text font-mono overflow-hidden">
      <Sidebar />
      <div className="flex flex-col flex-1 overflow-hidden">
        <Header />
        <main className="flex-1 overflow-auto p-4">
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/cleanup" element={<Cleanup />} />
            <Route path="/homebrew" element={<Homebrew />} />
            <Route path="/docker" element={<Docker />} />
            <Route path="/health" element={<Health />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  )
}
