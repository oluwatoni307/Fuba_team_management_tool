import { Outlet, Route, Routes } from 'react-router-dom'
import { RequireAuth } from './auth'
import { Header } from './components/Header'
import { AssetsPage } from './pages/AssetsPage'
import { DashboardPage } from './pages/DashboardPage'
import { InvitePage } from './pages/InvitePage'
import { LoginPage } from './pages/LoginPage'
import { ProfilePage } from './pages/ProfilePage'
import { ProjectsPage } from './pages/ProjectsPage'
import { TaskFormPage } from './pages/TaskFormPage'
import { TaskPage } from './pages/TaskPage'

function Shell() {
  return <RequireAuth><Header /><Outlet /></RequireAuth>
}

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/invite/:token" element={<InvitePage />} />
      <Route element={<Shell />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/tasks/new" element={<TaskFormPage />} />
        <Route path="/tasks/:id" element={<TaskPage />} />
        <Route path="/tasks/:id/edit" element={<TaskFormPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/projects" element={<ProjectsPage />} />
        <Route path="/assets" element={<AssetsPage />} />
        <Route path="/assets/:id" element={<AssetsPage />} />
        <Route path="*" element={<main className="page"><h1>Page not found</h1></main>} />
      </Route>
    </Routes>
  )
}
