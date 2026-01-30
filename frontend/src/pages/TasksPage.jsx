import React, { useEffect, useState } from 'react'
import { fetchTasks } from '../api'

export default function TasksPage() {
  const [tasks, setTasks] = useState([])
  const [filters, setFilters] = useState({ mine: true, blocker: false, overdue: false })

  useEffect(() => {
    fetchTasks({
      mine: filters.mine,
      blocker: filters.blocker,
      overdue: filters.overdue,
    })
      .then(setTasks)
      .catch(() => setTasks([]))
  }, [filters])

  const toggle = (key) => setFilters((prev) => ({ ...prev, [key]: !prev[key] }))

  return (
    <div>
      <div className="header">
        <div>
          <h2 style={{ margin: 0 }}>Tasks</h2>
          <p style={{ color: 'var(--muted)', marginTop: 4 }}>My / Pool / Blockers / Overdue</p>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button className={`btn`} onClick={() => toggle('mine')} style={{ opacity: filters.mine ? 1 : 0.5 }}>
            Mine
          </button>
          <button className={`btn`} onClick={() => toggle('blocker')} style={{ opacity: filters.blocker ? 1 : 0.5 }}>
            Blockers
          </button>
          <button className={`btn`} onClick={() => toggle('overdue')} style={{ opacity: filters.overdue ? 1 : 0.5 }}>
            Overdue
          </button>
        </div>
      </div>

      <div className="card">
        <table className="table">
          <thead>
            <tr>
              <th>Title</th>
              <th>Status</th>
              <th>Assignee</th>
              <th>Due</th>
              <th>Lot</th>
            </tr>
          </thead>
          <tbody>
            {tasks.map((task) => (
              <tr key={task.id}>
                <td>{task.title}</td>
                <td>{task.status}</td>
                <td>{task.assignee_username || '—'}</td>
                <td>{task.due_date || '—'}</td>
                <td>{task.lot || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
