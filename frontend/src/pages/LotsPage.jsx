import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { fetchLots } from '../api'

const riskTone = (risk) => {
  if (risk === 'red') return 'tag-red'
  if (risk === 'yellow') return 'accent-2'
  return 'tag-green'
}

export default function LotsPage() {
  const [lots, setLots] = useState([])
  const [query, setQuery] = useState('')
  const [risk, setRisk] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    fetchLots({ q: query, risk_state: risk }).then(setLots).catch(() => setLots([]))
  }, [query, risk])

  return (
    <div>
      <div className="header">
        <div>
          <h2 style={{ margin: 0 }}>Lots</h2>
          <p style={{ color: 'var(--muted)', marginTop: 4 }}>Risk-first view sorted by ETA</p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <input placeholder="Search code" value={query} onChange={(e) => setQuery(e.target.value)} />
          <select value={risk} onChange={(e) => setRisk(e.target.value)}>
            <option value="">All risks</option>
            <option value="red">Red</option>
            <option value="yellow">Yellow</option>
            <option value="green">Green</option>
          </select>
        </div>
      </div>
      <div className="grid">
        {lots.map((lot) => (
          <div className="card" key={lot.id} onClick={() => navigate(`/lot/${lot.id}`)} style={{ cursor: 'pointer' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ fontWeight: 800, fontSize: 18 }}>{lot.code}</div>
              <span className={`badge ${riskTone(lot.risk_state)}`}>{lot.risk_state}</span>
            </div>
            <div style={{ color: 'var(--muted)', marginTop: 6 }}>Priority: {lot.priority}</div>
            <div style={{ marginTop: 8 }}>ETA: {lot.eta_date || '—'}</div>
            <div style={{ color: 'var(--muted)' }}>External deadline: {lot.external_deadline}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
